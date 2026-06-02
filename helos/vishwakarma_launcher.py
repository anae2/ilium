#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vishwakarma Architect Launcher

Runs the Vishwakarma architecture analysis cycle directly.
"""

import argparse
import json
import os
import sys
import io
import subprocess
from pathlib import Path
from datetime import datetime, timezone

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def run_cmd(cmd, timeout=30):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                                timeout=timeout, encoding="utf-8", errors="replace",
                                cwd="C:/Ilium/helos")
        return result.stdout.strip()
    except Exception as e:
        return f"[ERROR]: {e}"


def survey():
    return run_cmd("python -m helos architect survey")


def review():
    return run_cmd("python -m helos architect review")


def coherence():
    return run_cmd("python -m helos architect coherence")


def reliability():
    return run_cmd("python -m helos architect reliability")


def responsiveness():
    return run_cmd("python -m helos architect responsiveness")


def full_cycle():
    """Run a complete architecture analysis cycle."""
    print("=" * 60)
    print(f"  VISHWAKARMA ARCHITECT CYCLE — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)
    print()

    print("--- System Survey ---")
    s = survey()
    print(s[:500] if s else "No output")
    print()

    print("--- Architecture Review ---")
    r = review()
    # Try to extract key scores
    try:
        data = json.loads(r)
        print(f"  Health: {data.get('overall_health', '?')}")
        print(f"  Coherence: {data.get('coherence_score', '?')}")
        print(f"  Reliability: {data.get('reliability_score', '?')}")
        print(f"  Responsiveness: {data.get('responsiveness_score', '?')}")
        print(f"  Components: {data.get('components_total', '?')}")
        print(f"  Violations: {len(data.get('design_violations', []))}")
    except Exception:
        print(r[:500] if r else "No output")
    print()

    print("--- Coherence Check ---")
    c = coherence()
    print(c[:300] if c else "No output")
    print()

    print("--- Reliability Report ---")
    rel = reliability()
    print(rel[:300] if rel else "No output")
    print()

    print("--- Responsiveness Profile ---")
    resp = responsiveness()
    print(resp[:300] if resp else "No output")
    print()

    # Save report
    report_dir = Path("C:/Ilium/helos/vault/Systems/Architecture")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"Vishwakarma-Report-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
    report_path.write_text(
        f"# Vishwakarma Architecture Report — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n\n"
        f"## Survey\n```\n{s}\n```\n\n"
        f"## Review\n```\n{r}\n```\n\n"
        f"## Coherence\n```\n{c}\n```\n\n"
        f"## Reliability\n```\n{rel}\n```\n\n"
        f"## Responsiveness\n```\n{resp}\n```\n",
        encoding="utf-8"
    )
    print(f"Report saved to: {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        prog="vishwakarma",
        description="Vishwakarma Architect — System architecture analysis",
    )
    parser.add_argument("action", choices=["survey", "review", "coherence", "reliability",
                                             "responsiveness", "cycle"],
                        help="Analysis action")

    args = parser.parse_args()

    actions = {
        "survey": survey,
        "review": review,
        "coherence": coherence,
        "reliability": reliability,
        "responsiveness": responsiveness,
        "cycle": full_cycle,
    }

    result = actions[args.action]()
    if result and args.action != "cycle":
        print(result)
