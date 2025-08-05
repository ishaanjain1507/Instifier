# Analytics and reporting endpoints
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Dict, List, Optional
from database.mongo import users_collection, creators_collection, orders_collection, carts_collection
from datetime import datetime, timezone, timedelta
from .dependencies import get_current_admin, logger, parse_count
import asyncio

router = APIRouter(prefix="/admin/analytics", tags=["Admin - Analytics"])

@router.get("/dashboard")
async def get_dashboard_stats(admin: str = Depends(get_current_admin)):
    """Get comprehensive dashboard statistics"""
    try:
        # Run all queries concurrently for better performance
        stats = await asyncio.gather(
            users_collection.count_documents({}),
            creators_collection.count_documents({}),
            orders_collection.count_documents({}),
            carts_collection.count_documents({}),
            users_collection.count_documents({"is_admin": True}),
            users_collection.count_documents({"is_banned": True}),
            orders_collection.count_documents({"status": "completed"}),
            orders_collection.count_documents({"status": "pending"}),
            orders_collection.count_documents({"status": "processing"}),
            orders_collection.count_documents({"status": "cancelled"}),
            return_exceptions=True
        )
        
        # Calculate recent activity (last 7 days)
        seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
        recent_stats = await asyncio.gather(
            users_collection.count_documents({"created_at": {"$gte": seven_days_ago}}),
            orders_collection.count_documents({"created_at": {"$gte": seven_days_ago}}),
            creators_collection.count_documents({"created_at": {"$gte": seven_days_ago}}),
            return_exceptions=True
        )
        
        return {
            "overview": {
                "total_users": stats[0],
                "total_creators": stats[1],
                "total_orders": stats[2],
                "active_carts": stats[3],
                "admin_users": stats[4],
                "banned_users": stats[5]
            },
            "orders": {
                "completed": stats[6],
                "pending": stats[7],
                "processing": stats[8],
                "cancelled": stats[9]
            },
            "recent_activity": {
                "new_users_7d": recent_stats[0],
                "new_orders_7d": recent_stats[1],
                "new_creators_7d": recent_stats[2]
            },
            "calculated_at": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching dashboard stats: {e}")
        raise HTTPException(status_code=500, detail="Error fetching dashboard statistics")

@router.get("/users/growth")
async def get_user_growth(
    days: int = Query(30, description="Number of days to analyze"),
    admin: str = Depends(get_current_admin)
):
    """Get user growth analytics over specified period"""
    try:
        start_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        # Aggregate user registrations by date
        pipeline = [
            {"$match": {"created_at": {"$gte": start_date}}},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"_id": 1}}
        ]
        
        cursor = users_collection.aggregate(pipeline)
        daily_signups = []
        total_new_users = 0
        
        async for doc in cursor:
            daily_signups.append({
                "date": doc["_id"],
                "new_users": doc["count"]
            })
            total_new_users += doc["count"]
        
        # Calculate growth rate
        total_users = await users_collection.count_documents({})
        growth_rate = round((total_new_users / (total_users - total_new_users)) * 100, 2) if total_users > total_new_users else 0
        
        return {
            "period_days": days,
            "total_new_users": total_new_users,
            "growth_rate_percentage": growth_rate,
            "daily_breakdown": daily_signups,
            "analysis_date": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching user growth analytics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching user growth analytics")

@router.get("/orders/analytics")
async def get_order_analytics(
    days: int = Query(30, description="Number of days to analyze"),
    admin: str = Depends(get_current_admin)
):
    """Get comprehensive order analytics"""
    try:
        start_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        # Orders by status over time
        status_pipeline = [
            {"$match": {"created_at": {"$gte": start_date}}},
            {
                "$group": {
                    "_id": {
                        "status": "$status",
                        "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}
                    },
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"_id.date": 1}}
        ]
        
        # Service type distribution
        service_pipeline = [
            {"$match": {"created_at": {"$gte": start_date}}},
            {"$unwind": "$items"},
            {
                "$group": {
                    "_id": "$items.option",
                    "count": {"$sum": 1},
                    "total_amount": {"$sum": {"$toDouble": "$items.price"}}
                }
            }
        ]
        
        # Revenue by day
        revenue_pipeline = [
            {"$match": {"created_at": {"$gte": start_date}, "status": "completed"}},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "revenue": {"$sum": {"$toDouble": "$total_amount"}},
                    "order_count": {"$sum": 1}
                }
            },
            {"$sort": {"_id": 1}}
        ]
        
        # Execute all pipelines concurrently
        status_cursor = orders_collection.aggregate(status_pipeline)
        service_cursor = orders_collection.aggregate(service_pipeline)
        revenue_cursor = orders_collection.aggregate(revenue_pipeline)
        
        status_data = [doc async for doc in status_cursor]
        service_data = [doc async for doc in service_cursor]
        revenue_data = [doc async for doc in revenue_cursor]
        
        # Calculate totals
        total_revenue = sum(doc["revenue"] for doc in revenue_data)
        total_orders_period = sum(doc["order_count"] for doc in revenue_data)
        average_order_value = round(total_revenue / total_orders_period, 2) if total_orders_period > 0 else 0
        
        return {
            "period_days": days,
            "summary": {
                "total_revenue": total_revenue,
                "total_orders": total_orders_period,
                "average_order_value": average_order_value
            },
            "daily_revenue": revenue_data,
            "orders_by_status": status_data,
            "service_distribution": service_data,
            "analysis_date": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching order analytics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching order analytics")

@router.get("/creators/analytics")
async def get_creator_analytics(
    admin: str = Depends(get_current_admin)
):
    """Get creator analytics and insights"""
    try:
        # Creator engagement metrics
        engagement_pipeline = [
            {
                "$group": {
                    "_id": None,
                    "avg_followers": {"$avg": {"$toInt": "$followers_count"}},
                    "total_creators": {"$sum": 1},
                    "verified_count": {
                        "$sum": {"$cond": [{"$eq": ["$verified", True]}, 1, 0]}
                    }
                }
            }
        ]
        
        # Top categories
        category_pipeline = [
            {"$unwind": "$category"},
            {
                "$group": {
                    "_id": "$category",
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        
        # Geographic distribution
        location_pipeline = [
            {"$match": {"location": {"$exists": True, "$ne": ""}}},
            {
                "$group": {
                    "_id": "$location",
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": 15}
        ]
        
        # Execute pipelines
        engagement_cursor = creators_collection.aggregate(engagement_pipeline)
        category_cursor = creators_collection.aggregate(category_pipeline)
        location_cursor = creators_collection.aggregate(location_pipeline)
        
        engagement_data = [doc async for doc in engagement_cursor]
        category_data = [doc async for doc in category_cursor]
        location_data = [doc async for doc in location_cursor]
        
        # Additional stats
        total_creators = await creators_collection.count_documents({})
        verified_creators = await creators_collection.count_documents({"verified": True})
        creators_with_bio = await creators_collection.count_documents({"bio": {"$exists": True, "$ne": ""}})
        
        return {
            "overview": {
                "total_creators": total_creators,
                "verified_creators": verified_creators,
                "verification_rate": round((verified_creators / total_creators) * 100, 2) if total_creators > 0 else 0,
                "creators_with_bio": creators_with_bio,
                "bio_completion_rate": round((creators_with_bio / total_creators) * 100, 2) if total_creators > 0 else 0
            },
            "engagement": engagement_data[0] if engagement_data else {},
            "top_categories": category_data,
            "geographic_distribution": location_data,
            "analysis_date": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching creator analytics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching creator analytics")

@router.get("/performance/health")
async def get_system_health(admin: str = Depends(get_current_admin)):
    """Get system performance and health metrics"""
    try:
        # Database collection stats
        collections_stats = {}
        collections = [
            ("users", users_collection),
            ("creators", creators_collection),
            ("orders", orders_collection),
            ("carts", carts_collection)
        ]
        
        for name, collection in collections:
            # Get basic stats
            doc_count = await collection.count_documents({})
            
            # Sample recent activity (last 24 hours)
            yesterday = datetime.now(timezone.utc) - timedelta(days=1)
            recent_activity = await collection.count_documents(
                {"created_at": {"$gte": yesterday}}
            ) if name != "carts" else 0  # Carts might not have created_at
            
            collections_stats[name] = {
                "total_documents": doc_count,
                "recent_activity_24h": recent_activity
            }
        
        # Error indicators
        error_indicators = {
            "failed_orders": await orders_collection.count_documents({"status": "failed"}),
            "banned_users": await users_collection.count_documents({"is_banned": True}),
            "incomplete_creators": await creators_collection.count_documents({
                "$or": [
                    {"username": {"$exists": False}},
                    {"followers_count": {"$exists": False}}
                ]
            })
        }
        
        # Calculate health score (0-100)
        total_users = collections_stats["users"]["total_documents"]
        banned_rate = (error_indicators["banned_users"] / total_users) * 100 if total_users > 0 else 0
        
        total_orders = collections_stats["orders"]["total_documents"]
        failure_rate = (error_indicators["failed_orders"] / total_orders) * 100 if total_orders > 0 else 0
        
        health_score = max(0, 100 - (banned_rate * 2) - (failure_rate * 5))
        
        return {
            "health_score": round(health_score, 1),
            "status": "healthy" if health_score >= 80 else "warning" if health_score >= 60 else "critical",
            "collections": collections_stats,
            "error_indicators": error_indicators,
            "recommendations": [
                "Monitor failed orders if count is high",
                "Review banned users for patterns",
                "Update incomplete creator profiles"
            ] if health_score < 80 else ["System is operating normally"],
            "last_checked": datetime.now(timezone.utc)
        }
    except Exception as e:
        logger.error(f"Error fetching system health: {e}")
        raise HTTPException(status_code=500, detail="Error fetching system health metrics")

@router.get("/export/summary")
async def export_analytics_summary(
    format: str = Query("json", description="Export format: json or csv"),
    admin: str = Depends(get_current_admin)
):
    """Export comprehensive analytics summary"""
    try:
        # Get all key metrics
        dashboard_stats = await get_dashboard_stats(admin)
        user_growth = await get_user_growth(30, admin)
        order_analytics = await get_order_analytics(30, admin)
        creator_analytics = await get_creator_analytics(admin)
        system_health = await get_system_health(admin)
        
        summary = {
            "report_generated": datetime.now(timezone.utc),
            "report_period": "Last 30 days",
            "dashboard": dashboard_stats,
            "user_growth": user_growth,
            "order_analytics": order_analytics,
            "creator_analytics": creator_analytics,
            "system_health": system_health
        }
        
        if format.lower() == "csv":
            # For CSV, flatten the most important metrics
            csv_data = {
                "metric": [
                    "Total Users", "Total Creators", "Total Orders", "Active Carts",
                    "New Users (30d)", "New Orders (30d)", "Total Revenue (30d)",
                    "Average Order Value", "System Health Score"
                ],
                "value": [
                    dashboard_stats["overview"]["total_users"],
                    dashboard_stats["overview"]["total_creators"],
                    dashboard_stats["overview"]["total_orders"],
                    dashboard_stats["overview"]["active_carts"],
                    user_growth["total_new_users"],
                    order_analytics["summary"]["total_orders"],
                    order_analytics["summary"]["total_revenue"],
                    order_analytics["summary"]["average_order_value"],
                    system_health["health_score"]
                ]
            }
            return csv_data
        
        return summary
    except Exception as e:
        logger.error(f"Error exporting analytics summary: {e}")
        raise HTTPException(status_code=500, detail="Error exporting analytics summary")
