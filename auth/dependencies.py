# auth/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from typing import Optional
from bson import ObjectId
import os
from dotenv import load_dotenv
from database.mongo import users_collection

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY", "secret")
ALGORITHM = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication")

        user = await users_collection.find_one({ "_id": ObjectId(user_id) })
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return user["email"]  # ✅ return email
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
