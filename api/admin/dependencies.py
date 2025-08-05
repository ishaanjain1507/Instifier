# Shared dependencies and utilities for admin modules
from fastapi import HTTPException, Depends
from database.mongo import users_collection
from auth.dependencies import get_current_user
import pandas as pd
import re
import logging

logger = logging.getLogger(__name__)

async def get_current_admin(user_email: str = Depends(get_current_user)):
    """Dependency to ensure current user is an admin"""
    user = await users_collection.find_one({"email": user_email})
    if not user or not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user_email

def parse_count(val):
    """Parse follower/count strings with K/M/B suffixes"""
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
