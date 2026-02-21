import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")
    SLACK_SIGNING_SECRET = os.environ.get("SLACK_SIGNING_SECRET", "")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///data/podcast.db")
