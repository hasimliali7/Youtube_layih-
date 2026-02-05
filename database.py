from pymongo import MongoClient

def get_db():
    try:
        client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        return client["youtube_yeni_baza"]
    except:
        return None