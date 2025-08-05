# Creator management endpoints
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List
from database.mongo import creators_collection, carts_collection
from bson import ObjectId
import pandas as pd
from io import BytesIO
import traceback
import asyncio
from datetime import datetime, timezone
from scraper import scrape_profile
from .dependencies import get_current_admin, parse_count, logger

router = APIRouter(prefix="/admin/creators", tags=["Admin - Creators"])

@router.get("", response_model=List[dict])
async def list_creators(admin: str = Depends(get_current_admin)):
    """Get all creators"""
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

@router.put("/{creator_id}")
async def update_creator(
    creator_id: str,
    data: dict,
    admin: str = Depends(get_current_admin)
):
    """Update creator metadata"""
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

@router.delete("/{creator_id}")
async def delete_creator(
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

@router.post("/fix-missing-fields")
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

@router.post("/upload-excel")
async def upload_excel(
    file: UploadFile = File(...),
    admin: str = Depends(get_current_admin)
):
    """Upload Excel file and scrape creator data"""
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

    async def process_creator(uname, row):
        """Process a single creator with Excel data and optional scraping"""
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

    # Process all creators
    results = await asyncio.gather(*[process_creator(u, r) for u, r in tasks], return_exceptions=True)
    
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
