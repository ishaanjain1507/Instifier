import traceback
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from typing import List, Literal
from database.mongo import carts_collection, orders_collection, creators_collection
from auth.dependencies import get_current_user
from services.notifications import notification_service
from datetime import datetime, timezone
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)

class CartItem(BaseModel):
    creator_id: str
    option: Literal["collaborate", "hire", "shortlist", "2story", "reel+story"]

class CartPayload(BaseModel):
    items: List[CartItem]  # ✅ correct field name and type


@router.post("/add")
async def add_to_cart(
    payload: CartPayload,
    user_email: str = Depends(get_current_user),
):
    await carts_collection.update_one(
        {"user_id": user_email},  # ✅ email
        {"$set": {"items": [i.dict() for i in payload.items]}},
        upsert=True,
    )
    return {"status": "success"}

@router.post("/bulk-add")
async def bulk_add_to_cart(
    payload: CartPayload,
    user_email: str = Depends(get_current_user),
):
    """Add multiple items to cart, merging with existing items"""
    try:
        # Get existing cart
        existing_cart = await carts_collection.find_one({"user_id": user_email})
        existing_items = existing_cart.get("items", []) if existing_cart else []
        
        # Create a map of existing items by creator_id for easy lookup
        existing_map = {item["creator_id"]: item for item in existing_items}
        
        # Add or update items
        for new_item in payload.items:
            existing_map[new_item.creator_id] = new_item.dict()
        
        # Convert back to list
        updated_items = list(existing_map.values())
        
        # Update cart
        await carts_collection.update_one(
            {"user_id": user_email},
            {
                "$set": {
                    "items": updated_items,
                    "updated_at": datetime.now(timezone.utc)
                }
            },
            upsert=True,
        )
        
        # Send notification to admin about cart update
        try:
            await notification_service.send_cart_update_alert(user_email, len(updated_items))
        except Exception as e:
            logger.warning(f"Failed to send cart update notification: {e}")
        
        return {"status": "success", "message": "Items added to cart successfully", "total_items": len(updated_items)}
        
    except Exception as e:
        logger.error(f"Error in bulk_add_to_cart: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Failed to add items to cart")

@router.get("/view")
async def view_cart(user_email: str = Depends(get_current_user)):
    try:
        cart = await carts_collection.find_one({"user_id": user_email})
        items = cart.get("items", []) if cart else []
        
        # Separate shortlisted items from service items
        shortlisted = [item for item in items if item.get("option") == "shortlist"]
        services = [item for item in items if item.get("option") in ["2story", "reel+story"]]
        
        return {
            "items": items,  # All items for backward compatibility
            "shortlisted": shortlisted,
            "services": services,
            "total_items": len(items)
        }
    except Exception:
        raise HTTPException(500, detail="Error fetching cart")

@router.post("/checkout")
async def checkout_cart(user_email: str = Depends(get_current_user)):
    """Process cart checkout and create an order"""
    try:
        # Get user's cart
        cart = await carts_collection.find_one({"user_id": user_email})
        if not cart or not cart.get("items"):
            raise HTTPException(400, detail="Cart is empty")
        
        # Define pricing structure
        PRICING = {
            "2story": 500,
            "reel+story": 1000,
            "shortlist": 0  # Shortlisted items have no price until converted to specific services
        }
        
        # Calculate total price and prepare order items
        order_items = []
        total_price = 0
        shortlisted_items = []
        
        for item in cart["items"]:
            creator_id = item["creator_id"]
            option = item["option"]
            
            # Verify creator exists
            creator = await creators_collection.find_one({"_id": ObjectId(creator_id)})
            if not creator:
                continue  # Skip invalid creators
            
            if option == "shortlist":
                # Shortlisted items cannot be directly ordered
                shortlisted_items.append({
                    "creator_id": creator_id,
                    "creator_username": creator.get("username", "Unknown"),
                    "option": option
                })
            else:
                # Regular service items
                price = PRICING.get(option, 0)
                order_items.append({
                    "creator_id": creator_id,
                    "creator_username": creator.get("username", "Unknown"),
                    "option": option,
                    "price": price
                })
                total_price += price
        
        # If there are shortlisted items, user needs to convert them to services first
        if shortlisted_items:
            raise HTTPException(400, detail={
                "message": "Cannot checkout with shortlisted items. Please convert shortlisted creators to specific services first.",
                "shortlisted_items": shortlisted_items
            })
        
        if not order_items:
            raise HTTPException(400, detail="No valid items in cart")
        
        # Create order
        order = {
            "user_email": user_email,
            "items": order_items,
            "total_price": total_price,
            "status": "pending",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        result = await orders_collection.insert_one(order)
        order_id = str(result.inserted_id)
        
        # Clear the cart after successful order
        await carts_collection.delete_one({"user_id": user_email})
        
        # Send notification to admin about new order
        try:
            notification_data = {
                "order_id": order_id,
                "user_email": user_email,
                "items": order_items,
                "total_price": total_price
            }
            await notification_service.notify_new_order(notification_data)
        except Exception as e:
            logger.error(f"Failed to send order notification: {e}")
        
        return {
            "status": "success",
            "message": "Order placed successfully",
            "order_id": order_id,
            "total_price": total_price,
            "items": order_items
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Checkout error: {e}")
        raise HTTPException(500, detail="Error processing checkout")

@router.get("/orders")
async def get_user_orders(user_email: str = Depends(get_current_user)):
    """Get all orders for the current user"""
    try:
        cursor = orders_collection.find({"user_email": user_email}).sort("created_at", -1)
        orders = []
        async for order in cursor:
            order["_id"] = str(order["_id"])
            orders.append(order)
        return {"orders": orders}
    except Exception as e:
        logger.error(f"Error fetching user orders: {e}")
        raise HTTPException(500, detail="Error fetching orders")

@router.put("/update-item")
async def update_cart_item(
    creator_id: str,
    new_option: Literal["2story", "reel+story", "shortlist"],
    user_email: str = Depends(get_current_user)
):
    """Update a specific item in the cart (e.g., convert shortlist to specific service)"""
    try:
        cart = await carts_collection.find_one({"user_id": user_email})
        if not cart:
            raise HTTPException(404, detail="Cart not found")
        
        items = cart.get("items", [])
        item_found = False
        
        for item in items:
            if item["creator_id"] == creator_id:
                item["option"] = new_option
                item_found = True
                break
        
        if not item_found:
            raise HTTPException(404, detail="Item not found in cart")
        
        await carts_collection.update_one(
            {"user_id": user_email},
            {"$set": {"items": items}}
        )
        
        return {"status": "success", "message": "Cart item updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating cart item: {e}")
        raise HTTPException(500, detail="Error updating cart item")
