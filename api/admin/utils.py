# Utility endpoints and system operations
from fastapi import APIRouter, HTTPException, Depends, Query, File, UploadFile
from typing import List, Optional
from pydantic import BaseModel
from database.mongo import users_collection, creators_collection, orders_collection, carts_collection, notifications_collection
from datetime import datetime, timezone, timedelta
from .dependencies import get_current_admin, logger
import json
import csv
import io
from bson import ObjectId

class BulkUpdateRequest(BaseModel):
    update_fields: dict
    filter_criteria: Optional[dict] = None
    confirmation: str

router = APIRouter(prefix="/admin/utils", tags=["Admin - Utilities"])

@router.post("/backup/export")
async def export_data(
    collections: List[str] = Query(..., description="Collections to export: users, creators, orders, carts, notifications"),
    format: str = Query("json", description="Export format: json or csv"),
    admin: str = Depends(get_current_admin)
):
    """Export data from specified collections"""
    try:
        valid_collections = ["users", "creators", "orders", "carts", "notifications"]
        invalid_collections = [c for c in collections if c not in valid_collections]
        if invalid_collections:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid collections: {invalid_collections}. Valid options: {valid_collections}"
            )
        
        exported_data = {}
        collection_map = {
            "users": users_collection,
            "creators": creators_collection,
            "orders": orders_collection,
            "carts": carts_collection,
            "notifications": notifications_collection
        }
        
        for collection_name in collections:
            collection = collection_map[collection_name]
            
            # Get all documents (excluding sensitive fields for users)
            if collection_name == "users":
                cursor = collection.find({}, {"password": 0})  # Exclude password
            else:
                cursor = collection.find({})
            
            documents = []
            async for doc in cursor:
                # Convert ObjectId to string for JSON serialization
                if "_id" in doc:
                    doc["_id"] = str(doc["_id"])
                documents.append(doc)
            
            exported_data[collection_name] = {
                "count": len(documents),
                "exported_at": datetime.now(timezone.utc),
                "data": documents
            }
        
        # Create export metadata
        export_metadata = {
            "export_id": str(ObjectId()),
            "exported_by": admin,
            "export_timestamp": datetime.now(timezone.utc),
            "collections_exported": collections,
            "total_records": sum(collection["count"] for collection in exported_data.values()),
            "format": format
        }
        
        if format.lower() == "csv":
            # For CSV, we'll return a simplified structure
            csv_summary = {
                "export_metadata": export_metadata,
                "summary": {
                    collection: {"count": data["count"], "exported_at": data["exported_at"]}
                    for collection, data in exported_data.items()
                }
            }
            return csv_summary
        
        return {
            "metadata": export_metadata,
            "collections": exported_data
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise HTTPException(status_code=500, detail="Error exporting data")

@router.post("/cleanup/old-data")
async def cleanup_old_data(
    days_old: int = Query(90, description="Delete data older than this many days"),
    collections: List[str] = Query(..., description="Collections to clean: orders, notifications, carts"),
    dry_run: bool = Query(True, description="Preview cleanup without actual deletion"),
    confirmation: str = Query(None, description="Must be 'CONFIRM_CLEANUP' for actual deletion"),
    admin: str = Depends(get_current_admin)
):
    """Clean up old data from specified collections"""
    try:
        if not dry_run and confirmation != "CONFIRM_CLEANUP":
            raise HTTPException(
                status_code=400, 
                detail="For actual cleanup, set dry_run=false and confirmation='CONFIRM_CLEANUP'"
            )
        
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_old)
        cleanup_results = {}
        
        # Define cleanup rules for each collection
        cleanup_rules = {
            "orders": {
                "collection": orders_collection,
                "criteria": {
                    "created_at": {"$lt": cutoff_date},
                    "status": {"$in": ["completed", "cancelled"]}
                }
            },
            "notifications": {
                "collection": notifications_collection,
                "criteria": {
                    "created_at": {"$lt": cutoff_date},
                    "status": {"$in": ["expired", "deleted"]}
                }
            },
            "carts": {
                "collection": carts_collection,
                "criteria": {
                    "updated_at": {"$lt": cutoff_date},
                    "items": []  # Empty carts only
                }
            }
        }
        
        for collection_name in collections:
            if collection_name not in cleanup_rules:
                cleanup_results[collection_name] = {"error": "Collection not supported for cleanup"}
                continue
            
            rule = cleanup_rules[collection_name]
            collection = rule["collection"]
            criteria = rule["criteria"]
            
            # Count documents that would be deleted
            count_to_delete = await collection.count_documents(criteria)
            
            if dry_run:
                cleanup_results[collection_name] = {
                    "would_delete": count_to_delete,
                    "criteria": criteria,
                    "dry_run": True
                }
            else:
                # Perform actual deletion
                delete_result = await collection.delete_many(criteria)
                cleanup_results[collection_name] = {
                    "deleted_count": delete_result.deleted_count,
                    "criteria": criteria,
                    "dry_run": False
                }
        
        return {
            "cleanup_performed": not dry_run,
            "cutoff_date": cutoff_date,
            "days_old": days_old,
            "results": cleanup_results,
            "performed_by": admin,
            "performed_at": datetime.now(timezone.utc)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in cleanup operation: {e}")
        raise HTTPException(status_code=500, detail="Error in cleanup operation")

@router.post("/maintenance/reindex")
async def reindex_collections(
    collections: List[str] = Query(..., description="Collections to reindex"),
    admin: str = Depends(get_current_admin)
):
    """Reindex database collections for better performance"""
    try:
        collection_map = {
            "users": users_collection,
            "creators": creators_collection,
            "orders": orders_collection,
            "carts": carts_collection,
            "notifications": notifications_collection
        }
        
        reindex_results = {}
        
        for collection_name in collections:
            if collection_name not in collection_map:
                reindex_results[collection_name] = {"error": "Collection not found"}
                continue
            
            collection = collection_map[collection_name]
            
            try:
                # Get current indexes
                indexes = await collection.list_indexes().to_list(length=None)
                index_count = len(indexes)
                
                # Reindex the collection
                await collection.reindex()
                
                reindex_results[collection_name] = {
                    "status": "success",
                    "indexes_reindexed": index_count,
                    "reindexed_at": datetime.now(timezone.utc)
                }
                
            except Exception as e:
                reindex_results[collection_name] = {
                    "status": "error",
                    "error": str(e)
                }
        
        return {
            "operation": "reindex",
            "results": reindex_results,
            "performed_by": admin,
            "performed_at": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error in reindex operation: {e}")
        raise HTTPException(status_code=500, detail="Error in reindex operation")

@router.get("/system/status")
async def get_system_status(admin: str = Depends(get_current_admin)):
    """Get comprehensive system status"""
    try:
        # Database connectivity test
        try:
            await users_collection.find_one()
            db_status = "connected"
        except Exception as e:
            db_status = f"error: {str(e)}"
        
        # Collection sizes
        collection_sizes = {}
        collections = [
            ("users", users_collection),
            ("creators", creators_collection),
            ("orders", orders_collection),
            ("carts", carts_collection),
            ("notifications", notifications_collection)
        ]
        
        for name, collection in collections:
            try:
                count = await collection.count_documents({})
                collection_sizes[name] = count
            except Exception as e:
                collection_sizes[name] = f"error: {str(e)}"
        
        # Recent activity check
        now = datetime.now(timezone.utc)
        last_hour = now - timedelta(hours=1)
        
        recent_activity = {
            "new_users_1h": await users_collection.count_documents({"created_at": {"$gte": last_hour}}),
            "new_orders_1h": await orders_collection.count_documents({"created_at": {"$gte": last_hour}}),
        }
        
        # System health indicators
        health_indicators = {
            "database_responsive": db_status == "connected",
            "collections_accessible": all(isinstance(size, int) for size in collection_sizes.values()),
            "recent_activity_detected": any(count > 0 for count in recent_activity.values())
        }
        
        overall_health = all(health_indicators.values())
        
        return {
            "system_status": "healthy" if overall_health else "issues_detected",
            "timestamp": now,
            "database": {
                "status": db_status,
                "collections": collection_sizes
            },
            "activity": recent_activity,
            "health_indicators": health_indicators,
            "uptime_check": "system_operational"
        }
    except Exception as e:
        logger.error(f"Error checking system status: {e}")
        raise HTTPException(status_code=500, detail="Error checking system status")

@router.post("/bulk-operations/update-creators")
async def bulk_update_creators(
    request: BulkUpdateRequest,
    admin: str = Depends(get_current_admin)
):
    """Bulk update creator records (use with caution)"""
    if request.confirmation != "CONFIRM_BULK_UPDATE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_BULK_UPDATE'")
    
    try:
        # Default filter criteria if none provided
        filter_criteria = request.filter_criteria or {}
        update_fields = request.update_fields
        
        # Prevent dangerous operations
        dangerous_fields = ["_id", "username", "followers_count"]
        if any(field in update_fields for field in dangerous_fields):
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot bulk update critical fields: {dangerous_fields}"
            )
        
        # Count affected documents first
        affected_count = await creators_collection.count_documents(filter_criteria)
        
        if affected_count > 1000:  # Safety limit
            raise HTTPException(
                status_code=400, 
                detail=f"Bulk operation would affect {affected_count} records. Limit is 1000."
            )
        
        # Add update metadata
        update_data = {
            **update_fields,
            "bulk_updated_at": datetime.now(timezone.utc),
            "bulk_updated_by": admin
        }
        
        # Perform the update
        result = await creators_collection.update_many(
            filter_criteria,
            {"$set": update_data}
        )
        
        return {
            "operation": "bulk_update_creators",
            "filter_criteria": filter_criteria,
            "update_fields": update_fields,
            "matched_count": result.matched_count,
            "modified_count": result.modified_count,
            "performed_by": admin,
            "performed_at": datetime.now(timezone.utc)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in bulk update creators: {e}")
        raise HTTPException(status_code=500, detail="Error in bulk update operation")

@router.get("/logs/recent-activity")
async def get_recent_admin_activity(
    hours: int = Query(24, description="Hours of activity to retrieve"),
    admin: str = Depends(get_current_admin)
):
    """Get recent admin activity logs"""
    try:
        # This would typically query an audit log collection
        # For now, we'll simulate recent activity from timestamps in our collections
        
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        
        # Check for recent admin actions in various collections
        activity_summary = {
            "period_hours": hours,
            "cutoff_time": cutoff_time,
            "activities": []
        }
        
        # Check for recently created/updated records with admin metadata
        recent_orders = await orders_collection.count_documents({
            "updated_at": {"$gte": cutoff_time},
            "updated_by": {"$exists": True}
        })
        
        recent_creator_updates = await creators_collection.count_documents({
            "updated_at": {"$gte": cutoff_time},
            "updated_by": {"$exists": True}
        })
        
        recent_notifications = await notifications_collection.count_documents({
            "created_at": {"$gte": cutoff_time}
        })
        
        if recent_orders > 0:
            activity_summary["activities"].append({
                "type": "order_management",
                "count": recent_orders,
                "description": f"{recent_orders} orders modified by admin"
            })
        
        if recent_creator_updates > 0:
            activity_summary["activities"].append({
                "type": "creator_management",
                "count": recent_creator_updates,
                "description": f"{recent_creator_updates} creators updated by admin"
            })
        
        if recent_notifications > 0:
            activity_summary["activities"].append({
                "type": "notification_management",
                "count": recent_notifications,
                "description": f"{recent_notifications} notifications sent"
            })
        
        return activity_summary
    except Exception as e:
        logger.error(f"Error fetching recent activity: {e}")
        raise HTTPException(status_code=500, detail="Error fetching recent admin activity")
