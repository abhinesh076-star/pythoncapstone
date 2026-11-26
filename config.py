"""Configuration for the local SpendWise Flask application."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv


PROJECT_FOLDER = Path(__file__).resolve().parent
load_dotenv(PROJECT_FOLDER / ".env")

database_url = os.environ.get("DATABASE_URL")
if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url and database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)


class Config:
    # Set SECRET_KEY in the environment for a stable secret between restarts.
    configured_secret = os.environ.get("SECRET_KEY")
    if configured_secret == "replace-this-with-a-random-secret":
        configured_secret = None
    SECRET_KEY = configured_secret or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = database_url or f"sqlite:///{PROJECT_FOLDER / 'instance' / 'spendwise.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("APP_ENV") == "production"
    WTF_CSRF_TIME_LIMIT = 3600
