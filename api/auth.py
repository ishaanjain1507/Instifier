from fastapi import APIRouter, HTTPException, Depends, status, Query
from pydantic import BaseModel, EmailStr
from database.mongo import users_collection
from auth.utils import hash_password, verify_password, create_access_token, decode_token
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId
from services.notifications import notification_service
from services.in_app_notifications import in_app_notifications
import httpx
import os
from typing import Optional
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

token_url = "auth/login"

class UserIn(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class GoogleAuthRequest(BaseModel):
    access_token: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=token_url)

@router.post("/auth/signup")
async def signup(user: UserIn):
    if users_collection is None:
        raise HTTPException(status_code=500, detail="Database connection failed")
    if await users_collection.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email already exists")
    hashed = hash_password(user.password)
    
    # Insert new user with default non-admin flag
    user_doc = {
        "email": user.email,
        "password": hashed,
        "name": user.name or user.email.split("@")[0],
        "auth_provider": "email",
        "profile_picture": None,
        "is_admin": False,
        "created_at": datetime.now(timezone.utc)
    }
    result = await users_collection.insert_one(user_doc)
    
    # Send welcome notification
    try:
        await in_app_notifications.notify_user_welcome(user.email)
        # Also notify admin
        admin_email = os.getenv("ADMIN_EMAIL")
        if admin_email:
            await in_app_notifications.notify_admin_new_user(admin_email, user.email)
    except Exception as e:
        logger.error(f"Failed to send welcome notification: {e}")
    
    # Send email notification to admin about new user registration
    try:
        await notification_service.notify_new_user_registration(user.email, user.name)
    except Exception as e:
        # Log the error but don't fail the registration
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to send new user notification: {e}")
    
    return {"msg": "User created successfully", "user_id": str(result.inserted_id)}

@router.post("/auth/google")
async def google_auth(auth_request: GoogleAuthRequest):
    """Authenticate user with Google OAuth"""
    try:
        # Verify the Google access token
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://www.googleapis.com/oauth2/v2/userinfo?access_token={auth_request.access_token}"
            )
            
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid Google access token")
        
        google_user = response.json()
        email = google_user.get("email")
        name = google_user.get("name", "")
        picture = google_user.get("picture", "")
        
        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Google")
        
        # Check if user exists
        existing_user = await users_collection.find_one({"email": email})
        
        if existing_user:
            # Update user info if from Google
            if existing_user.get("auth_provider") != "google":
                await users_collection.update_one(
                    {"email": email},
                    {
                        "$set": {
                            "auth_provider": "google",
                            "profile_picture": picture,
                            "name": name
                        }
                    }
                )
        else:
            # Create new user
            user_doc = {
                "email": email,
                "name": name,
                "auth_provider": "google",
                "profile_picture": picture,
                "password": None,  # No password for Google users
                "is_admin": False,
                "created_at": datetime.now(timezone.utc)
            }
            result = await users_collection.insert_one(user_doc)
            
            # Send welcome notification for new user
            try:
                await in_app_notifications.notify_user_welcome(email)
                # Also notify admin
                admin_email = os.getenv("ADMIN_EMAIL")
                if admin_email:
                    await in_app_notifications.notify_admin_new_user(admin_email, email)
                # Send email notification to admin
                await notification_service.notify_new_user_registration(email, name)
            except Exception as e:
                logger.error(f"Failed to send welcome notification: {e}")
        
        # Get updated user info
        user = await users_collection.find_one({"email": email})
        token = create_access_token({"sub": str(user["_id"])})
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "email": email,
                "name": name,
                "picture": picture,
                "is_admin": user.get("is_admin", False)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Google authentication failed: {str(e)}")

@router.post("/auth/login")
async def login(user: UserIn):
    if users_collection is None:
        raise HTTPException(status_code=500, detail="Database connection failed")
    db_user = await users_collection.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user.get("password")):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": str(db_user.get("_id"))})
    return {"access_token": token, "token_type": "bearer"}

@router.get("/auth/me")
async def get_me(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await users_collection.find_one({"_id": ObjectId(payload.get("sub"))})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return {"email": user.get("email"), "is_admin": user.get("is_admin", False)}

@router.post("/auth/promote")
async def promote_admin(email: str = Query(...)):
    result = await users_collection.update_one(
        {"email": email},
        {"$set": {"is_admin": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "promoted", "email": email}
