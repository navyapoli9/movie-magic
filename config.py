import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "movie-magic-dev-secret-key-change-in-prod")
    PORT = int(os.environ.get("PORT", 5000))
    HOST = os.environ.get("HOST", "0.0.0.0")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    # Storage mode: 'aws' uses Amazon DynamoDB & SNS via Boto3; 'local' uses local JSON store for offline testing
    STORAGE_MODE = os.environ.get("STORAGE_MODE", "aws").lower()

    # AWS Configuration
    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    DYNAMODB_USERS_TABLE = os.environ.get("DYNAMODB_USERS_TABLE", "MovieMagic_Users")
    DYNAMODB_MOVIES_TABLE = os.environ.get("DYNAMODB_MOVIES_TABLE", "MovieMagic_Movies")
    DYNAMODB_BOOKINGS_TABLE = os.environ.get("DYNAMODB_BOOKINGS_TABLE", "MovieMagic_Bookings")
    SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

    # Optional endpoint override (e.g., DynamoDB Local)
    DYNAMODB_ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT_URL", None) or None

    # Local fallback data path (only used when STORAGE_MODE=local)
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    LOCAL_DB_PATH = os.path.join(BASE_DIR, "data", "local_db.json")

    CONVENIENCE_FEE_PER_TICKET = 1.50
    VIP_SURCHARGE = 4.00
