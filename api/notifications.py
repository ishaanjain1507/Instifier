# api/notifications.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from auth.dependencies import get_current_user
from services.in_app_notifications import in_app_notifications
from pydantic import BaseModel

router = APIRouter(prefix="/notifications", tags=["In-App Notifications"])

class NotificationResponse(BaseModel):
    _id: str
    title: str
    message: str
    type: str
    action_url: Optional[str]
    priority: str
    read: bool
    created_at: str
    read_at: Optional[str]
    metadata: dict

@router.get("/", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = Query(False, description="Get only unread notifications"),
    limit: int = Query(50, le=100, description="Maximum number of notifications to return"),
    user_email: str = Depends(get_current_user)
):
    """Get user's notifications"""
    notifications = await in_app_notifications.get_user_notifications(
        user_email=user_email,
        unread_only=unread_only,
        limit=limit
    )
    return notifications

@router.get("/count")
async def get_unread_count(user_email: str = Depends(get_current_user)):
    """Get count of unread notifications"""
    count = await in_app_notifications.get_unread_count(user_email)
    return {"unread_count": count}

@router.put("/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user_email: str = Depends(get_current_user)
):
    """Mark a specific notification as read"""
    success = await in_app_notifications.mark_as_read(notification_id, user_email)
    if not success:
        raise HTTPException(404, detail="Notification not found")
    return {"status": "success", "message": "Notification marked as read"}

@router.put("/mark-all-read")
async def mark_all_notifications_read(user_email: str = Depends(get_current_user)):
    """Mark all notifications as read"""
    await in_app_notifications.mark_all_as_read(user_email)
    return {"status": "success", "message": "All notifications marked as read"}

@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: str,
    user_email: str = Depends(get_current_user)
):
    """Delete a specific notification"""
    success = await in_app_notifications.delete_notification(notification_id, user_email)
    if not success:
        raise HTTPException(404, detail="Notification not found")
    return {"status": "success", "message": "Notification deleted"}

@router.post("/test")
async def create_test_notification(user_email: str = Depends(get_current_user)):
    """Create a test notification (for testing purposes)"""
    await in_app_notifications.create_notification(
        user_email=user_email,
        title="🧪 Test Notification",
        message="This is a test notification to verify the system is working correctly!",
        type="info",
        priority="normal"
    )
    return {"status": "success", "message": "Test notification created"}
