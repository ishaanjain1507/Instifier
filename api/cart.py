import traceback
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from typing import List, Literal
from database.mongo import carts_collection
from auth.dependencies import get_current_user


router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)

class CartItem(BaseModel):
    creator_id: str
    option: Literal["2story", "reel+story"]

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

@router.get("/view")
async def view_cart(user_email: str = Depends(get_current_user)):
    try:
        cart = await carts_collection.find_one({"user_id": user_email})
        return {"items": cart.get("items", []) if cart else []}
    except Exception:
        raise HTTPException(500, detail="Error fetching cart")
