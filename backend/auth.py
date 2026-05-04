from pymongo import MongoClient
from dotenv import load_dotenv
import os
import bcrypt
import jwt
from datetime import datetime, timedelta
from database import users_collection

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")

def create_user(email, password, name):
    if users_collection.find_one({"email": email}):
        return None, "User already exists"

    hashed = bcrypt.hashpw(
        password.encode('utf-8'),
        bcrypt.gensalt()
    )

    user = {
        "email": email,
        "password": hashed,
        "name": name,
        "created_at": datetime.now(),
        "diagnoses": []
    }
    users_collection.insert_one(user)
    token = generate_token(email, name)
    return token, None

def login_user(email, password):
    user = users_collection.find_one({"email": email})
    if not user:
        return None, "User not found"

    if not bcrypt.checkpw(
        password.encode('utf-8'),
        user['password']
    ):
        return None, "Wrong password"

    token = generate_token(email, user['name'])
    return token, None

def generate_token(email, name):
    payload = {
        "email": email,
        "name": name,
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_token(token):
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"]
        )
        return payload
    except:
        return None