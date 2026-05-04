import os
import bcrypt
import jwt
from datetime import datetime, timedelta
from database import get_connection
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "helix-secret-key")

def create_user(email, password, name):
    conn = get_connection()
    cursor = conn.cursor()
    existing = cursor.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        return None, "User already exists"
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    cursor.execute(
        "INSERT INTO users (email, password, name, created_at) VALUES (?, ?, ?, ?)",
        (email, hashed, name, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return generate_token(email, name), None

def login_user(email, password):
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    if not user:
        return None, "User not found"
    if not bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
        return None, "Wrong password"
    return generate_token(email, user['name']), None

def generate_token(email, name):
    payload = {
        "email": email,
        "name": name,
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except:
        return None
