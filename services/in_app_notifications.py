# services/in_app_notifications.py
import asyncio
from datetime import datetime, timezone, timedelta
from database.mongo import db
from bson import ObjectId
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# Collections
notifications_collection = db["notifications"]
notification_preferences_collection = db["notification_preferences"]

class InAppNotificationService:
    
    @staticmethod
    async def create_notification(
        user_email: str,
        title: str,
        message: str,
        type: str = "info",  # info, success, warning, error
        action_url: str = None,
        priority: str = "normal",  # low, normal, high, urgent
        metadata: Dict[str, Any] = None
    ):
        """Create a new in-app notification for a user"""
        try:
            notification = {
                "user_email": user_email,
                "title": title,
                "message": message,
                "type": type,
                "action_url": action_url,
                "priority": priority,
                "metadata": metadata or {},
                "read": False,
                "created_at": datetime.now(timezone.utc),
                "read_at": None
            }
            
            result = await notifications_collection.insert_one(notification)
            logger.info(f"Created notification for {user_email}: {title}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Failed to create notification: {e}")
            return None
    
    @staticmethod
    async def get_user_notifications(
        user_email: str,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[Dict]:
        """Get notifications for a user"""
        try:
            query = {"user_email": user_email}
            if unread_only:
                query["read"] = False
            
            cursor = notifications_collection.find(query).sort("created_at", -1).limit(limit)
            notifications = []
            
            async for notification in cursor:
                notification["_id"] = str(notification["_id"])
                
                # Convert datetime objects to ISO format strings
                if "created_at" in notification and notification["created_at"]:
                    notification["created_at"] = notification["created_at"].isoformat()
                
                if "read_at" in notification and notification["read_at"]:
                    notification["read_at"] = notification["read_at"].isoformat()
                
                if "expires_at" in notification and notification["expires_at"]:
                    notification["expires_at"] = notification["expires_at"].isoformat()
                
                notifications.append(notification)
            
            return notifications
            
        except Exception as e:
            logger.error(f"Failed to get notifications for {user_email}: {e}")
            return []
    
    @staticmethod
    async def mark_as_read(notification_id: str, user_email: str) -> bool:
        """Mark a notification as read"""
        try:
            result = await notifications_collection.update_one(
                {"_id": ObjectId(notification_id), "user_email": user_email},
                {
                    "$set": {
                        "read": True,
                        "read_at": datetime.now(timezone.utc)
                    }
                }
            )
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {e}")
            return False
    
    @staticmethod
    async def mark_all_as_read(user_email: str) -> bool:
        """Mark all notifications as read for a user"""
        try:
            result = await notifications_collection.update_many(
                {"user_email": user_email, "read": False},
                {
                    "$set": {
                        "read": True,
                        "read_at": datetime.now(timezone.utc)
                    }
                }
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark all notifications as read: {e}")
            return False
    
    @staticmethod
    async def get_unread_count(user_email: str) -> int:
        """Get count of unread notifications"""
        try:
            count = await notifications_collection.count_documents({
                "user_email": user_email,
                "read": False
            })
            return count
            
        except Exception as e:
            logger.error(f"Failed to get unread count: {e}")
            return 0
    
    @staticmethod
    async def delete_notification(notification_id: str, user_email: str) -> bool:
        """Delete a notification"""
        try:
            result = await notifications_collection.delete_one({
                "_id": ObjectId(notification_id),
                "user_email": user_email
            })
            return result.deleted_count > 0
            
        except Exception as e:
            logger.error(f"Failed to delete notification: {e}")
            return False
    
    @staticmethod
    async def cleanup_old_notifications(days_old: int = 30):
        """Clean up old notifications"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_old)
            result = await notifications_collection.delete_many({
                "created_at": {"$lt": cutoff_date},
                "read": True
            })
            logger.info(f"Cleaned up {result.deleted_count} old notifications")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old notifications: {e}")

    # Business-specific notification creators
    @staticmethod
    async def notify_user_welcome(user_email: str):
        """Welcome notification for new users"""
        await InAppNotificationService.create_notification(
            user_email=user_email,
            title="🎉 Welcome to Instifier!",
            message="Discover amazing creators and build your perfect campaign. Start exploring now!",
            type="success",
            action_url="/creators",
            priority="normal",
            metadata={"category": "welcome"}
        )
    
    @staticmethod
    async def notify_order_confirmation(user_email: str, order_id: str, total_amount: float):
        """Order confirmation notification"""
        await InAppNotificationService.create_notification(
            user_email=user_email,
            title="✅ Order Confirmed!",
            message=f"Your order has been confirmed. Total: ₹{total_amount}. We'll process it shortly.",
            type="success",
            action_url=f"/orders/{order_id}",
            priority="high",
            metadata={"category": "order", "order_id": order_id, "amount": total_amount}
        )
    
    @staticmethod
    async def notify_order_processing(user_email: str, order_id: str):
        """Order processing notification"""
        await InAppNotificationService.create_notification(
            user_email=user_email,
            title="⏳ Order Processing",
            message="Great news! Your order is now being processed by our team.",
            type="info",
            action_url=f"/orders/{order_id}",
            priority="normal",
            metadata={"category": "order", "order_id": order_id}
        )
    
    @staticmethod
    async def notify_order_completed(user_email: str, order_id: str):
        """Order completion notification"""
        await InAppNotificationService.create_notification(
            user_email=user_email,
            title="🎊 Order Completed!",
            message="Your campaign is ready! Check your results and let us know how it went.",
            type="success",
            action_url=f"/orders/{order_id}",
            priority="high",
            metadata={"category": "order", "order_id": order_id}
        )
    
    @staticmethod
    async def notify_creator_featured(user_email: str, creator_username: str):
        """Notify when a shortlisted creator is featured"""
        await InAppNotificationService.create_notification(
            user_email=user_email,
            title="⭐ Creator Update",
            message=f"@{creator_username} from your shortlist is trending! Check out their latest content.",
            type="info",
            action_url=f"/creators/{creator_username}",
            priority="low",
            metadata={"category": "creator", "creator": creator_username}
        )
    
    # Admin notifications
    @staticmethod
    async def notify_admin_new_user(admin_email: str, new_user_email: str):
        """Notify admin of new user registration"""
        await InAppNotificationService.create_notification(
            user_email=admin_email,
            title="👤 New User Registered",
            message=f"New user joined: {new_user_email}",
            type="info",
            action_url="/admin/users",
            priority="normal",
            metadata={"category": "admin", "new_user": new_user_email}
        )
    
    @staticmethod
    async def notify_admin_new_order(admin_email: str, order_id: str, customer_email: str, amount: float):
        """Notify admin of new order"""
        await InAppNotificationService.create_notification(
            user_email=admin_email,
            title="💰 New Order Received",
            message=f"Order ₹{amount} from {customer_email}. Requires processing.",
            type="success",
            action_url=f"/admin/orders/{order_id}",
            priority="high",
            metadata={"category": "admin", "order_id": order_id, "customer": customer_email, "amount": amount}
        )

# Global instance
in_app_notifications = InAppNotificationService()
