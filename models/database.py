from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

def init_db():
    client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017/'))
    db = client['sentiment_analysis']
    return db

db = init_db()
users_collection = db['users']
analyses_collection = db['analyses']
