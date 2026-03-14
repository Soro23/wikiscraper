from pymongo import MongoClient
from config import MONGO_URI, MONGO_DB
from datetime import datetime

client = None
db = None

def get_database():
    global client, db
    if client is None:
        client = MongoClient(MONGO_URI)
        db = client[MONGO_DB]
    return db

def init_collections():
    database = get_database()
    database.pages.create_index("url", unique=True)
    database.categories.create_index("name", unique=True)
    database.progress.create_index("session_id", unique=True)
    return database

def insert_page(page_data):
    database = get_database()
    page_data["created_at"] = datetime.utcnow()
    result = database.pages.update_one(
        {"url": page_data["url"]},
        {"$set": page_data},
        upsert=True
    )
    return result

def insert_category(category_data):
    database = get_database()
    result = database.categories.update_one(
        {"name": category_data["name"]},
        {"$set": category_data},
        upsert=True
    )
    return result

def get_all_pages():
    database = get_database()
    return list(database.pages.find({}, {"_id": 0}))

def get_page_by_url(url):
    database = get_database()
    return database.pages.find_one({"url": url}, {"_id": 0})

def update_progress(session_id, data):
    database = get_database()
    data["updated_at"] = datetime.utcnow()
    database.progress.update_one(
        {"session_id": session_id},
        {"$set": data},
        upsert=True
    )

def get_progress(session_id):
    database = get_database()
    return database.progress.find_one({"session_id": session_id}, {"_id": 0})
