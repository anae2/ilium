#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thoth Direct Research Runner

Runs Thoth's research pipeline directly without needing the full Hermes agent.
This is faster and more reliable for automated research cycles.

Usage:
    thoth_direct --topic "AI agent memory" --depth deep
    thoth_direct --cycle --max-topics 3
    thoth_direct --gaps
    thoth_direct --status
    thoth_direct --init
    thoth_direct --queue
"""

from __future__ import annotations

import argparse
import json
import sys
import os
import io
import time
from pathlib import Path
from datetime import datetime, timezone

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(
        prog="thoth_direct",
        description="Thoth Direct Research Runner — Run research without Hermes agent",
    )
    parser.add_argument("--topic", "-t", help="Research topic")
    parser.add_argument("--depth", "-d", default="deep",
                        choices=["quick", "deep", "comprehensive", "minimal", "focused"])
    parser.add_argument("--cycle", "-c", action="store_true", help="Run autonomous research cycle")
    parser.add_argument("--max-topics", type=int, default=3, help="Max topics per cycle")
    parser.add_argument("--gaps", "-g", action="store_true", help="Analyze knowledge gaps")
    parser.add_argument("--status", "-s", action="store_true", help="Show system status")
    parser.add_argument("--init", "-i", action="store_true", help="Initialize Thoth KMS")
    parser.add_argument("--queue", "-q", action="store_true", help="Show research queue")
    parser.add_argument("--output", "-o", help="Output file for results (JSON)")

    args = parser.parse_args()

    # Ensure we're in the right directory
    os.chdir(r"C:\Ilium\helos")

    # Import Thoth
    from helos.thoth.brain import brain
    from helos.thoth import ResearchPriority

    if args.init:
        print("=== Initializing Thoth Knowledge Management System ===")
        status = brain.initialize()
        print(json.dumps(status, indent=2, default=str))
        return

    if args.status:
        print("=== Thoth KMS Status ===")
        status = brain.status()
        print(json.dumps(status, indent=2, default=str))
        return

    if args.gaps:
        print("=== Analyzing Knowledge Gaps ===")
        gaps = brain.analyze_gaps()
        report = brain._gap_analyzer.format_report(gaps)
        print(report)
        return

    if args.queue:
        print("=== Research Queue ===")
        topics = brain.queue.list_topics(limit=20)
        for t in topics:
            print(f"  [{t.priority.name:8}] {t.status.value:12} {t.topic}")
        print(f"\nTotal: {brain.queue.size} topics, {brain.queue.pending_count} pending")
        return

    if args.topic:
        print(f"Thoth researching: {args.topic} (depth={args.depth})")
        start = time.time()

        # Add to queue
        existing = None
        for t in brain.queue.list_topics():
            if t.topic.lower() == args.topic.lower():
                existing = t
                break

        if existing:
            topic_id = existing.id
        else:
            t = brain.queue.add_topic(
                args.topic,
                priority=ResearchPriority.HIGH,
                tags=["direct-research"],
            )
            topic_id = t.id

        # Research
        result = brain.research_topic(topic_id, depth=args.depth)

        elapsed = time.time() - start
        print(f"\nStatus: {result.get('status')}")
        print(f"Duration: {elapsed:.1f}s")
        print(f"Vault: {result.get('phases', {}).get('storage', {}).get('vault_path', 'NONE')}")
        print(f"Findings: {len(result.get('key_findings', []))}")

        if result.get("errors"):
            print(f"Errors: {result['errors']}")

        if args.output:
            Path(args.output).write_text(json.dumps(result, indent=2, default=str))
            print(f"Results saved to: {args.output}")

        return

    if args.cycle:
        print(f"Thoth running autonomous cycle (max {args.max_topics} topics)...")
        start = time.time()

        result = brain.autonomous_cycle(max_topics=args.max_topics)

        elapsed = time.time() - start
        print(f"\nCycle complete in {elapsed:.1f}s")
        print(f"Topics researched: {result.get('topics_researched', 0)}")
        print(f"Completed: {result.get('topics_completed', 0)}")
        print(f"Failed: {result.get('topics_failed', 0)}")
        print(f"Total sources: {result.get('total_sources', 0)}")
        print(f"New findings: {result.get('total_new_findings', 0)}")
        print(f"Vault notes: {result.get('vault_notes_created', 0)}")

        if result.get("recommendations"):
            print("\nRecommendations:")
            for r in result["recommendations"]:
                print(f"  - {r}")

        if args.output:
            Path(args.output).write_text(json.dumps(result, indent=2, default=str))
            print(f"\nResults saved to: {args.output}")

        return

    # Default: show help
    parser.print_help()


if __name__ == "__main__":
    main()
