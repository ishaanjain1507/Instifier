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
from datetime import datetime, timezone, timedelta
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

# === USER MANAGEMENT ENDPOINTS ===

@router.get("/users", response_model=List[dict])
async def admin_list_users(admin: str = Depends(get_current_admin)):
    """Get all users with pagination"""
    try:
        cursor = users_collection.find({}, {"password": 0})  # Exclude password field
        users = []
        async for user in cursor:
            user["_id"] = str(user["_id"])
            # Add last login info if available
            user["last_login"] = user.get("last_login", "Never")
            users.append(user)
        return users
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail="Error fetching users")

@router.delete("/users/{user_id}")
async def admin_delete_user(
    user_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_DELETE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Delete a user account (requires confirmation)"""
    if confirmation != "CONFIRM_DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_DELETE'")
    
    try:
        # Check if user exists
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Prevent deletion of admin users without extra confirmation
        if user.get("is_admin", False):
            raise HTTPException(
                status_code=403, 
                detail="Cannot delete admin users. Use /admin/users/demote-admin first"
            )
        
        # Delete user's cart and orders
        await carts_collection.delete_many({"user_id": user["email"]})
        orders_result = await orders_collection.delete_many({"user_email": user["email"]})
        
        # Delete the user
        result = await users_collection.delete_one({"_id": ObjectId(user_id)})
        
        return {
            "message": "User deleted successfully",
            "deleted_user": user["email"],
            "cleanup": {
                "orders_deleted": orders_result.deleted_count,
                "cart_cleared": True
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail="Error deleting user")

@router.put("/users/{user_id}/ban")
async def admin_ban_user(
    user_id: str,
    ban_reason: str = Query(..., description="Reason for banning"),
    admin: str = Depends(get_current_admin)
):
    """Ban a user (soft delete - prevents login but preserves data)"""
    try:
        # Check if user exists
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Prevent banning admin users
        if user.get("is_admin", False):
            raise HTTPException(status_code=403, detail="Cannot ban admin users")
        
        # Update user with ban status
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "is_banned": True,
                    "ban_reason": ban_reason,
                    "banned_at": datetime.now(timezone.utc),
                    "banned_by": admin
                }
            }
        )
        
        return {
            "message": "User banned successfully",
            "banned_user": user["email"],
            "ban_reason": ban_reason
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error banning user: {e}")
        raise HTTPException(status_code=500, detail="Error banning user")

@router.put("/users/{user_id}/unban")
async def admin_unban_user(
    user_id: str,
    admin: str = Depends(get_current_admin)
):
    """Unban a user"""
    try:
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$unset": {
                    "is_banned": "",
                    "ban_reason": "",
                    "banned_at": "",
                    "banned_by": ""
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "User unbanned successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error unbanning user: {e}")
        raise HTTPException(status_code=500, detail="Error unbanning user")

# === CREATOR MANAGEMENT ENDPOINTS (with confirmations) ===

@router.delete("/creators/{creator_id}")
async def admin_delete_creator(
    creator_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_DELETE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Delete a creator (requires confirmation)"""
    if confirmation != "CONFIRM_DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_DELETE'")
    
    try:
        # Check if creator exists
        creator = await creators_collection.find_one({"_id": ObjectId(creator_id)})
        if not creator:
            raise HTTPException(status_code=404, detail="Creator not found")
        
        # Remove creator from all carts
        await carts_collection.update_many(
            {},
            {"$pull": {"items": {"creator_id": creator_id}}}
        )
        
        # Delete the creator
        result = await creators_collection.delete_one({"_id": ObjectId(creator_id)})
        
        return {
            "message": "Creator deleted successfully",
            "deleted_creator": creator.get("username", "Unknown"),
            "cleanup": "Removed from all user carts"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting creator: {e}")
        raise HTTPException(status_code=500, detail="Error deleting creator")

# === ORDER MANAGEMENT ENDPOINTS ===

@router.delete("/orders/{order_id}")
async def admin_delete_order(
    order_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_DELETE' to proceed"),
    reason: str = Query(..., description="Reason for deletion"),
    admin: str = Depends(get_current_admin)
):
    """Delete an order (requires confirmation and reason)"""
    if confirmation != "CONFIRM_DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_DELETE'")
    
    try:
        # Check if order exists
        order = await orders_collection.find_one({"_id": ObjectId(order_id)})
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        # Log the deletion before removing
        deletion_log = {
            "order_id": order_id,
            "deleted_by": admin,
            "deleted_at": datetime.now(timezone.utc),
            "deletion_reason": reason,
            "original_order": order
        }
        
        # Store deletion log (you might want to create a separate collection for this)
        logger.info(f"Order deletion: {deletion_log}")
        
        # Delete the order
        result = await orders_collection.delete_one({"_id": ObjectId(order_id)})
        
        return {
            "message": "Order deleted successfully",
            "deleted_order_id": order_id,
            "reason": reason,
            "note": "Deletion has been logged for audit purposes"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting order: {e}")
        raise HTTPException(status_code=500, detail="Error deleting order")

# === BULK OPERATIONS (with extra protection) ===

@router.post("/bulk-delete-users")
async def admin_bulk_delete_users(
    user_ids: List[str],
    confirmation: str = Query(..., description="Must be 'CONFIRM_BULK_DELETE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Bulk delete multiple users (requires special confirmation)"""
    if confirmation != "CONFIRM_BULK_DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_BULK_DELETE'")
    
    if len(user_ids) > 50:  # Limit bulk operations
        raise HTTPException(status_code=400, detail="Cannot delete more than 50 users at once")
    
    try:
        deleted_users = []
        errors = []
        
        for user_id in user_ids:
            try:
                # Check if user exists and is not admin
                user = await users_collection.find_one({"_id": ObjectId(user_id)})
                if not user:
                    errors.append(f"User {user_id} not found")
                    continue
                
                if user.get("is_admin", False):
                    errors.append(f"Cannot delete admin user: {user['email']}")
                    continue
                
                # Delete user's related data
                await carts_collection.delete_many({"user_id": user["email"]})
                await orders_collection.delete_many({"user_email": user["email"]})
                
                # Delete the user
                await users_collection.delete_one({"_id": ObjectId(user_id)})
                deleted_users.append(user["email"])
                
            except Exception as e:
                errors.append(f"Error deleting user {user_id}: {str(e)}")
        
        return {
            "message": f"Bulk deletion completed",
            "deleted_users": deleted_users,
            "deleted_count": len(deleted_users),
            "errors": errors,
            "total_processed": len(user_ids)
        }
    except Exception as e:
        logger.error(f"Error in bulk delete users: {e}")
        raise HTTPException(status_code=500, detail="Error in bulk deletion")

# === ADMIN ROLE MANAGEMENT ===

@router.post("/users/{user_id}/promote-admin")
async def admin_promote_user(
    user_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_PROMOTE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Promote user to admin (requires confirmation)"""
    if confirmation != "CONFIRM_PROMOTE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_PROMOTE'")
    
    try:
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if user.get("is_admin", False):
            raise HTTPException(status_code=400, detail="User is already an admin")
        
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "is_admin": True,
                    "promoted_by": admin,
                    "promoted_at": datetime.now(timezone.utc)
                }
            }
        )
        
        return {
            "message": "User promoted to admin successfully",
            "promoted_user": user["email"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error promoting user: {e}")
        raise HTTPException(status_code=500, detail="Error promoting user")

@router.post("/users/{user_id}/demote-admin")
async def admin_demote_user(
    user_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_DEMOTE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Demote admin to regular user (requires confirmation)"""
    if confirmation != "CONFIRM_DEMOTE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_DEMOTE'")
    
    try:
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if not user.get("is_admin", False):
            raise HTTPException(status_code=400, detail="User is not an admin")
        
        # Prevent self-demotion
        if user["email"] == admin:
            raise HTTPException(status_code=403, detail="Cannot demote yourself")
        
        result = await users_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {"is_admin": False},
                "$unset": {"promoted_by": "", "promoted_at": ""}
            }
        )
        
        return {
            "message": "Admin demoted to regular user successfully",
            "demoted_user": user["email"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error demoting admin: {e}")
        raise HTTPException(status_code=500, detail="Error demoting admin")

# === ENHANCED ORDER MANAGEMENT ENDPOINTS ===

@router.get("/users/{user_id}/cart")
async def admin_get_user_cart(
    user_id: str,
    admin: str = Depends(get_current_admin)
):
    """Get a specific user's cart (admin only)"""
    try:
        from database.mongo import carts_collection
        
        cart = await carts_collection.find_one({"user_id": user_id})
        if not cart:
            return {"user_id": user_id, "items": [], "total_items": 0}
        
        items = cart.get("items", [])
        
        # Separate shortlisted items from service items
        shortlisted = [item for item in items if item.get("option") == "shortlist"]
        services = [item for item in items if item.get("option") in ["2story", "reel+story"]]
        
        return {
            "user_id": user_id,
            "items": items,
            "shortlisted": shortlisted,
            "services": services,
            "total_items": len(items),
            "shortlisted_count": len(shortlisted),
            "services_count": len(services)
        }
    except Exception as e:
        logger.error(f"Error fetching user cart: {e}")
        raise HTTPException(status_code=500, detail="Error fetching user cart")

@router.put("/orders/{order_id}/status")
async def admin_update_order_status(
    order_id: str,
    status_data: dict,
    admin: str = Depends(get_current_admin)
):
    """Update order status"""
    try:
        new_status = status_data.get("status")
        if not new_status:
            raise HTTPException(status_code=400, detail="Status is required")
        
        valid_statuses = ["pending", "confirmed", "in_progress", "completed", "cancelled"]
        if new_status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
        
        # Update the order
        result = await orders_collection.update_one(
            {"_id": ObjectId(order_id)},
            {
                "$set": {
                    "status": new_status,
                    "updated_at": datetime.now(timezone.utc),
                    "updated_by": admin
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Order not found")
        
        return {
            "message": "Order status updated successfully",
            "order_id": order_id,
            "new_status": new_status,
            "updated_by": admin
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating order status: {e}")
        raise HTTPException(status_code=500, detail="Error updating order status")

@router.get("/analytics/overview")
async def admin_get_analytics_overview(
    admin: str = Depends(get_current_admin)
):
    """Get analytics overview for admin dashboard"""
    try:
        # Get counts
        total_users = await users_collection.count_documents({})
        total_creators = await creators_collection.count_documents({})
        total_orders = await orders_collection.count_documents({})
        
        # Get revenue (assuming total_price field in orders)
        revenue_pipeline = [
            {"$group": {"_id": None, "total_revenue": {"$sum": "$total_price"}}}
        ]
        revenue_result = await orders_collection.aggregate(revenue_pipeline).to_list(1)
        total_revenue = revenue_result[0]["total_revenue"] if revenue_result else 0
        
        # Get active users (logged in within last 30 days)
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        active_users = await users_collection.count_documents({
            "last_login": {"$gte": thirty_days_ago}
        })
        
        # Get pending orders
        pending_orders = await orders_collection.count_documents({
            "$or": [
                {"status": "pending"},
                {"status": {"$exists": False}}
            ]
        })
        
        return {
            "total_users": total_users,
            "total_creators": total_creators,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "active_users": active_users,
            "pending_orders": pending_orders,
            "generated_at": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching analytics")

@router.get("/orders/export")
async def admin_export_orders(
    format: str = Query("csv", description="Export format: csv or json"),
    status: str = Query(None, description="Filter by status"),
    start_date: str = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(None, description="End date (YYYY-MM-DD)"),
    admin: str = Depends(get_current_admin)
):
    """Export orders data"""
    try:
        # Build query
        query = {}
        
        if status:
            query["status"] = status
        
        if start_date or end_date:
            date_query = {}
            if start_date:
                date_query["$gte"] = datetime.fromisoformat(start_date)
            if end_date:
                date_query["$lte"] = datetime.fromisoformat(end_date)
            query["created_at"] = date_query
        
        # Get orders
        orders = await orders_collection.find(query).to_list(None)
        
        if format.lower() == "json":
            # Convert ObjectId to string for JSON serialization
            for order in orders:
                order["_id"] = str(order["_id"])
                if "created_at" in order:
                    order["created_at"] = order["created_at"].isoformat()
                if "updated_at" in order:
                    order["updated_at"] = order["updated_at"].isoformat()
            
            return {"orders": orders, "count": len(orders)}
        
        else:  # CSV format
            if not orders:
                return {"message": "No orders found for export"}
            
            # Flatten orders for CSV
            csv_data = []
            for order in orders:
                base_data = {
                    "order_id": str(order["_id"]),
                    "user_id": order.get("user_id", ""),
                    "total_price": order.get("total_price", 0),
                    "status": order.get("status", "pending"),
                    "created_at": order.get("created_at", "").isoformat() if order.get("created_at") else "",
                    "items_count": len(order.get("items", []))
                }
                
                # Add item details
                for i, item in enumerate(order.get("items", [])):
                    item_data = base_data.copy()
                    item_data.update({
                        "item_number": i + 1,
                        "creator_id": item.get("creator_id", ""),
                        "creator_username": item.get("username", ""),
                        "service_option": item.get("option", ""),
                        "item_price": item.get("price", 0)
                    })
                    csv_data.append(item_data)
            
            return {"csv_data": csv_data, "count": len(csv_data)}
            
    except Exception as e:
        logger.error(f"Error exporting orders: {e}")
        raise HTTPException(status_code=500, detail="Error exporting orders")
