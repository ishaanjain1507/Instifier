# Admin module for organized admin API endpoints
from .creators import router as creators_router
from .orders import router as orders_router
from .users import router as users_router
from .notifications import router as notifications_router
from .analytics import router as analytics_router
from .utils import router as utils_router

# All admin routers for easy import
admin_routers = [
    creators_router,
    orders_router,
    users_router,
    notifications_router,
    analytics_router,
    utils_router
]

# Export all routers for main app registration
__all__ = [
    "creators_router",
    "orders_router", 
    "users_router",
    "notifications_router",
    "analytics_router",
    "utils_router",
    "admin_routers"
]
