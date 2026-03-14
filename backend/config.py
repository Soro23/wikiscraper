import os
from dotenv import load_dotenv
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "wikiscraper")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
