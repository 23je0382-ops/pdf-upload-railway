from pymongo import MongoClient
import gridfs
from datetime import datetime
import os

# Get MongoDB connection string from Railway environment variables
MONGO_URL = os.getenv("MONGO_URL")

if not MONGO_URL:
    raise ValueError("MONGO_URL environment variable not set")

# Connect to MongoDB
client = MongoClient(MONGO_URL)
db = client["pdf_database"]
fs = gridfs.GridFS(db)  # GridFS for storing PDF files

# Collection for PDF metadata
pdf_collection = db["pdf_metadata"]

# Create index on filename for faster queries
pdf_collection.create_index("filename")
