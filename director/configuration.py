import os


class Configuration:
    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY",
        "JWT_SECRET_KEY"
    )

    MONGO_HOST = os.environ.get(
        "MONGO_HOST",
        "localhost"
    )

    MONGO_PORT = int(os.environ.get(
        "MONGO_PORT",
        "27017"
    ))

    MONGO_USERNAME = os.environ.get(
        "MONGO_USERNAME",
        "root"
    )

    MONGO_PASSWORD = os.environ.get(
        "MONGO_PASSWORD",
        "example"
    )

    MONGO_AUTH_SOURCE = os.environ.get(
        "MONGO_AUTH_SOURCE",
        "admin"
    )

    MONGO_DATABASE = os.environ.get(
        "MONGO_DATABASE",
        "investment_fund"
    )

    REDIS_HOST = os.environ.get(
        "REDIS_HOST",
        "localhost"
    )

    REDIS_PORT = int(os.environ.get(
        "REDIS_PORT",
        "6379"
    ))

    REDIS_ORDERS_PREFIX = os.environ.get(
        "REDIS_ORDERS_PREFIX",
        "orders"
    )

    BLOCKCHAIN_ENABLED = os.environ.get(
        "BLOCKCHAIN_ENABLED",
        "false"
    ).lower() == "true"

    PROVIDER_URL = os.environ.get(
        "PROVIDER_URL",
        "http://127.0.0.1:8545"
    )