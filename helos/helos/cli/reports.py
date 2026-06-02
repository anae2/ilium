#!/usr/bin/env python3
"""
Report Browser for Ilium Vault.

Provides a terminal-based report browser and vault report dashboard.
Can be run as:
  - CLI tool: `python -m helos.cli reports`
  - Hermes command: `/reports`

Usage:
    # Browse all reports
    python -m helos.cli.reports browse

    # Search reports by topic
    python -m helos.cli.reports search "Enochian"

    # Show latest report
    python -m helos.cli.reports latest

    # Show report statistics
    python -m helos.cli.reports stats

    # Generate/update the report dashboard in the vault
    python -m helos.cli.reports dashboard

    # Sync research results to vault
    python -m helos.cli.reports sync --query "topic" --mode deep
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VAULT = Path("C:/Ilium/Ilium Vault")
REPORTS = VAULT / "09 Reports"
TOPICS = VAULT / "04 Topics"
SOURCES = VAULT / "06 Sources"


def get_reports() -> list[dict]:
    """Get all reports sorted by date (newest first)."""
    reports = []
    if not REPORTS.exists():
        return reports

    for f in REPORTS.glob("*.md"):
        if f.name.startswith("_") or f.name.startswith("."):
            continue
        content = f.read_text(encoding="utf-8")
        # Parse frontmatter
        query = ""
        mode = "scan"
        date = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")

        if content.startswith("---"):
            end = content.find("---", 3)
            if end > 0:
                fm = content[3:end]
                for line in fm.splitlines():
                    line = line.strip()
                    if line.startswith("query:"):
                        query = line.split(":", 1)[1].strip().strip('"')
                    elif line.startswith("mode:"):
                        mode = line.split(":", 1)[1].strip()
                    elif line.startswith("date:"):
                        date = line.split(":", 1)[1].strip()

        if not query:
            # Extract from filename
            parts = f.stem.split("_", 2)
            if len(parts) >= 3:
                query = parts[2].replace("_", " ").replace("-", " ").title()
            else:
                query = f.stem

        reports.append({
            "file": f,
            "name": f.stem,
            "query": query,
            "mode": mode,
            "date": date,
            "size": f.stat().st_size,
        })

    reports.sort(key=lambda r: r["date"], reverse=True)
    return reports


def browse_reports(args: argparse.Namespace) -> None:
    """Browse reports in the terminal."""
    reports = get_reports()
    if not reports:
        print("No reports found. Run some research first!")
        return

    # Filter by mode if specified
    if args.mode:
        reports = [r for r in reports if r["mode"] == args.mode]
    if args.query:
        q = args.query.lower()
        reports = [r for r in reports if q in r["query"].lower()]

    print(f"\n{'=' * 70}")
    print(f"  Research Reports ({len(reports)} found)")
    print(f"{'=' * 70}\n")

    for i, r in enumerate(reports[:args.limit], 1):
        mode_icon = {
            "scan": "⚡", "deep": "🔬", "explorer": "🗺️",
            "monitor": "📡", "compare": "⚖️", "synthesize": "🧩",
            "extract": "📋", "harvest": "🔧", "audit": "✅", "timeline": "📅",
        }.get(r["mode"], "📄")

        print(f"  {i:3d}. {mode_icon} [{r['mode']:>10s}] {r['query'][:50]}")
        print(f"       {r['date']} | {r['size'] // 1024}KB | {r['name'][:40]}")
        print()

    print(f"  Showing {min(args.limit, len(reports))} of {len(reports)} reports")
    print(f"\n  Open a report: notepad {REPORTS / '<filename.md>'}")


def search_reports(args: argparse.Namespace) -> None:
    """Search reports by topic/keyword."""
    reports = get_reports()
    if not reports:
        print("No reports found.")
        return

    q = args.query.lower()
    results = []
    for r in reports:
        content = r["file"].read_text(encoding="utf-8")
        if q in content.lower():
            # Extract matching context
            lines = content.splitlines()
            matches = []
            for line in lines:
                if q in line.lower():
                    matches.append(line.strip()[:100])
            results.append({**r, "matches": matches[:3]})

    if not results:
        print(f"No reports found matching '{args.query}'")
        return

    print(f"\n  Search results for: '{args.query}' ({len(results)} reports)\n")

    for r in results[:10]:
        print(f"  📄 {r['query'][:60]} [{r['date']}]")
        for m in r.get("matches", []):
            print(f"     → {m}")
        print()


def show_latest(args: argparse.Namespace) -> None:
    """Show the latest report."""
    reports = get_reports()
    if not reports:
        print("No reports found.")
        return

    r = reports[0]
    content = r["file"].read_text(encoding="utf-8")

    print(f"\n  Latest Report: {r['query']}")
    print(f"  Mode: {r['mode']} | Date: {r['date']}\n")

    # Show first 40 lines
    lines = content.splitlines()
    for line in lines[:40]:
        print(f"  {line}")
    if len(lines) > 40:
        print(f"\n  ... ({len(lines) - 40} more lines)")


def show_stats(args: argparse.Namespace) -> None:
    """Show report statistics."""
    reports = get_reports()
    if not reports:
        print("No reports found.")
        return

    # Count by mode
    modes: dict[str, int] = {}
    for r in reports:
        modes[r["mode"]] = modes.get(r["mode"], 0) + 1

    # Count wiki notes
    wiki_count = 0
    for domain_dir in TOPICS.iterdir():
        if domain_dir.is_dir() and not domain_dir.name.startswith("_"):
            wiki_count += len([f for f in domain_dir.glob("*.md")
                             if not f.name.startswith("MOC-") and not f.name.startswith("_")])

    # Count sources
    source_count = len(list(SOURCES.glob("*.md"))) if SOURCES.exists() else 0

    # Count MOCs
    moc_count = len(list(TOPICS.rglob("MOC-*.md")))

    print(f"\n{'=' * 50}")
    print(f"  Report & Wiki Statistics")
    print(f"{'=' * 50}\n")
    print(f"  Total Reports:    {len(reports)}")
    print(f"  Wiki Notes:       {wiki_count}")
    print(f"  MOCs:             {moc_count}")
    print(f"  Source Notes:     {source_count}")
    print()
    print(f"  Reports by Mode:")
    for mode, count in sorted(modes.items(), key=lambda x: -x[1]):
        bar = "█" * count + "░" * (20 - count)
        print(f"    {mode:>12s}: {bar} ({count})")


def generate_dashboard(args: argparse.Namespace) -> None:
    """Generate/update the report dashboard note in the vault."""
    reports = get_reports()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Group reports by mode
    by_mode: dict[str, list[dict]] = {}
    for r in reports:
        by_mode.setdefault(r["mode"], []).append(r)

    # Count wiki stats
    wiki_count = 0
    moc_count = 0
    for domain_dir in TOPICS.iterdir():
        if domain_dir.is_dir() and not domain_dir.name.startswith("_"):
            wiki_count += len([f for f in domain_dir.glob("*.md")
                             if not f.name.startswith("MOC-") and not f.name.startswith("_")])
    moc_count = len(list(TOPICS.rglob("MOC-*.md")))
    source_count = len(list(SOURCES.glob("*.md"))) if SOURCES.exists() else 0

    lines = [
        "---",
        "type: dashboard",
        f"updated: {now}",
        "tags: [dashboard, reports, wiki]",
        "---",
        "",
        "# 📊 Research & Wiki Dashboard",
        "",
        f"> Last synced: {now}",
        "",
        "---",
        "",
        "## 📈 Summary",
        "",
        f"| Metric | Count |",
        f"|--------|-------|",
        f"| Research Reports | {len(reports)} |",
        f"| Wiki Notes | {wiki_count} |",
        f"| MOCs | {moc_count} |",
        f"| Source Notes | {source_count} |",
        "",
        "---",
        "",
        "## 📑 Reports by Mode",
        "",
    ]

    mode_descriptions = {
        "scan": ("⚡ Scan", "Quick surface research"),
        "deep": ("🔬 Deep", "Comprehensive deep research"),
        "explorer": ("🗺️ Explorer", "Open-ended exploration"),
        "monitor": ("📡 Monitor", "Ongoing monitoring"),
        "compare": ("⚖️ Compare", "Comparative analysis"),
        "synthesize": ("🧩 Synthesize", "Merged research threads"),
        "extract": ("📋 Extract", "Targeted extraction"),
        "harvest": ("🔧 Harvest", "Technical pattern extraction"),
        "audit": ("✅ Audit", "Accuracy verification"),
        "timeline": ("📅 Timeline", "Chronological research"),
    }

    for mode, mode_reports in sorted(by_mode.items()):
        icon, desc = mode_descriptions.get(mode, ("📄", mode.title()))
        lines.append(f"### {icon} {mode.title()} ({len(mode_reports)} reports)")
        lines.append("")
        for r in mode_reports[:5]:
            link_name = r["file"].stem
            lines.append(f"- [[{link_name}|{r['query'][:45]}]] ({r['date']})")
        if len(mode_reports) > 5:
            lines.append(f"- ... and {len(mode_reports) - 5} more")
        lines.append("")

    lines += [
        "---",
        "",
        "## 🗺️ Wiki Topics",
        "",
        "### Maps of Content",
        "",
    ]

    # List all MOCs
    for domain_dir in sorted(TOPICS.iterdir()):
        if not domain_dir.is_dir() or domain_dir.name.startswith("_"):
            continue
        moc = domain_dir / f"MOC-{domain_dir.name}.md"
        if moc.exists():
            note_count = len([f for f in domain_dir.glob("*.md")
                            if not f.name.startswith("MOC-") and not f.name.startswith("_")])
            lines.append(f"- [[MOC-{domain_dir.name}]] — {note_count} wiki notes")

    lines += [
        "",
        "---",
        "",
        "## 🔗 Quick Actions",
        "",
        "- **Run research**: `/research <mode> <query>`",
        "- **Browse vault**: Open [[_Home]] or [[_Index]]",
        "- **View wiki**: Browse [[04 Topics]]",
        "- **Read sources**: Browse [[06 Sources]]",
        "",
        "---",
        "",
        f"*Auto-maintained by Thoth → Wiki Pipeline | {now}*",
    ]

    # Write dashboard
    dashboard_path = VAULT / "09 Reports" / "_Dashboard.md"
    dashboard_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Dashboard updated: {dashboard_path}")
    print(f"  Reports: {len(reports)}")
    print(f"  Wiki notes: {wiki_count}")
    print(f"  MOCs: {moc_count}")
    print(f"  Sources: {source_count}")


def main():
    parser = argparse.ArgumentParser(description="Report Browser for Ilium Vault")
    subparsers = parser.add_subparsers(dest="command", help="Command")

    # browse
    p_browse = subparsers.add_parser("browse", help="Browse reports")
    p_browse.add_argument("--mode", "-m", help="Filter by mode")
    p_browse.add_argument("--query", "-q", help="Filter by query")
    p_browse.add_argument("--limit", "-l", type=int, default=20, help="Max reports to show")
    p_browse.set_defaults(func=browse_reports)

    # search
    p_search = subparsers.add_parser("search", help="Search reports by topic")
    p_search.add_argument("query", help="Search query")
    p_search.set_defaults(func=search_reports)

    # latest
    p_latest = subparsers.add_parser("latest", help="Show latest report")
    p_latest.set_defaults(func=show_latest)

    # stats
    p_stats = subparsers.add_parser("stats", help="Show report statistics")
    p_stats.set_defaults(func=show_stats)

    # dashboard
    p_dash = subparsers.add_parser("dashboard", help="Generate report dashboard")
    p_dash.set_defaults(func=generate_dashboard)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
