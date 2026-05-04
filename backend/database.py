from pymongo import MongoClient
from dotenv import load_dotenv
import os
import ssl
import certifi

load_dotenv()

# Fix Mac SSL issue
client = MongoClient(
    os.getenv("MONGODB_URL"),
    tlsCAFile=certifi.where()
)

db = client["helix"]
users_collection = db["users"]
diagnoses_collection = db["diagnoses"]

def test_connection():
    try:
        client.admin.command('ping')
        print("MongoDB connected successfully!")
        return True
    except Exception as e:
        print(f"MongoDB connection failed: {e}")
        return False