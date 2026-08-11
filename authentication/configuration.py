import os
from datetime import timedelta


class Configuration:
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    if "PRODUCTION" in os.environ:
        DATABASE_HOST = os.environ.get("DATABASE_HOST", "database")
        DATABASE_USERNAME = os.environ.get("DATABASE_USERNAME", "root")
        DATABASE_PASSWORD = os.environ.get("DATABASE_PASSWORD", "root")
        DATABASE_NAME = os.environ.get("DATABASE_NAME", "authentication")

        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{DATABASE_USERNAME}:{DATABASE_PASSWORD}"
            f"@{DATABASE_HOST}/{DATABASE_NAME}"
        )
    else:
        SQLALCHEMY_DATABASE_URI = "sqlite:///authentication.db"

    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY",
        "JWT_SECRET_KEY"
    )

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)