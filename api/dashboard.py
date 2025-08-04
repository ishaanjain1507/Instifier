# api/dashboard.py
from fastapi import APIRouter, HTTPException
from database.mongo import creators_collection
import logging

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
logger = logging.getLogger(__name__)

@router.get("/stats")
async def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        # Get total creators count
        total_creators = await creators_collection.count_documents({})
        
        # Get creators by follower ranges
        micro_influencers = await creators_collection.count_documents({
            "follower_count": {"$gte": 1000, "$lt": 10000}
        })
        
        macro_influencers = await creators_collection.count_documents({
            "follower_count": {"$gte": 10000, "$lt": 100000}
        })
        
        mega_influencers = await creators_collection.count_documents({
            "follower_count": {"$gte": 100000}
        })
        
        # Get average engagement rate
        pipeline = [
            {"$match": {"engagement_rate": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": None, "avg_engagement": {"$avg": "$engagement_rate"}}}
        ]
        avg_engagement_result = creators_collection.aggregate(pipeline)
        avg_engagement = 0
        async for result in avg_engagement_result:
            avg_engagement = round(result.get("avg_engagement", 0), 2)
        
        return {
            "total_creators": total_creators,
            "micro_influencers": micro_influencers,
            "macro_influencers": macro_influencers,
            "mega_influencers": mega_influencers,
            "avg_engagement_rate": avg_engagement,
            "recent_activity": []  # Can be expanded to show recent actions
        }
    except Exception:
        logger.exception("Error fetching dashboard stats")
        raise HTTPException(status_code=500, detail="Error fetching dashboard statistics")
