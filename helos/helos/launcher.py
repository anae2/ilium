"""Standardized Hermes interface launcher.

Opens Hermes in one of several modes.  Callable from:
  - Hermes itself (via helos plugin tool / slash command)
  - OpenCode / OpenChamber (via helos bridge + custom tool)
  - CLI (python -m helos.launcher <mode> [args])
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.launcher")

_HERMES_CMD = "hermes"


@dataclass
class LaunchRequest:
    mode: str = "chat"
    prompt: str = ""
    session: str = ""
    worktree: bool = False
    model: str = ""
    provider: str = ""
    headless: bool = False
    extra_args: list[str] = field(default_factory=list)


@dataclass
class LaunchResult:
    success: bool
    mode: str
    pid: int | None = None
    output: str = ""
    error: str = ""
    session_id: str = ""


# ---------------------------------------------------------------------------
# Hermes binary resolution
# ---------------------------------------------------------------------------


def _resolve_hermes() -> str:
    """Find the hermess command, checking PATH and common install locations."""
    import shutil

    found = shutil.which(_HERMES_CMD)
    if found:
        return found
    if os.name == "nt":
        candidates = [
            os.path.expanduser("~\\AppData\\Roaming\\npm\\hermes.cmd"),
            os.path.expanduser("~\\AppData\\Roaming\\npm\\hermes.ps1"),
            os.path.expanduser("~\\miniconda3\\Scripts\\hermes.exe"),
        ]
        for c in candidates:
            if os.path.isfile(c):
                return c
    return _HERMES_CMD


# ---------------------------------------------------------------------------
# Launchers
# ---------------------------------------------------------------------------


def _launch_chat(req: LaunchRequest) -> LaunchResult:
    """Open a new interactive Hermes session in a new terminal window."""
    hermes = _resolve_hermes()
    cmd = [hermes]
    if req.session:
        cmd.extend(["--continue", req.session])
    if req.model:
        cmd.extend(["-m", req.model])
    if req.provider:
        cmd.extend(["--provider", req.provider])
    if req.worktree:
        cmd.append("--worktree")
    cmd.extend(req.extra_args)

    if os.name == "nt":
        launch_cmd = [
            "powershell",
            "-Command",
            f"Start-Process powershell -ArgumentList '-NoExit -Command \"{ ' '.join(cmd) }\"'",
        ]
    elif sys.platform == "darwin":
        script = "tell application \"Terminal\" to do script \"" + " ".join(cmd) + "\""
        launch_cmd = ["osascript", "-e", script]
    else:
        launch_cmd = ["x-terminal-emulator", "-e"] + cmd

    try:
        proc = subprocess.Popen(
            launch_cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return LaunchResult(success=True, mode="chat", pid=proc.pid)
    except Exception as e:
        return LaunchResult(success=False, mode="chat", error=str(e))


def _launch_oneshot(req: LaunchRequest) -> LaunchResult:
    """Run a Hermes one-shot prompt and return the response."""
    hermes = _resolve_hermes()
    cmd = [hermes, "-z", req.prompt]
    if req.model:
        cmd.extend(["-m", req.model])
    if req.provider:
        cmd.extend(["--provider", req.provider])
    cmd.extend(req.extra_args)

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        out = result.stdout.strip() or result.stderr.strip()
        return LaunchResult(
            success=result.returncode == 0,
            mode="oneshot",
            output=out,
            error=result.stderr.strip() if result.returncode != 0 else "",
        )
    except subprocess.TimeoutExpired:
        return LaunchResult(success=False, mode="oneshot", error="Timed out after 300s")
    except Exception as e:
        return LaunchResult(success=False, mode="oneshot", error=str(e))


def _launch_dashboard(req: LaunchRequest) -> LaunchResult:
    """Start the Hermes web dashboard (headless by default)."""
    hermes = _resolve_hermes()
    cmd = [hermes, "dashboard"]
    if req.headless:
        cmd.append("--detach")
    cmd.extend(req.extra_args)

    try:
        if req.headless:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return LaunchResult(success=True, mode="dashboard", pid=proc.pid)
        else:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            out = result.stdout.strip() or result.stderr.strip()
            return LaunchResult(
                success=result.returncode == 0,
                mode="dashboard",
                output=out,
            )
    except Exception as e:
        return LaunchResult(success=False, mode="dashboard", error=str(e))


def _launch_session(req: LaunchRequest) -> LaunchResult:
    """Resume or create a named session."""
    hermes = _resolve_hermes()
    cmd = [hermes, "--continue"]
    if req.session:
        cmd.append(req.session)
    if req.model:
        cmd.extend(["-m", req.model])
    cmd.extend(req.extra_args)

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return LaunchResult(
            success=True,
            mode="session",
            pid=proc.pid,
            session_id=req.session,
        )
    except Exception as e:
        return LaunchResult(success=False, mode="session", error=str(e))


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------

_LAUNCHERS = {
    "chat": _launch_chat,
    "oneshot": _launch_oneshot,
    "dashboard": _launch_dashboard,
    "session": _launch_session,
}


def launch(req: LaunchRequest | dict | str) -> LaunchResult:
    if isinstance(req, str):
        req = LaunchRequest(mode=req)
    elif isinstance(req, dict):
        req = LaunchRequest(**req)

    launcher = _LAUNCHERS.get(req.mode)
    if not launcher:
        return LaunchResult(
            success=False,
            mode=req.mode,
            error=f"Unknown mode: {req.mode}. Choose from: {list(_LAUNCHERS.keys())}",
        )

    logger.info("Launching Hermes: mode=%s prompt=%s", req.mode, req.prompt[:60] if req.prompt else "")
    return launcher(req)


# ---------------------------------------------------------------------------
# CLI entry point (python -m helos.launcher)
# ---------------------------------------------------------------------------


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(prog="helos.launcher", description="Launch a Hermes interface")
    parser.add_argument("mode", choices=list(_LAUNCHERS.keys()), help="Launch mode")
    parser.add_argument("--prompt", "-p", help="Prompt for oneshot mode")
    parser.add_argument("--session", "-s", help="Session name for chat/session mode")
    parser.add_argument("--model", "-m", help="Model override")
    parser.add_argument("--provider", help="Provider override")
    parser.add_argument("--worktree", "-w", action="store_true", help="Isolated git worktree")
    parser.add_argument("--headless", action="store_true", help="Run dashboard detached")

    args = parser.parse_args()
    req = LaunchRequest(
        mode=args.mode,
        prompt=args.prompt or "",
        session=args.session or "",
        model=args.model or "",
        provider=args.provider or "",
        worktree=args.worktree,
        headless=args.headless,
    )
    result = launch(req)
    print(json.dumps({
        "success": result.success,
        "mode": result.mode,
        "pid": result.pid,
        "output": result.output if len(result.output) < 500 else result.output[:500] + "...",
        "error": result.error,
        "session_id": result.session_id,
    }, indent=2))
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
