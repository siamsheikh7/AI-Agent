
import logging
import os

from dotenv import load_dotenv
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

load_dotenv()

logger = logging.getLogger(__name__)

mongodb_client: AsyncMongoClient | None = None
mongodb_database: AsyncDatabase | None = None


async def connect_to_mongodb() -> None:
    """Connect to MongoDB and verify the connection."""
    global mongodb_client, mongodb_database

    mongodb_url = os.getenv("MONGODB_URL")
    database_name = os.getenv("MONGODB_DATABASE", "ckd_ai_agent")

    if not mongodb_url:
        raise RuntimeError(
            "MONGODB_URL is missing. Please configure it in backend/.env"
        )

    try:
        mongodb_client = AsyncMongoClient(
            mongodb_url,
            serverSelectionTimeoutMS=10000,
        )

        # Verify that MongoDB is reachable.
        await mongodb_client.admin.command("ping")

        mongodb_database = mongodb_client[database_name]

        logger.info(
            "MongoDB connected successfully. Database: %s",
            database_name,
        )

    except Exception:
        logger.exception("MongoDB connection failed.")

        if mongodb_client is not None:
            await mongodb_client.close()

        mongodb_client = None
        mongodb_database = None
        raise


async def close_mongodb_connection() -> None:
    """Close the MongoDB connection."""
    global mongodb_client, mongodb_database

    if mongodb_client is not None:
        await mongodb_client.close()
        logger.info("MongoDB connection closed.")

    mongodb_client = None
    mongodb_database = None


def get_database() -> AsyncDatabase:
    """Return the connected MongoDB database."""
    if mongodb_database is None:
        raise RuntimeError("MongoDB database is not connected.")

    return mongodb_database
