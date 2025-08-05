import os
from pymongo import MongoClient
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio

load_dotenv()   

MONGO_URI = os.getenv("MONGO_URI")
client = AsyncIOMotorClient(MONGO_URI)
db = client["instagram_scraper"]
creators_collection = db["creators"]
users_collection = db["users"]
carts_collection = db["cart"]
orders_collection = db["orders"]
metrics_collection = db["post_metrics"]      
snapshots_collection = db["snapshots"]
notifications_collection = db["notifications"]


async def _ensure_indexes():
    await metrics_collection.create_index(
        [("username", 1), ("snapshot_date", 1)],
        unique=True,
        background=True,
    )
    # keep raw snapshots only 31 days to save space
    await metrics_collection.create_index(
        "snapshot_date",
        expireAfterSeconds=31*24*3600,
        background=True,
    )

asyncio.get_event_loop().create_task(_ensure_indexes())
