"""Shared DB access: the single Mongo client for the whole app.

Every module imports the client/handle from here — there is exactly one
`AsyncIOMotorClient` process-wide. Connection details come from `settings`.
"""
from motor.motor_asyncio import AsyncIOMotorClient

from core.settings import settings

# One client, created once, imported everywhere.
_client = AsyncIOMotorClient(settings.MONGO_URL)
db = _client[settings.DB_NAME]


def get_db():
    """Return the shared database handle."""
    return db


def get_client() -> AsyncIOMotorClient:
    """Return the shared Mongo client (e.g. to close it on shutdown)."""
    return _client
