from fastapi import APIRouter, HTTPException, Depends, status, Query
from pydantic import BaseModel
from database.mongo import users_collection
from auth.utils import hash_password, verify_password, create_access_token, decode_token
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId

router = APIRouter()

token_url = "auth/login"

class UserIn(BaseModel):
    email: str
    password: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=token_url)

@router.post("/auth/signup")
async def signup(user: UserIn):
    if users_collection is None:
        raise HTTPException(status_code=500, detail="Database connection failed")
    if await users_collection.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email already exists")
    hashed = hash_password(user.password)
    # Insert new user with default non-admin flag
    await users_collection.insert_one({
        "email": user.email,
        "password": hashed,
        "is_admin": False
    })
    return {"msg": "User created"}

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
