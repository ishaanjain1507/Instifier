# Notification management endpoints
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from database.mongo import users_collection, notifications_collection
from datetime import datetime, timezone
from .dependencies import get_current_admin, logger
import uuid

router = APIRouter(prefix="/admin/notifications", tags=["Admin - Notifications"])

@router.post("/broadcast")
async def broadcast_notification(
    title: str = Query(..., description="Notification title"),
    message: str = Query(..., description="Notification message"),
    priority: str = Query("normal", description="Priority level: low, normal, high, urgent"),
    expires_at: Optional[str] = Query(None, description="Expiration datetime (ISO format)"),
    target_users: Optional[List[str]] = None,  # If None, sends to all users
    admin: str = Depends(get_current_admin)
):
    """Send broadcast notification to users"""
    try:
        # Validate priority
        valid_priorities = ["low", "normal", "high", "urgent"]
        if priority not in valid_priorities:
            raise HTTPException(status_code=400, detail=f"Priority must be one of: {valid_priorities}")
        
        # Parse expiration date if provided
        expires_datetime = None
        if expires_at:
            try:
                expires_datetime = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid datetime format. Use ISO format")
        
        # Get target users
        if target_users:
            # Validate user IDs exist
            user_count = await users_collection.count_documents({"email": {"$in": target_users}})
            if user_count != len(target_users):
                raise HTTPException(status_code=400, detail="Some target users not found")
            recipients = target_users
        else:
            # Get all user emails
            cursor = users_collection.find({}, {"email": 1})
            recipients = [user["email"] async for user in cursor]
        
        # Create notification document
        notification_id = str(uuid.uuid4())
        notification = {
            "id": notification_id,
            "title": title,
            "message": message,
            "priority": priority,
            "type": "broadcast",
            "created_at": datetime.now(timezone.utc),
            "created_by": admin,
            "expires_at": expires_datetime,
            "recipients": recipients,
            "read_by": [],  # Track who has read it
            "status": "active"
        }
        
        # Store in notifications collection
        await notifications_collection.insert_one(notification)
        
        return {
            "message": "Notification broadcast successfully",
            "notification_id": notification_id,
            "recipients_count": len(recipients),
            "priority": priority,
            "expires_at": expires_datetime
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error broadcasting notification: {e}")
        raise HTTPException(status_code=500, detail="Error broadcasting notification")

@router.get("")
async def list_notifications(
    status: Optional[str] = Query(None, description="Filter by status: active, expired, deleted"),
    priority: Optional[str] = Query(None, description="Filter by priority: low, normal, high, urgent"),
    admin: str = Depends(get_current_admin)
):
    """Get all notifications with optional filtering"""
    try:
        # Build filter query
        filter_query = {}
        if status:
            filter_query["status"] = status
        if priority:
            filter_query["priority"] = priority
        
        # Get notifications sorted by creation date (newest first)
        cursor = notifications_collection.find(filter_query).sort("created_at", -1)
        notifications = []
        
        async for notification in cursor:
            # Calculate read statistics
            total_recipients = len(notification.get("recipients", []))
            read_count = len(notification.get("read_by", []))
            
            notification_data = {
                "id": notification["id"],
                "title": notification["title"],
                "message": notification["message"],
                "priority": notification["priority"],
                "type": notification["type"],
                "created_at": notification["created_at"],
                "created_by": notification["created_by"],
                "expires_at": notification.get("expires_at"),
                "status": notification["status"],
                "recipients_count": total_recipients,
                "read_count": read_count,
                "read_percentage": round((read_count / total_recipients * 100) if total_recipients > 0 else 0, 2)
            }
            notifications.append(notification_data)
        
        return notifications
    except Exception as e:
        logger.error(f"Error fetching notifications: {e}")
        raise HTTPException(status_code=500, detail="Error fetching notifications")

@router.get("/{notification_id}")
async def get_notification_details(
    notification_id: str,
    admin: str = Depends(get_current_admin)
):
    """Get detailed information about a specific notification"""
    try:
        notification = await notifications_collection.find_one({"id": notification_id})
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        # Get detailed read status
        read_by_details = []
        if notification.get("read_by"):
            for user_email in notification["read_by"]:
                user = await users_collection.find_one({"email": user_email}, {"name": 1, "email": 1})
                if user:
                    read_by_details.append({
                        "email": user_email,
                        "name": user.get("name", "Unknown")
                    })
        
        return {
            "id": notification["id"],
            "title": notification["title"],
            "message": notification["message"],
            "priority": notification["priority"],
            "type": notification["type"],
            "created_at": notification["created_at"],
            "created_by": notification["created_by"],
            "expires_at": notification.get("expires_at"),
            "status": notification["status"],
            "recipients": notification.get("recipients", []),
            "read_by": notification.get("read_by", []),
            "read_by_details": read_by_details,
            "recipients_count": len(notification.get("recipients", [])),
            "read_count": len(notification.get("read_by", []))
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching notification details: {e}")
        raise HTTPException(status_code=500, detail="Error fetching notification details")

@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: str,
    confirmation: str = Query(..., description="Must be 'CONFIRM_DELETE' to proceed"),
    admin: str = Depends(get_current_admin)
):
    """Delete a notification (requires confirmation)"""
    if confirmation != "CONFIRM_DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation. Must provide 'CONFIRM_DELETE'")
    
    try:
        # Check if notification exists
        notification = await notifications_collection.find_one({"id": notification_id})
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        # Mark as deleted instead of actually deleting (for audit trail)
        result = await notifications_collection.update_one(
            {"id": notification_id},
            {
                "$set": {
                    "status": "deleted",
                    "deleted_at": datetime.now(timezone.utc),
                    "deleted_by": admin
                }
            }
        )
        
        return {
            "message": "Notification deleted successfully",
            "notification_id": notification_id,
            "title": notification["title"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting notification: {e}")
        raise HTTPException(status_code=500, detail="Error deleting notification")

@router.put("/{notification_id}/expire")
async def expire_notification(
    notification_id: str,
    admin: str = Depends(get_current_admin)
):
    """Manually expire a notification"""
    try:
        result = await notifications_collection.update_one(
            {"id": notification_id, "status": "active"},
            {
                "$set": {
                    "status": "expired",
                    "expired_at": datetime.now(timezone.utc),
                    "expired_by": admin
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Active notification not found")
        
        return {"message": "Notification expired successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error expiring notification: {e}")
        raise HTTPException(status_code=500, detail="Error expiring notification")

@router.post("/personal")
async def send_personal_notification(
    user_email: str = Query(..., description="Target user email"),
    title: str = Query(..., description="Notification title"),
    message: str = Query(..., description="Notification message"),
    priority: str = Query("normal", description="Priority level"),
    admin: str = Depends(get_current_admin)
):
    """Send personal notification to a specific user"""
    try:
        # Validate priority
        valid_priorities = ["low", "normal", "high", "urgent"]
        if priority not in valid_priorities:
            raise HTTPException(status_code=400, detail=f"Priority must be one of: {valid_priorities}")
        
        # Check if user exists
        user = await users_collection.find_one({"email": user_email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Create personal notification
        notification_id = str(uuid.uuid4())
        notification = {
            "id": notification_id,
            "title": title,
            "message": message,
            "priority": priority,
            "type": "personal",
            "created_at": datetime.now(timezone.utc),
            "created_by": admin,
            "recipients": [user_email],
            "read_by": [],
            "status": "active"
        }
        
        await notifications_collection.insert_one(notification)
        
        return {
            "message": "Personal notification sent successfully",
            "notification_id": notification_id,
            "recipient": user_email,
            "priority": priority
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending personal notification: {e}")
        raise HTTPException(status_code=500, detail="Error sending personal notification")

@router.get("/analytics/summary")
async def get_notification_analytics(
    admin: str = Depends(get_current_admin)
):
    """Get notification analytics summary"""
    try:
        # Count notifications by status
        total_notifications = await notifications_collection.count_documents({})
        active_notifications = await notifications_collection.count_documents({"status": "active"})
        expired_notifications = await notifications_collection.count_documents({"status": "expired"})
        deleted_notifications = await notifications_collection.count_documents({"status": "deleted"})
        
        # Count by priority
        high_priority = await notifications_collection.count_documents({"priority": "high"})
        urgent_priority = await notifications_collection.count_documents({"priority": "urgent"})
        
        # Count by type
        broadcast_count = await notifications_collection.count_documents({"type": "broadcast"})
        personal_count = await notifications_collection.count_documents({"type": "personal"})
        
        # Calculate average read rates
        cursor = notifications_collection.find({"status": "active"})
        total_read_rate = 0
        notification_count = 0
        
        async for notification in cursor:
            recipients = len(notification.get("recipients", []))
            read_count = len(notification.get("read_by", []))
            if recipients > 0:
                read_rate = (read_count / recipients) * 100
                total_read_rate += read_rate
                notification_count += 1
        
        average_read_rate = round(total_read_rate / notification_count if notification_count > 0 else 0, 2)
        
        return {
            "total_notifications": total_notifications,
            "by_status": {
                "active": active_notifications,
                "expired": expired_notifications,
                "deleted": deleted_notifications
            },
            "by_priority": {
                "high": high_priority,
                "urgent": urgent_priority,
                "normal_and_low": total_notifications - high_priority - urgent_priority
            },
            "by_type": {
                "broadcast": broadcast_count,
                "personal": personal_count
            },
            "average_read_rate": f"{average_read_rate}%"
        }
    except Exception as e:
        logger.error(f"Error fetching notification analytics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching notification analytics")
