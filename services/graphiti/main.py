#!/usr/bin/env python3
"""
Graphiti Knowledge Graph Service for Ilium/Helos.

Single entry point that:
1. Initializes the real Graphiti instance (with Kuzu/Neo4j backend)
3. Exposes FastAPI endpoints for search, remember, timeline
4. Runs as a background service on port 3100 (distinct from frontend 3000)
"""

import asyncio
import logging
import os
from typing import Optional
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("helos.graphiti")

# ── Graphiti Core (lazy-loaded) ──────────────────────────────────────────

_graphiti_instance = None

async def get_graphiti():
    """Lazy-initialize the Graphiti instance."""
    global _graphiti_instance
    if _graphiti_instance is not None:
        return _graphiti_instance

    try:
        from graphiti_core import Graphiti
    except ImportError:
        logger.warning("graphiti_core not installed — running in mock mode")
        _graphiti_instance = _MockGraphiti()
        return _graphiti_instance

    backend = os.getenv("GRAPHITI_BACKEND", "kuzu")  # kuzu | neo4j | falkordb

    if backend == "kuzu":
        from graphiti_core.driver.kuzu_driver import KuzuDriver
        db_path = os.getenv("KUZU_DB_PATH", str(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", ".graphiti", "kuzu.db")
        ))
        driver = KuzuDriver(db_path=db_path)
        _graphiti_instance = Graphiti(driver=driver)
    elif backend == "neo4j":
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        _graphiti_instance = Graphiti(uri, user, password)
    else:
        _graphiti_instance = _MockGraphiti()

    try:
        await _graphiti_instance.build_indices_and_constraints()
        logger.info(f"Graphiti initialized with {backend} backend")
    except Exception as e:
        logger.warning(f"Failed to build indices: {e} — continuing")

    return _graphiti_instance


class _MockGraphiti:
    """Fallback when graphiti_core is not installed."""

    async def search(self, query, entity_types=None, num_results=10):
        return []

    async def add_episode(self, name, episode_body, source, source_description,
                          episode_type=None, entity_types=None, reference_time=None):
        from types import SimpleNamespace
        return SimpleNamespace(uuid=f"mock-{datetime.now().timestamp()}")


# ── Pydantic Models ─────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    entity_types: list[str] = Field(default=[], description="Filter by entity types")
    num_results: int = Field(default=10, ge=1, le=50)

class SearchResponse(BaseModel):
    success: bool
    results: list[dict]
    count: int

class RememberRequest(BaseModel):
    content: str = Field(..., description="Episode content to store")
    source: str = Field("helos", description="Source identifier")
    source_description: str = Field("", description="Human-readable source description")
    episode_type: str = Field("text", description="Episode type")
    entity_types: list[str] = Field(default=[], description="Entity types to extract")
    reference_time: Optional[str] = Field(None, description="ISO timestamp for the episode")

class RememberResponse(BaseModel):
    success: bool
    episode_id: str
    message: str

class TimelineRequest(BaseModel):
    entity_ids: list[str] = Field(default=[], description="Filter by entity IDs")
    start_time: Optional[str] = Field(None, description="Start ISO timestamp")
    end_time: Optional[str] = Field(None, description="End ISO timestamp")
    num_results: int = Field(default=20, ge=1, le=100)

class TimelineResponse(BaseModel):
    success: bool
    timeline: list[dict]
    count: int

class StatusResponse(BaseModel):
    status: str
    service: str
    backend: str
    mock: bool
    timestamp: str


# ── FastAPI App ─────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Graphiti on startup."""
    logger.info("Starting Graphiti service...")
    await get_graphiti()
    yield
    logger.info("Shutting down Graphiti service")

app = FastAPI(title="Helos Graphiti Service", lifespan=lifespan)


@app.get("/health", response_model=StatusResponse)
async def health_check():
    gi = await get_graphiti()
    is_mock = isinstance(gi, _MockGraphiti)
    return StatusResponse(
        status="healthy" if not is_mock else "mock",
        service="graphiti",
        backend="mock" if is_mock else os.getenv("GRAPHITI_BACKEND", "kuzu"),
        mock=is_mock,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """Search the knowledge graph using semantic + BM25 + graph traversal."""
    gi = await get_graphiti()
    try:
        results = await gi.search(
            query=request.query,
            entity_types=request.entity_types if request.entity_types else None,
            num_results=request.num_results,
        )
        formatted = []
        for r in results:
            formatted.append({
                "uuid": getattr(r, "uuid", ""),
                "fact": getattr(r, "fact", ""),
                "valid_at": r.valid_at.isoformat() if getattr(r, "valid_at", None) else None,
                "invalid_at": r.invalid_at.isoformat() if getattr(r, "invalid_at", None) else None,
                "source": getattr(r, "source", ""),
                "source_description": getattr(r, "source_description", ""),
            })
        return SearchResponse(success=True, results=formatted, count=len(formatted))
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/remember", response_model=RememberResponse)
async def remember(request: RememberRequest):
    """Store a new episode and extracted entities in the knowledge graph."""
    gi = await get_graphiti()
    try:
        ref_time = None
        if request.reference_time:
            ref_time = datetime.fromisoformat(request.reference_time)

        episode = await gi.add_episode(
            name=f"Episode from {request.source}",
            episode_body=request.content,
            source=request.source,
            source_description=request.source_description,
            episode_type=request.episode_type,
            entity_types=request.entity_types if request.entity_types else None,
            reference_time=ref_time,
        )
        return RememberResponse(
            success=True,
            episode_id=getattr(episode, "uuid", "unknown"),
            message="Episode stored successfully",
        )
    except Exception as e:
        logger.error(f"Remember error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/timeline", response_model=TimelineResponse)
async def timeline(request: TimelineRequest):
    """Retrieve temporal sequences of facts and entity changes."""
    gi = await get_graphiti()
    try:
        # Use search with wildcard to get temporal facts
        results = await gi.search(
            query="*",
            num_results=request.num_results,
        )
        timeline_items = []
        for r in results:
            valid_at = getattr(r, "valid_at", None)
            if valid_at:
                # Time filtering
                if request.start_time:
                    start = datetime.fromisoformat(request.start_time)
                    if valid_at < start:
                        continue
                if request.end_time:
                    end = datetime.fromisoformat(request.end_time)
                    if valid_at > end:
                        continue
            timeline_items.append({
                "uuid": getattr(r, "uuid", ""),
                "fact": getattr(r, "fact", ""),
                "valid_at": valid_at.isoformat() if valid_at else None,
                "invalid_at": r.invalid_at.isoformat() if getattr(r, "invalid_at", None) else None,
            })
        return TimelineResponse(success=True, timeline=timeline_items, count=len(timeline_items))
    except Exception as e:
        logger.error(f"Timeline error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Entry Point ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("GRAPHITI_PORT", "3100"))
    uvicorn.run(app, host="0.0.0.0", port=port)
