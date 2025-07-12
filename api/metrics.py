# api/metrics.py
from fastapi import APIRouter, HTTPException
from services.weekly_metrics import get_weekly_deltas

router = APIRouter(prefix="/metrics", tags=["Metrics"])

@router.get("/weekly/{username}")
async def weekly(username: str):
    data = await get_weekly_deltas(username)
    if not data:
        raise HTTPException(404, "Not enough snapshots yet; need at least 7 days")
    return data