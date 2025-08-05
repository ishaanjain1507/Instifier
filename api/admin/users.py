# User management endpoints
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List
from database.mongo import users_collection, carts_collection, orders_collection
from bson import ObjectId
from datetime import datetime, timezone
from .dependencies import get_current_admin, logger

router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])

@router.get("", response_model=List[dict])
async def list_users(admin: str = Depends(get_current_admin)):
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

@router.delete("/{user_id}")
async def delete_user(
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

@router.put("/{user_id}/ban")
async def ban_user(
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

@router.put("/{user_id}/unban")
async def unban_user(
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

@router.post("/{user_id}/promote-admin")
async def promote_user_to_admin(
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

@router.post("/{user_id}/demote-admin")
async def demote_admin_to_user(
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

@router.get("/{user_id}/cart")
async def get_user_cart(
    user_id: str,
    admin: str = Depends(get_current_admin)
):
    """Get a specific user's cart (admin only)"""
    try:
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

@router.post("/bulk-delete")
async def bulk_delete_users(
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