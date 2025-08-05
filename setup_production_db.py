"""
Production database setup and initialization
Run this after deploying to setup database indexes and admin user
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def setup_production_database():
    """Initialize production database with proper indexes and admin user"""
    
    # Connect to MongoDB
    mongo_url = os.getenv("MONGODB_URL")
    if not mongo_url:
        print("❌ MONGODB_URL environment variable not set!")
        return
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.getenv("DATABASE_NAME", "instifier")]
    
    print("🔄 Setting up production database...")
    
    # Create essential indexes for performance (500 users scale)
    indexes = [
        # Users collection - Critical for authentication
        ("users", [("email", 1)], {"unique": True}),
        ("users", [("is_admin", 1)]),
        ("users", [("created_at", -1)]),
        
        # Creators collection - Critical for search performance
        ("creators", [("username", 1)], {"unique": True}),
        ("creators", [("followers_count", -1)]),
        ("creators", [("engagement_rate", -1)]),
        ("creators", [("category", 1)]),
        
        # Orders collection - Critical for business operations
        ("orders", [("user_email", 1)]),
        ("orders", [("status", 1)]),
        ("orders", [("created_at", -1)]),
        ("orders", [("total_amount", -1)]),
        
        # Carts collection - Performance optimization
        ("carts", [("user_id", 1)], {"unique": True}),
        
        # Notifications collection
        ("notifications", [("recipients", 1)]),
        ("notifications", [("created_at", -1)]),
        ("notifications", [("status", 1)]),
    ]
    
    # Create indexes
    for collection_name, index_fields, options in indexes:
        collection = db[collection_name]
        try:
            if len(index_fields) == 2:  # Has options
                await collection.create_index(index_fields, **options)
            else:
                await collection.create_index(index_fields)
            print(f"✅ Created index on {collection_name}: {index_fields}")
        except Exception as e:
            print(f"⚠️  Index exists or error on {collection_name}: {str(e)[:100]}")
    
    # Create default admin user
    admin_email = "admin@instifier.com"
    admin_exists = await db.users.find_one({"email": admin_email})
    
    if not admin_exists:
        admin_data = {
            "email": admin_email,
            "password": pwd_context.hash("TempAdmin123!"),  # User must change this
            "is_admin": True,
            "created_at": datetime.utcnow(),
            "full_name": "System Administrator",
            "verified": True,
            "is_active": True
        }
        
        await db.users.insert_one(admin_data)
        print(f"✅ Created admin user: {admin_email}")
        print("🔐 Default password: TempAdmin123! (CHANGE IMMEDIATELY!)")
    else:
        print(f"ℹ️  Admin user already exists: {admin_email}")
    
    # Create sample data for testing (optional)
    creator_count = await db.creators.count_documents({})
    if creator_count == 0:
        sample_creators = [
            {
                "username": "sample_creator_1",
                "full_name": "Sample Creator 1",
                "followers_count": "50K",
                "category": ["Fashion", "Lifestyle"],
                "engagement_rate": 4.5,
                "bio": "Sample creator for testing",
                "is_verified": True,
                "created_at": datetime.utcnow()
            },
            {
                "username": "sample_creator_2",
                "full_name": "Sample Creator 2",
                "followers_count": "100K",
                "category": ["Tech", "Business"],
                "engagement_rate": 6.2,
                "bio": "Another sample creator",
                "is_verified": False,
                "created_at": datetime.utcnow()
            }
        ]
        
        await db.creators.insert_many(sample_creators)
        print("✅ Added sample creators for testing")
    
    print("🎉 Production database setup complete!")
    print("\n📋 Next steps:")
    print("1. Login to admin panel with admin@instifier.com")
    print("2. Change the default admin password immediately")
    print("3. Add your first real creators")
    print("4. Test all functionality")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(setup_production_database())
