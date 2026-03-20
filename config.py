import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-123')

    # SQL Server with Windows Authentication - FIXED
    SQLALCHEMY_DATABASE_URI = f"mssql+pyodbc:///?odbc_connect={os.getenv('DB_CONNECTION_STRING')}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }

    MIN_PROPERTIES_THRESHOLD = 5
    REALTY_ASSISTANT_URL = "https://realtyassistant.in"