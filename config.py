import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'hms-super-secret-key-2024')
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
    MONGO_DBNAME = os.environ.get('MONGO_DBNAME', 'hms_db')
    WTF_CSRF_ENABLED = True
