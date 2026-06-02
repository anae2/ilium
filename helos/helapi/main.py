"""
helapi — Helos API Server

REST API wrapping the Helos kernel for the container environment.
Provides endpoints for system health, agent management, research, and vault operations.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

# Add helos to path
sys.path.insert(0, "/helos")
os.chdir("/helos")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("helapi")

app = FastAPI(
    title="Helos API",
    description="Hermes-Linked Esoteric Operating System — API Server",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request/Response Models ───

class ResearchRequest(BaseModel):
    topic: str
    depth: str = "deep"
    max_sources: int = 10

class OpencodeRequest(BaseModel):
    task: str
    mode: str = "oneshot"  # oneshot or session
    session: str = ""
    model: str = ""
    worktree: bool = False

class SystemCommand(BaseModel):
    command: str
    workdir: str = "/helos"


# ─── Health & Status ───

@app.get("/health")
async def health():
    """System health check."""
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "helapi",
        "version": "0.1.0",
    }


@app.get("/system/survey")
async def system_survey():
    """Full system health survey (Vishwakarma)."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "helos", "architect", "survey"],
            capture_output=True, text=True, timeout=30,
            cwd="/helos", encoding="utf-8", errors="replace"
        )
        return JSONResponse(content=json.loads(result.stdout) if result.stdout.strip() else {"raw": result.stdout})
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/system/review")
async def system_review():
    """Full architecture review (Vishwakarma)."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "helos", "architect", "review"],
            capture_output=True, text=True, timeout=30,
            cwd="/helos", encoding="utf-8", errors="replace"
        )
        return JSONResponse(content=json.loads(result.stdout) if result.stdout.strip() else {"raw": result.stdout})
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/system/status")
async def system_status():
    """Combined system status (Thoth + Vishwakarma)."""
    status = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "helos_home": "/helos",
        "components": {},
    }

    # Obsidian vault
    vault_path = Path("/vault")
    if vault_path.exists():
        research_notes = list((vault_path / "Research").rglob("*.md")) if (vault_path / "Research").exists() else []
        status["components"]["obsidian_vault"] = {
            "path": str(vault_path),
            "exists": True,
            "research_notes": len(research_notes),
        }
    else:
        status["components"]["obsidian_vault"] = {"exists": False}

    # Helos context
    ctx_path = Path("/helos/helos_context.json")
    if ctx_path.exists():
        try:
            ctx = json.loads(ctx_path.read_text())
            status["components"]["context"] = {
                "version": ctx.get("format_version", "?"),
                "generated_at": ctx.get("generated_at", "?"),
                "agents": len(ctx.get("agents", [])),
                "kg_nodes": len(ctx.get("knowledge_graph", {}).get("nodes", [])),
            }
        except Exception:
            status["components"]["context"] = {"exists": True, "corrupt": True}

    return status


# ─── Research (Thoth) ───

@app.get("/research/queue")
async def research_queue():
    """Get Thoth's research queue."""
    try:
        result = subprocess.run(
            [sys.executable, "-c",
             "import json,sys; sys.path.insert(0,'/helos'); from helos.thoth.brain import brain; "
             "print(json.dumps(brain.status(), indent=2, default=str))"],
            capture_output=True, text=True, timeout=30,
            cwd="/helos", encoding="utf-8", errors="replace"
        )
        return JSONResponse(content=json.loads(result.stdout) if result.stdout.strip() else {"raw": result.stdout})
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/research")
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    """Start a Thoth research task."""
    try:
        from helos.thoth.brain import brain
        from helos.thoth import ResearchPriority

        # Add to queue
        existing = None
        for t in brain.queue.list_topics():
            if t.topic.lower() == request.topic.lower():
                existing = t
                break

        if existing:
            topic_id = existing.id
        else:
            t = brain.queue.add_topic(
                request.topic,
                priority=ResearchPriority.HIGH,
                tags=["api-research"],
            )
            topic_id = t.id

        # Run research in background
        def do_research():
            brain.research_topic(topic_id, depth=request.depth)

        background_tasks.add_task(do_research)

        return {
            "status": "started",
            "topic_id": topic_id,
            "topic": request.topic,
            "depth": request.depth,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/research/cycle")
async def autonomous_cycle(max_topics: int = 3):
    """Run a full autonomous Thoth research cycle."""
    try:
        result = subprocess.run(
            [sys.executable, "-c",
             f"import json,sys; sys.path.insert(0,'/helos'); from helos.thoth.brain import brain; "
             f"result = brain.autonomous_cycle(max_topics={max_topics}); "
             "print(json.dumps(result, indent=2, default=str))"],
            capture_output=True, text=True, timeout=300,
            cwd="/helos", encoding="utf-8", errors="replace"
        )
        return JSONResponse(content=json.loads(result.stdout) if result.stdout.strip() else {"raw": result.stdout})
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ─── Opencode ───

@app.post("/opencode")
async def run_opencode(request: OpencodeRequest):
    """Launch an opencode agent."""
    return {
        "status": "not_implemented",
        "message": "Opencode integration requires Hermes agent context. Use 'helos_opencode_run' tool from Hermes.",
        "task": request.task,
        "mode": request.mode,
    }


# ─── Vault ───

@app.get("/vault/notes")
async def list_vault_notes(limit: int = 50, tag: Optional[str] = None):
    """List research notes in the Obsidian vault."""
    vault_path = Path("/vault/Research")
    if not vault_path.exists():
        return {"notes": [], "total": 0}

    notes = []
    for f in vault_path.rglob("*.md"):
        stat = f.stat()
        rel_path = str(f.relative_to("/vault"))
        note = {
            "path": rel_path,
            "name": f.stem,
            "size": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }

        # Parse frontmatter for tags
        try:
            content = f.read_text(encoding="utf-8", errors="replace")
            if content.startswith("---"):
                fm_end = content.find("---", 3)
                if fm_end > 0:
                    fm_text = content[3:fm_end]
                    for line in fm_text.splitlines():
                        if line.startswith("tags:"):
                            tags_str = line.split(":", 1)[1].strip()
                            note["tags"] = [t.strip().strip("[]") for t in tags_str.split(",")]
        except Exception:
            pass

        if tag and tag not in note.get("tags", []):
            continue

        notes.append(note)

    notes.sort(key=lambda n: n["modified"], reverse=True)
    return {"notes": notes[:limit], "total": len(notes)}


@app.get("/vault/note/{note_path:path}")
async def get_vault_note(note_path: str):
    """Get a specific vault note."""
    full_path = Path("/vault") / note_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Note not found")

    if not full_path.is_file() or full_path.suffix != ".md":
        raise HTTPException(status_code=400, detail="Not a markdown file")

    content = full_path.read_text(encoding="utf-8", errors="replace")
    return {
        "path": note_path,
        "content": content,
        "size": len(content),
    }


# ─── Architecture ───

@app.get("/architecture/components")
async def list_components():
    """List all registered system components."""
    try:
        from helos.meta.architect import architect
        survey = architect.survey_system()
        review = architect.review_architecture()

        return {
            "survey": survey,
            "review": {
                "overall_health": review.overall_health.value,
                "coherence_score": review.coherence_score,
                "reliability_score": review.reliability_score,
                "responsiveness_score": review.responsiveness_score,
                "components_total": len(review.components),
                "violations": review.design_violations,
                "opportunities": review.opportunities[:10],
                "action_items": review.action_items[:10],
            },
            "components": [
                {
                    "name": c.name,
                    "module": c.module_path,
                    "description": c.description,
                    "health": c.health.value,
                    "dependencies": c.dependencies,
                    "dependents": c.dependents,
                }
                for c in review.components
            ],
        }
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ─── Projects ─────────────────────────────────────────────────────────

@app.get("/projects")
async def list_projects(
    phase: str | None = None,
    priority: str | None = None,
    agent: str | None = None,
    component: str | None = None,
    active: bool = False,
):
    """List projects with optional filters."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.list_projects(phase=phase, priority=priority, agent=agent, component=component, active_only=active)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/projects/{project_id}")
async def get_project(project_id: str):
    """Get project details."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.get_project(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/projects")
async def create_project(request: dict):
    """Create a new project."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.create_project(
            title=request.get("title", ""),
            description=request.get("description", ""),
            priority=request.get("priority", "normal"),
            component=request.get("component", ""),
            agent=request.get("agent", "helos"),
            tags=request.get("tags"),
            idea_id=request.get("idea_id", ""),
        )
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/projects/{project_id}/start")
async def start_project(project_id: str):
    """Start a project."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.start_project(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/projects/{project_id}/tasks")
async def add_task(project_id: str, request: dict):
    """Add a task to a project."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.add_task(
            project_id,
            title=request.get("title", ""),
            description=request.get("description", ""),
            agent=request.get("agent", ""),
        )
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.put("/projects/{project_id}/tasks/{task_id}")
async def complete_task(project_id: str, task_id: str):
    """Complete a task."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.complete_task(project_id, task_id)
        if not result:
            raise HTTPException(status_code=404, detail="Task not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/projects/{project_id}/progress")
async def get_progress(project_id: str):
    """Get project progress."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.get_progress(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ─── Ideas ─────────────────────────────────────────────────────────────

@app.get("/ideas")
async def list_ideas(status: str | None = None):
    """List project ideas."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.list_ideas(status_filter=status)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/ideas/generate")
async def generate_ideas(max_ideas: int = 10, save: bool = True):
    """Generate new project ideas."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.generate_ideas(max_ideas=max_ideas, save=save)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/ideas/{idea_id}/accept")
async def accept_idea(idea_id: str):
    """Accept an idea and create a project."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        result = hub.accept_idea(idea_id)
        if not result:
            raise HTTPException(status_code=404, detail="Idea not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ─── Co-planning ───────────────────────────────────────────────────────

@app.post("/co-planning/sync")
async def sync_co_planning():
    """
    Sync co-planning notes between Obsidian and Helos.
    - Scans Planning/ in Obsidian for #co-planning notes
    - Creates projects from approved plans
    - Writes progress back to Projects/ in Obsidian
    """
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.sync_planning()
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/co-planning/dashboard")
async def co_planning_dashboard():
    """Full project management dashboard."""
    try:
        from helos.api.projects import ProjectHub
        hub = ProjectHub()
        return hub.dashboard()
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ─── Obsidian Local REST API Proxy ─────────────────────────────────────

@app.get("/obsidian/status")
async def obsidian_status():
    """Check if Obsidian Local REST API is available."""
    try:
        from helos.api import ObsidianAPI
        api = ObsidianAPI()
        return {"available": api.is_available, "base_url": api.base_url}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/obsidian/notes")
async def obsidian_list_notes(path: str = "", limit: int = 50):
    """List notes in the Obsidian vault."""
    try:
        from helos.api import ObsidianAPI
        api = ObsidianAPI()
        files = api.list_files(path)
        return {"files": files[:limit], "total": len(files)}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/obsidian/note/{note_path:path}")
async def obsidian_get_note(note_path: str):
    """Read a note from Obsidian."""
    try:
        from helos.api import ObsidianAPI
        api = ObsidianAPI()
        note = api.get_note(note_path)
        if not note:
            raise HTTPException(status_code=404, detail="Note not found")
        return {
            "path": note.path,
            "frontmatter": note.frontmatter,
            "tags": note.tags,
            "content": note.content[:10000],  # Limit response size
            "size": len(note.content),
        }
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/obsidian/note/{note_path:path}")
async def obsidian_write_note(note_path: str, request: dict):
    """Write a note to Obsidian."""
    try:
        from helos.api import ObsidianAPI
        api = ObsidianAPI()
        content = request.get("content", "")
        success = api.write_note(note_path, content)
        return {"success": success, "path": note_path, "size": len(content)}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
