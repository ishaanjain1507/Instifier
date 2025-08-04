from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from fastapi.responses import FileResponse
from typing import List
from database.mongo import creators_collection, orders_collection, users_collection
from auth.dependencies import get_current_user
from bson import ObjectId
import pandas as pd
from io import BytesIO
import traceback
import asyncio
import re
from datetime import datetime, timezone
import logging
import requests
import os
from hashlib import sha256
from scraper import scrape_profile
from services.notifications import notification_service

router = APIRouter(tags=["Admin"])
logger = logging.getLogger(__name__)

# Temporary images directory
temp_dir = "static/temp_images"
os.makedirs(temp_dir, exist_ok=True)

async def get_current_admin(user_email: str = Depends(get_current_user)):
    user = await users_collection.find_one({"email": user_email})
    if not user or not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user_email

# === Parse Followers Text ===
def parse_count(val):
    if pd.isna(val):
        return 0
    val = str(val).lower().strip()
    val = val.replace(",", "").replace("~", "").replace("—", "-").replace("–", "-")
    if "-" in val:
        parts = val.split("-")
        try:
            nums = [float(p) for p in parts if p]
            return int(sum(nums) / len(nums))
        except:
            return 0
    match = re.match(r"([\d.]+)\s*([kmb]?)", val)
    if match:
        number, suffix = match.groups()
        mults = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}
        return int(float(number) * mults.get(suffix, 1))
    try:
        return int(float(val))
    except:
        return 0

# === List all creators ===
@router.get("/creators", response_model=List[dict])
async def admin_list_creators(admin: str = Depends(get_current_admin)):
    try:
        cursor = creators_collection.find({})
        docs = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error fetching creators")

# === Update creator metadata ===
@router.put("/creators/{creator_id}")
async def admin_update_creator(
    creator_id: str,
    data: dict,
    admin: str = Depends(get_current_admin)
):
    try:
        result = await creators_collection.update_one(
            {"_id": ObjectId(creator_id)},
            {"$set": data}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Creator not found")
        return {"status": "updated"}
    except HTTPException:
        raise
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error updating creator")

# === Upload Excel and Scrape All ===
@router.post("/creators/upload-excel")
async def upload_excel(
    file: UploadFile = File(...),
    admin: str = Depends(get_current_admin)
):
    import time
    start_time = time.time()
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Only Excel files are supported.")
    content = await file.read()
    df = pd.read_excel(BytesIO(content), engine='openpyxl')
    df.columns = [c.strip().lower() for c in df.columns]
    required_columns = [
        "username", "profile_link", "followers", "insights",
        "avg reel views", "avg story views",
        "price for reel+ story (inr)", "price of 2 story"
    ]
    for col in required_columns:
        if col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing required column: {col}")
    inserted, failed = [], []
    tasks = []
    for _, row in df.iterrows():
        uname = str(row["username"]).strip().lower()
        if not uname or uname == 'nan':  # Skip empty usernames
            continue
        tasks.append((uname, row))

# === Fix existing creators without required fields ===
@router.post("/creators/fix-missing-fields")
async def fix_missing_fields(admin: str = Depends(get_current_admin)):
    """Fix existing creators that might be missing required frontend fields"""
    try:
        # Find creators missing follower_count field
        creators_to_fix = []
        async for creator in creators_collection.find({"follower_count": {"$exists": False}}, {"username": 1}):
            creators_to_fix.append(creator["username"])
        
        if not creators_to_fix:
            return {"message": "No creators need fixing", "fixed": 0}
        
        # Update creators with missing fields
        default_fields = {
            "follower_count": 0,
            "following_count": 0,
            "post_count": 0,
            "engagement_rate": 0.0,
            "category": "Unknown",
            "verified": False,
            "bio": "",
            "profile_pic_url": "",
            "is_business_account": False,
            "is_professional_account": False
        }
        
        result = await creators_collection.update_many(
            {"follower_count": {"$exists": False}},
            {"$set": default_fields}
        )
        
        return {
            "message": f"Fixed {result.modified_count} creators",
            "fixed": result.modified_count,
            "creators": creators_to_fix
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fixing creators: {str(e)}")
    async def process(uname, row):
        try:
            # Always start with Excel data - this is guaranteed to be saved
            creator_data = {
                "username": uname,
                "profile_url": row["profile_link"],
                "insights": row["insights"],
                "avg_reel_views": parse_count(row["avg reel views"]),
                "avg_story_views": parse_count(row["avg story views"]),
                "price_reel_story": parse_count(row["price for reel+ story (inr)"]),
                "price_2_story": parse_count(row["price of 2 story"]),
                "source": "excel",
                "updated_at": datetime.now(timezone.utc).isoformat(),
                # Default values for fields that frontend expects
                "follower_count": parse_count(row.get("followers", 0)),
                "following_count": 0,
                "post_count": 0,
                "engagement_rate": 0.0,
                "category": "Unknown",
                "verified": False,
                "bio": "",
                "full_name": uname.replace("_", " ").title(),
                "profile_pic_url": "",
                "is_business_account": False,
                "is_professional_account": False
            }
            
            # Check if we should attempt scraping
            existing = await creators_collection.find_one({"username": uname}, {"scraped_at": 1})
            should_scrape = True
            
            if existing and existing.get("scraped_at"):
                try:
                    last = datetime.fromisoformat(existing["scraped_at"])
                    if (datetime.now(timezone.utc) - last).days < 1:
                        should_scrape = False  # Don't scrape again if scraped within 1 day
                except:
                    pass
            
            # Attempt scraping if needed (but don't let it fail the entire process)
            if should_scrape:
                try:
                    print(f"Attempting to scrape {uname}...")
                    scraped = await scrape_profile(uname)
                    if scraped:
                        creator_data.update(scraped)
                        creator_data["scraped_at"] = datetime.now(timezone.utc).isoformat()
                        creator_data["source"] = "excel+scraped"
                        print(f"Successfully scraped {uname}")
                    else:
                        creator_data["scrape_failed"] = True
                        creator_data["scrape_failed_at"] = datetime.now(timezone.utc).isoformat()
                        print(f"Scraping failed for {uname}, but Excel data will be saved")
                except Exception as scrape_error:
                    print(f"Scraping error for {uname}: {scrape_error}")
                    creator_data["scrape_failed"] = True
                    creator_data["scrape_failed_at"] = datetime.now(timezone.utc).isoformat()
                    creator_data["scrape_error"] = str(scrape_error)
            
            # Always save the creator data (Excel data at minimum)
            live_doc = creator_data.copy()
            live_doc.pop("posts", None)  # Remove posts for live document to avoid large documents

            await creators_collection.update_one(
                {"username": uname},
                {"$set": live_doc},
                upsert=True
            )
            print(f"Successfully saved creator data for {uname}")
            return (uname, True)
            
        except Exception as e:
            print(f"Critical error processing {uname}: {e}")
            traceback.print_exc()
            # Even if everything fails, try to save basic Excel data
            try:
                basic_data = {
                    "username": uname,
                    "profile_url": row.get("profile_link", ""),
                    "source": "excel_error",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "processing_error": str(e),
                    # Essential frontend fields with safe defaults
                    "follower_count": parse_count(row.get("followers", 0)),
                    "following_count": 0,
                    "post_count": 0,
                    "engagement_rate": 0.0,
                    "category": "Unknown",
                    "verified": False,
                    "bio": "",
                    "full_name": uname.replace("_", " ").title(),
                    "profile_pic_url": "",
                    "is_business_account": False,
                    "is_professional_account": False
                }
                await creators_collection.update_one(
                    {"username": uname},
                    {"$set": basic_data},
                    upsert=True
                )
                print(f"Saved basic data for {uname} despite error")
                return (uname, True)
            except Exception as final_error:
                print(f"Final fallback failed for {uname}: {final_error}")
                return (uname, False)
    results = await asyncio.gather(*[process(u,r) for u,r in tasks], return_exceptions=True)
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            uname = tasks[i][0]
            print(f"Exception for {uname}: {result}")
            failed.append(uname)
        else:
            u, ok = result
            (inserted if ok else failed).append(u)
    
    print(f"Upload summary: {len(inserted)} successful, {len(failed)} failed")
    print(f"Successful: {inserted}")
    print(f"Failed: {failed}")
    
    return {
        "message": f"Processed {len(tasks)} creators: {len(inserted)} successful, {len(failed)} failed", 
        "inserted": inserted, 
        "failed": failed, 
        "total_creators": len(tasks),
        "success_rate": f"{len(inserted)}/{len(tasks)} ({round(len(inserted)/len(tasks)*100, 1)}%)" if tasks else "0%",
        "total_time_seconds": round(time.time()-start_time, 2)
    }

# === View all orders ===
@router.get("/orders", response_model=List[dict])
async def admin_list_orders(admin: str = Depends(get_current_admin)):
    try:
        cursor = orders_collection.find({})
        orders=[]
        async for o in cursor:
            o["_id"] = str(o["_id"])
            orders.append(o)
        return orders
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error fetching orders")

# === Image proxy ===
@router.get("/image-cache")
def image_cache(url: str = Query(...)):
    # hash URL to filename
    fname = sha256(url.encode()).hexdigest() + ".jpg"
    fpath = os.path.join(temp_dir, fname)
    if not os.path.exists(fpath):
        headers={"User-Agent":"Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code!=200:
            raise HTTPException(400,"Failed to download image")
        with open(fpath,"wb") as f:
            f.write(resp.content)
    return FileResponse(fpath, media_type="image/jpeg")

# === Test Notifications ===
@router.post("/test-notifications")
async def test_notifications(admin: str = Depends(get_current_admin)):
    """Test the notification system by sending sample notifications"""
    try:
        results = {"email": False, "whatsapp": False}
        
        # Test user registration notification
        try:
            await notification_service.notify_new_user_registration(
                user_email="test.user@example.com",
                user_name="Test User"
            )
            results["user_registration"] = True
        except Exception as e:
            logger.error(f"Failed to send user registration test notification: {e}")
            results["user_registration"] = False
        
        # Test order notification
        try:
            test_order = {
                "order_id": "test_order_" + str(int(datetime.now().timestamp())),
                "user_email": "test.customer@example.com",
                "items": [
                    {"creator_id": "test_creator", "option": "2story", "price": 500},
                    {"creator_id": "test_creator2", "option": "reel+story", "price": 1000}
                ],
                "total_price": 1500
            }
            await notification_service.notify_new_order(test_order)
            results["order_notification"] = True
        except Exception as e:
            logger.error(f"Failed to send order test notification: {e}")
            results["order_notification"] = False
        
        return {
            "message": "Notification tests completed",
            "results": results,
            "note": "Check your admin email and WhatsApp for test notifications"
        }
        
    except Exception as e:
        logger.error(f"Test notifications error: {e}")
        raise HTTPException(500, detail=f"Error testing notifications: {str(e)}")

@router.get("/notification-status")
async def notification_status(admin: str = Depends(get_current_admin)):
    """Check the status of notification system configuration"""
    import os
    
    email_configured = bool(
        os.getenv("EMAIL_USERNAME") and 
        os.getenv("EMAIL_PASSWORD") and 
        os.getenv("ADMIN_EMAIL")
    )
    
    whatsapp_configured = bool(
        os.getenv("WHATSAPP_TOKEN") and 
        os.getenv("WHATSAPP_PHONE_ID") and 
        os.getenv("ADMIN_WHATSAPP_NUMBER")
    )
    
    return {
        "email_notifications": {
            "configured": email_configured,
            "admin_email": os.getenv("ADMIN_EMAIL", "Not set"),
            "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
            "smtp_port": os.getenv("SMTP_PORT", "587")
        },
        "whatsapp_notifications": {
            "configured": whatsapp_configured,
            "admin_number": os.getenv("ADMIN_WHATSAPP_NUMBER", "Not set") if whatsapp_configured else "Not configured"
        },
        "recommendations": [
            "Set up email notifications first (easier to configure)",
            "WhatsApp Business API is optional but provides instant notifications",
            "Use /admin/test-notifications to verify setup"
        ]
    }

@router.post("/update-notification-settings")
async def update_notification_settings(
    settings: dict,
    admin: str = Depends(get_current_admin)
):
    """Update notification settings by modifying the .env file"""
    try:
        import os
        from pathlib import Path
        
        # Path to .env file
        env_path = Path(".env")
        
        # Read current .env content
        env_content = ""
        if env_path.exists():
            env_content = env_path.read_text()
        
        # Environment variables to update
        env_vars = {
            "ADMIN_EMAIL": settings.get("admin_email", ""),
            "EMAIL_USERNAME": settings.get("email_username", ""),
            "EMAIL_PASSWORD": settings.get("email_password", ""),
            "SMTP_SERVER": settings.get("smtp_server", "smtp.gmail.com"),
            "SMTP_PORT": settings.get("smtp_port", "587"),
            "WHATSAPP_TOKEN": settings.get("whatsapp_token", ""),
            "WHATSAPP_PHONE_ID": settings.get("whatsapp_phone_id", ""),
            "ADMIN_WHATSAPP_NUMBER": settings.get("admin_whatsapp_number", "")
        }
        
        # Update or add environment variables
        lines = env_content.split('\n') if env_content else []
        updated_vars = set()
        
        for i, line in enumerate(lines):
            if '=' in line and not line.strip().startswith('#'):
                key = line.split('=')[0].strip()
                if key in env_vars:
                    # Update existing variable
                    value = env_vars[key]
                    if value:  # Only update if value is provided
                        lines[i] = f'{key}="{value}"'
                    updated_vars.add(key)
        
        # Add new variables that weren't found
        for key, value in env_vars.items():
            if key not in updated_vars and value:
                lines.append(f'{key}="{value}"')
        
        # Write back to .env file
        env_path.write_text('\n'.join(lines) + '\n')
        
        # Also update current environment for immediate effect
        for key, value in env_vars.items():
            if value:
                os.environ[key] = value
        
        # Reload notification service with new settings
        notification_service.reload_config()
        
        return {
            "status": "success",
            "message": "Notification settings updated successfully",
            "note": "Settings are active immediately, but server restart recommended for full effect"
        }
        
    except Exception as e:
        logger.error(f"Error updating notification settings: {e}")
        raise HTTPException(500, detail=f"Failed to update settings: {str(e)}")
