"""FastAPI server for Visual Agentic AI Workflow Platform."""
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from datetime import datetime, timezone

from routers import workflows, executions, agents, shared, definitions

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="Agentic Workflow Platform")
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "Agentic Workflow API", "version": "0.1.0"}


@api_router.get("/health")
async def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


# Attach DB to app state and include sub-routers
app.state.db = db
api_router.include_router(workflows.router)
api_router.include_router(executions.router)
api_router.include_router(agents.router)
api_router.include_router(shared.router)
api_router.include_router(definitions.router)
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


@app.on_event("startup")
async def startup():
    # Seed Universal Definition System (built-in agents migrated from hardcoded catalog)
    from services.definitions_seed import seed_definitions
    await seed_definitions(db)
    # Backfill Platform Object sections (metadata/ownership/permissions/PO marker)
    # onto any pre-existing definitions. Idempotent.
    from services.platform_object import backfill_platform_object_fields
    summary = await backfill_platform_object_fields(db)
    logger.info(f"PlatformObject backfill: {summary}")
    # Seed example workflows on first start
    from services.seed import seed_examples
    await seed_examples(db)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
