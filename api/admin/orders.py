# Order management endpoints
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List
from database.mongo import orders_collection, carts_collection
from bson import ObjectId
import traceback
from datetime import datetime, timezone
from .dependencies import get_current_admin, logger

router = APIRouter(prefix="/admin/orders", tags=["Admin - Orders"])

@router.get("", response_model=List[dict])
async def list_orders(admin: str = Depends(get_current_admin)):
    """Get all orders"""
    try:
        cursor = orders_collection.find({})
        orders = []
        async for o in cursor:
            o["_id"] = str(o["_id"])
            orders.append(o)
        return orders
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Error fetching orders")

@router.delete("/{order_id}")
async def delete_order(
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
        
        # Store deletion log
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

@router.put("/{order_id}/status")
async def update_order_status(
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

@router.get("/export")
async def export_orders(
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
