from __future__ import annotations

import argparse
import yaml
from helos import __version__


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="helos",
        description="Helos — The Hermes-Linked Esoteric Operating System for Helen",
    )
    parser.add_argument("--version", action="version", version=f"helos {__version__}")
    sub = parser.add_subparsers(title="commands", dest="command")

    p_boot = sub.add_parser("boot", help="Boot the Helos kernel")
    p_boot.add_argument("--profile", "-p", help="Profile name to load")
    p_boot.add_argument("--load-context", help="Load context from file before boot")
    p_boot.set_defaults(func=_cmd_boot)

    p_status = sub.add_parser("status", help="Show system status")
    p_status.set_defaults(func=_cmd_status)

    p_reflect = sub.add_parser("reflect", help="Run system reflection")
    p_reflect.add_argument("topic", nargs="?", help="Reflection topic")
    p_reflect.set_defaults(func=_cmd_reflect)

    p_research = sub.add_parser("research", help="Research a topic")
    p_research.add_argument("query", help="Research query")
    p_research.add_argument(
        "--depth",
        choices=["quick", "deep", "minimal", "comprehensive", "focused"],
        default="quick",
    )
    p_research.set_defaults(func=_cmd_research)

    p_cultivate = sub.add_parser("cultivate", help="Cultivation operations")
    p_cultivate_sub = p_cultivate.add_subparsers(dest="cultivate_command")
    p_cultivate_status = p_cultivate_sub.add_parser("status", help="Cultivation status")
    p_cultivate_status.set_defaults(func=_cmd_cultivate_status)
    p_cultivate.set_defaults(func=_cmd_cultivate_status)

    p_agent = sub.add_parser("agent", help="Agent management")
    p_agent_sub = p_agent.add_subparsers(dest="agent_action")
    p_agent_list = p_agent_sub.add_parser("list", help="List agents")
    p_agent_list.set_defaults(func=_cmd_agent_list)
    p_agent_inspect = p_agent_sub.add_parser("inspect", help="Inspect an agent")
    p_agent_inspect.add_argument("name", help="Agent name")
    p_agent_inspect.set_defaults(func=_cmd_agent_inspect)
    p_agent_load = p_agent_sub.add_parser("load", help="Load an agent from a manifest")
    p_agent_load.add_argument("--file", "-f", required=True, help="Path to agent manifest")
    p_agent_load.add_argument("--no-register", action="store_true")
    p_agent_load.set_defaults(func=_cmd_agent_load)

    p_memory = sub.add_parser("memory", help="Memory management")
    p_memory.add_argument("action", choices=["status", "prune"])
    p_memory.add_argument("--tier", choices=["working", "short", "long", "reflective"])
    p_memory.set_defaults(func=_cmd_memory)

    p_ctx = sub.add_parser("ctx", help="Context save/load/status")
    p_ctx.add_argument("action", choices=["save", "load", "status"])
    p_ctx.add_argument("--file", "-f", help="Override context file path")
    p_ctx.set_defaults(func=_cmd_ctx)

    p_arch = sub.add_parser("architect", help="Vishwakarma — System Architect operations")
    p_arch.add_argument("action",
                         choices=["survey", "review", "coherence", "reliability",
                                  "responsiveness", "manifesto"])
    p_arch.set_defaults(func=_cmd_architect)

    p_thoth = sub.add_parser("thoth", help="Thoth — Knowledge Management System")
    p_thoth.add_argument("action",
                          choices=["status", "research", "cycle", "gaps", "init"])
    p_thoth.add_argument("--topic", "-t", help="Research topic")
    p_thoth.add_argument("--depth", "-d", choices=["quick", "deep", "minimal", "comprehensive"], default="deep")
    p_thoth.set_defaults(func=_cmd_thoth)

    p_vault = sub.add_parser("vault", help="Obsidian vault operations")
    p_vault.add_argument("action", choices=["scan", "sync", "index", "search", "stats"])
    p_vault.add_argument("--query", "-q", help="Search query")
    p_vault.add_argument("--limit", "-l", type=int, default=10)
    p_vault.set_defaults(func=_cmd_vault)

    p_meta = sub.add_parser("meta", help="Self-modification operations")
    p_meta.add_argument("action", choices=["review", "branch", "evolve"])
    p_meta.set_defaults(func=_cmd_meta)

    p_esoteric = sub.add_parser("esoteric", help="Esoteric calculations")
    p_esoteric.add_argument("calc", choices=["now", "natal", "transit"])
    p_esoteric.add_argument("--date", help="ISO date override")
    p_esoteric.set_defaults(func=_cmd_esoteric)

    p_kali = sub.add_parser("kali", help="Kali — Refiner and Pruner")
    p_kali.add_argument("action", choices=["scan", "analyze", "cull", "verify", "report"])
    p_kali.add_argument("--dry-run", action="store_true", default=True, help="Dry run (default)")
    p_kali.add_argument("--execute", action="store_true", default=False, help="Execute changes")
    p_kali.add_argument("--yes", "-y", action="store_true", default=False, help="Skip confirmation")
    p_kali.add_argument("--oversized-threshold", type=int, default=500)
    p_kali.add_argument("--helos-home", type=str, default=None)
    p_kali.set_defaults(func=_cmd_kali)

    # ── Project Management ──────────────────────────────────────────────
    p_project = sub.add_parser("project", help="Project management for Helos")
    p_project_sub = p_project.add_subparsers(dest="project_action")

    # project list
    p_proj_list = p_project_sub.add_parser("list", help="List projects")
    p_proj_list.add_argument("--phase", choices=["idea","planning","in_progress","testing","complete","archived"])
    p_proj_list.add_argument("--priority", choices=["critical","high","normal","low","wishlist"])
    p_proj_list.add_argument("--agent", help="Filter by agent owner")
    p_proj_list.add_argument("--component", help="Filter by Helos component")
    p_proj_list.add_argument("--active", action="store_true", help="Active projects only")
    p_proj_list.add_argument("--done", action="store_true", help="Completed projects only")
    p_proj_list.set_defaults(func=lambda a: _cmd_project(a))

    # project show
    p_proj_show = p_project_sub.add_parser("show", help="Show project details")
    p_proj_show.add_argument("project_id", help="Project ID")
    p_proj_show.set_defaults(func=lambda a: _cmd_project(a))

    # project create
    p_proj_create = p_project_sub.add_parser("create", help="Create a new project")
    p_proj_create.add_argument("--title", required=True, help="Project title")
    p_proj_create.add_argument("--description", default="", help="Description")
    p_proj_create.add_argument("--priority", default="normal", choices=["critical","high","normal","low","wishlist"])
    p_proj_create.add_argument("--component", default="", help="Helos component")
    p_proj_create.add_argument("--agent", default="helos", help="Owning agent")
    p_proj_create.add_argument("--tags", default="", help="Comma-separated tags")
    p_proj_create.set_defaults(func=lambda a: _cmd_project(a))

    # project start
    p_proj_start = p_project_sub.add_parser("start", help="Start a project")
    p_proj_start.add_argument("project_id", help="Project ID")
    p_proj_start.set_defaults(func=lambda a: _cmd_project(a))

    # project task
    p_proj_task = p_project_sub.add_parser("task", help="Add a task to a project")
    p_proj_task.add_argument("project_id", help="Project ID")
    p_proj_task.add_argument("--title", required=True, help="Task title")
    p_proj_task.add_argument("--description", default="", help="Task description")
    p_proj_task.add_argument("--agent", default="", help="Agent responsible")
    p_proj_task.set_defaults(func=lambda a: _cmd_project(a))

    # project complete-task
    p_proj_comptask = p_project_sub.add_parser("complete-task", help="Complete a task")
    p_proj_comptask.add_argument("project_id", help="Project ID")
    p_proj_comptask.add_argument("task_id", help="Task ID")
    p_proj_comptask.set_defaults(func=lambda a: _cmd_project(a))

    # project archive
    p_proj_archive = p_project_sub.add_parser("archive", help="Archive a project")
    p_proj_archive.add_argument("project_id", help="Project ID")
    p_proj_archive.set_defaults(func=lambda a: _cmd_project(a))

    # project progress
    p_proj_progress = p_project_sub.add_parser("progress", help="Show project progress")
    p_proj_progress.add_argument("project_id", help="Project ID")
    p_proj_progress.set_defaults(func=lambda a: _cmd_project(a))

    # project ideas
    p_proj_ideas = p_project_sub.add_parser("ideas", help="Generate project ideas")
    p_proj_ideas.add_argument("--count", type=int, default=10, help="Max ideas to generate")
    p_proj_ideas.add_argument("--save", action="store_true", help="Save ideas to store")
    p_proj_ideas.set_defaults(func=lambda a: _cmd_project(a))

    # project status (dashboard)
    p_proj_status = p_project_sub.add_parser("status", help="Project dashboard")
    p_proj_status.set_defaults(func=lambda a: _cmd_project(a))

    # project export
    p_proj_export = p_project_sub.add_parser("export", help="Export projects")
    p_proj_export.add_argument("--format", choices=["json","md"], default="json")
    p_proj_export.add_argument("--output", help="Output file path")
    p_proj_export.set_defaults(func=lambda a: _cmd_project(a))

    # ── Git ─────────────────────────────────────────────────────────────
    p_git = sub.add_parser("git", help="Git version control governance")
    p_git.add_argument("action", choices=["status", "log", "branch", "merge", "push", "pull", "stash", "diff"])
    p_git.add_argument("--branch", "-b", help="Branch name for branch/log/merge actions")
    p_git.add_argument("--max-count", "-n", type=int, default=20, help="Max entries for log")
    p_git.add_argument("--push", action="store_true", default=False, help="Push after merge")
    p_git.add_argument("--delete-after", action="store_true", default=False, help="Delete branch after merge")
    p_git.add_argument("--strategy", choices=["merge", "squash", "rebase"], default="merge")
    p_git.add_argument("--staged", action="store_true", default=False, help="Show staged diff")
    p_git.set_defaults(func=_cmd_git)

    p_about = sub.add_parser("about", help="About Helos")
    p_about.set_defaults(func=_cmd_about)

    return parser


def _cmd_boot(args):
    from helos.kernel.boot import boot
    result = boot(load_context_path=args.load_context)
    from rich import print_json
    print_json(data=result)
    return 0


def _cmd_status(args):
    from helos.kernel.boot import _version
    print(f"Helos v{_version()}")
    print("Status: ready")
    print(f"Vault: {__import__('helos.kernel.config', fromlist=['config']).config.vault_path}")
    return 0


def _cmd_reflect(args):
    from helos.reflection.reports import quick_reflect
    report = quick_reflect(topic=args.topic)
    print(report)
    return 0


def _cmd_research(args):
    from helos.research.pipeline import ResearchPipeline
    pipeline = ResearchPipeline()
    result = pipeline.run(query=args.query, depth=args.depth)
    from rich import print_json
    print_json(data=result)
    return 0


def _cmd_cultivate_status(args):
    print("Cultivation status — not yet implemented")
    return 0


def _cmd_agent_list(args):
    from helos.agents.registry import AgentRegistry
    reg = AgentRegistry()
    agents = reg.list_agents()
    print(f"Agents ({len(agents)}):")
    for a in agents:
        print(f"  - {a['name']}: {a.get('purpose', '')}")
    return 0


def _cmd_agent_inspect(args):
    from helos.agents.registry import AgentRegistry
    reg = AgentRegistry()
    agent = reg.get(args.name)
    if agent:
        from rich import print_json
        print_json(data=agent)
    else:
        print(f"Agent '{args.name}' not found")
        return 1
    return 0


def _cmd_agent_load(args):
    from helos.agents.loader import load_agent_manifest
    result = load_agent_manifest(
        file_path=args.file,
        register=not args.no_register,
        seed_memory=True,
    )
    from rich import print_json
    print_json(data=result)
    if "error" in result:
        return 1
    return 0


def _cmd_memory(args):
    print(f"Memory {args.action} (tier={args.tier or 'all'})")
    return 0


def _cmd_ctx(args):
    from helos.kernel.config import config
    import json

    if args.action == "save":
        from helos.context import save_context
        result = save_context(file_path=args.file)
        print(json.dumps({
            "status": "ok",
            "agents": len(result.get("agents", [])),
            "memory_total": sum(len(v) for v in result.get("memory", {}).values()),
        }, indent=2))
    elif args.action == "load":
        from helos.context import load_context
        data = load_context(file_path=args.file)
        print(json.dumps({
            "status": "ok",
            "generated_at": data.get("generated_at", "?"),
            "agents": len(data.get("agents", [])),
        }, indent=2))
    elif args.action == "status":
        import pathlib
        f = pathlib.Path(args.file) if args.file else config.context_file
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            print(json.dumps({
                "exists": True,
                "file": str(f),
                "generated_at": data.get("generated_at", "?"),
                "version": data.get("format_version", "?"),
                "agents": len(data.get("agents", [])),
            }, indent=2))
        else:
            print(json.dumps({"exists": False, "file": str(f)}))
    return 0


def _cmd_meta(args):
    print(f"Meta {args.action}")
    return 0


def _cmd_esoteric(args):
    print(f"Esoteric: {args.calc} (date={args.date or 'now'})")
    return 0


def _cmd_git(args):
    """Git version control governance — Kali's domain."""
    from helos.git import GitGovernance

    git = GitGovernance()

    if args.action == "status":
        status = git.status()
        print(f"\n{'═' * 50}")
        print(f"  HELOS GIT STATUS")
        print(f"{'═' * 50}")
        print(f"  Branch: {status.current_branch}")
        print(f"  Clean: {'Yes ✓' if status.is_clean else 'No ✗'}")
        if status.ahead:
            print(f"  Ahead: {status.ahead} commits")
        if status.behind:
            print(f"  Behind: {status.behind} commits")
        if status.staged:
            print(f"\n  Staged ({len(status.staged)}):")
            for f in status.staged[:10]:
                print(f"    + {f}")
        if status.modified:
            print(f"\n  Modified ({len(status.modified)}):")
            for f in status.modified[:10]:
                print(f"    ~ {f}")
        if status.untracked:
            print(f"\n  Untracked ({len(status.untracked)}):")
            for f in status.untracked[:10]:
                print(f"    ? {f}")
        if status.agent_branches:
            print(f"\n  Agent Branches ({len(status.agent_branches)}):")
            for b in status.agent_branches[:10]:
                current = " *" if b.is_current else "  "
                remote = " [remote]" if b.is_remote else ""
                print(f"    {current} {b.name}{remote} — {b.last_commit[:8]} ({b.last_commit_date[:10]})")
        if status.last_commit:
            lc = status.last_commit
            print(f"\n  Last Commit: {lc.short_hash} — {lc.message[:60]}")
            print(f"    by {lc.author} on {lc.date[:10]}")
        print(f"{'═' * 50}")
        return 0

    elif args.action == "log":
        commits = git.log(max_count=args.max_count, branch=args.branch)
        print(f"\n{'═' * 60}")
        print(f"  COMMIT LOG" + (f" ({args.branch})" if args.branch else ""))
        print(f"{'═' * 60}")
        for c in commits:
            print(f"  {c.short_hash}  {c.date[:10]}  {c.message[:70]}")
            print(f"           {c.author}")
        print(f"{'═' * 60}")
        return 0

    elif args.action == "branch":
        if not args.branch:
            # List agent branches
            branches = git.branch_list()
            print(f"\nAgent Branches ({len(branches)}):")
            for b in branches:
                exists = "✓" if git.branch_exists(b) else "✗"
                print(f"  {exists} {b}")
        else:
            # Create branch
            if git.branch_exists(args.branch):
                print(f"Branch '{args.branch}' already exists")
                return 1
            git.branch_create(args.branch, checkout=True)
            print(f"Created and switched to branch: {args.branch}")
        return 0

    elif args.action == "merge":
        if not args.branch:
            print("Error: --branch is required for merge")
            return 1
        merge_commit = git.merge(
            branch=args.branch,
            strategy=args.strategy,
            delete_after=args.delete_after,
            push=args.push,
        )
        print(f"Merged {args.branch} → {merge_commit[:8]}")
        return 0

    elif args.action == "push":
        git.push(branch=args.branch)
        print(f"Pushed {args.branch or 'current branch'} to origin")
        return 0

    elif args.action == "pull":
        git.pull(branch=args.branch)
        print(f"Pulled {args.branch or 'current branch'} from origin")
        return 0

    elif args.action == "stash":
        git.stash(message=args.branch or "helos stash")
        print("Changes stashed")
        return 0

    elif args.action == "diff":
        diff = git.diff(staged=args.staged)
        if diff:
            print(diff)
        else:
            print("No differences")
        return 0

    return 0


def _cmd_about(args):
    print("Helos — Hermes-Linked Esoteric Operating System")
    print("Personalized for Helen of Troy")
    print("Version:", __import__("helos", fromlist=["__version__"]).__version__)
    return 0


def _cmd_kali(args):
    from pathlib import Path
    from helos.agents.kali import KaliAgent, OVERSIZED_THRESHOLD

    helos_home = Path(args.helos_home) if args.helos_home else Path(__file__).resolve().parent.parent
    git_workdir = helos_home.parent

    kali = KaliAgent(
        helos_home=helos_home,
        git_workdir=git_workdir,
        oversized_threshold=args.oversized_threshold,
    )

    if args.action == "scan":
        # Phase 1+2 only: scan and analyze, no changes
        candidates = kali._scan_import_graph()
        analyzed = kali._analyze_candidates(candidates)
        print(f"\nKali scan: {len(analyzed)} candidates found")
        for c in analyzed:
            print(f"  [{c.risk}] {c.name}: {c.reason.value} ({c.confidence:.0%}) — {c.recommendation[:80]}")
        return 0

    elif args.action == "report":
        # Full dry run with report
        report = kali.run(dry_run=True, confirm=True)
        print(f"\n{report.summary}")
        return 0

    elif args.action == "cull":
        # Execute (or dry run)
        dry_run = not args.execute
        report = kali.run(dry_run=dry_run, confirm=args.yes)
        print(f"\n{report.summary}")
        if report.verification:
            print(f"Verification: {report.verification.get('overall', 'N/A')}")
        return 0

    elif args.action == "verify":
        report = kali.run(dry_run=True, confirm=True)
        verification = kali._verify()
        print(f"Verification: {verification.get('overall', 'N/A')}")
        return 0

    elif args.action == "analyze":
        candidates = kali._scan_import_graph()
        analyzed = kali._analyze_candidates(candidates)
        approved = kali._propose_to_architect(analyzed)
        print(f"\nKali analysis: {len(analyzed)} candidates, {len(approved)} approved")
        for c in approved:
            print(f"  ✓ {c.name}: {c.reason.value}")
        for c in analyzed:
            if c not in approved:
                print(f"  — {c.name}: {c.reason.value} ({c.risk})")
        return 0

    return 0


def _cmd_project(args):
    """Project management — route to project CLI handler."""
    from helos.projects.cli import handle
    return handle(args)


def _cmd_architect(args):
    from helos.meta.architect import architect

    action = args.action

    if action == "survey":
        survey = architect.survey_system()
        print(f"\n╔═══ SYSTEM SURVEY ═══")
        print(f"Overall Status: {survey['overall_status'].upper()}")
        print(f"Components: {len(survey['components'])}")
        print(f"Issues: {survey['total_issues']}")
        print()
        for name, data in survey['components'].items():
            status = data.get('status', '?')
            icon = '✓' if status in ('healthy', 'thriving') else '⚠' if status == 'degraded' else '✗'
            extra = ''
            if 'entries' in data:
                extra = f" ({data['entries']} entries)"
            elif 'agents' in data:
                extra = f" ({data['agents']} agents)"
            elif 'nodes' in data:
                extra = f" ({data['nodes']} nodes)"
            print(f"  {icon} {name}: {status}{extra}")
        return 0

    elif action == "review":
        review = architect.review_architecture()
        print(f"\n╔═══ ARCHITECTURE REVIEW ═══")
        print(f"Timestamp: {review.timestamp}")
        print(f"Overall Health: {review.overall_health.value.upper()}")
        print(f"  Coherence:     {review.coherence_score:.0%}")
        print(f"  Reliability:   {review.reliability_score:.0%}")
        print(f"  Responsiveness: {review.responsiveness_score:.0%}")
        print()
        if review.design_violations:
            print("Design Violations:")
            for v in review.design_violations:
                print(f"  ⚠ [{v['severity']}] {v['component']}: {v['violation']}")
            print()
        if review.opportunities:
            print("Opportunities:")
            for op in review.opportunities:
                print(f"  ~ {op}")
            print()
        if review.action_items:
            print("Action Items:")
            for item in review.action_items:
                print(f"  > [{item['priority']}] {item['action']}")
            print()
        print(review.grand_design_alignment)
        return 0

    elif action == "coherence":
        result = architect.check_coherence()
        print(f"\n╔═══ COHERENCE CHECK ═══")
        print(f"Coherent: {'YES' if result['coherent'] else 'NO'}")
        print()
        for check in result['checks']:
            icon = '✓' if check['status'] == 'pass' else '⚠' if check['status'] == 'warning' else '✗'
            print(f"  {icon} {check['check']}: {check['detail']}")
        return 0

    elif action == "reliability":
        report = architect.reliability_report()
        print(f"\n╔═══ RELIABILITY REPORT ═══")
        print()
        if report['single_points_of_failure']:
            print("Single Points of Failure:")
            for spof in report['single_points_of_failure']:
                print(f"  ✗ {spof['component']}: {spof['risk']}")
            print()
        if report['redundancy_gaps']:
            print("Redundancy Gaps:")
            for gap in report['redundancy_gaps']:
                print(f"  ~ {gap['component']}: {gap['note']}")
            print()
        if report['recommendations']:
            print("Recommendations:")
            for rec in report['recommendations']:
                print(f"  > {rec}")
        else:
            print("No critical reliability issues detected.")
        return 0

    elif action == "responsiveness":
        profile = architect.responsiveness_profile()
        print(f"\n╔═══ RESPONSIVENESS PROFILE ═══")
        print()
        for tier, latency in profile['memory_tier_latency'].items():
            if isinstance(latency, (int, float)):
                bar = '█' * min(int(latency / 10), 20)
                print(f"  {tier}: {latency:.1f}ms {bar}")
            else:
                print(f"  {tier}: {latency}")
        print()
        if profile['bottlenecks']:
            print("Bottlenecks:")
            for b in profile['bottlenecks']:
                print(f"  ⚠ {b['tier']}: {b['latency_ms']}ms ({b['severity']})")
        if profile['recommendations']:
            print()
            for rec in profile['recommendations']:
                print(f"  > {rec}")
        return 0

    elif action == "manifesto":
        print(architect.grand_design_manifesto())
        return 0

    return 0


def _cmd_thoth(args):
    import json
    from helos.thoth.brain import brain

    action = args.action

    if action == "status":
        status = brain.status()
        print(f"\n╔═══ THOTH KNOWLEDGE MANAGEMENT ═══")
        print(f"Health: {status['health'].upper()}")
        print(f"Topics: {status['queue']['total_topics']} ({status['queue']['by_status']})")
        print(f"Research Notes: {status['research_notes_in_vault']}")
        print(f"Knowledge Graph: {status['knowledge_graph']['nodes']} nodes, {status['knowledge_graph']['edges']} edges")
        print(f"Gaps: {status['gaps']['total']} ({status['gaps']['critical']} critical, {status['gaps']['high']} high)")
        print(f"Cycles: {status['cycles_completed']} | Sources: {status['total_sources_researched']} | Notes: {status['total_vault_notes']}")
        print()
        maturity = status.get("maturity_distribution", {})
        if maturity:
            print("Maturity Distribution:")
            for level, count in maturity.items():
                bar = "█" * count
                print(f"  {level}: {bar} ({count})")
        return 0

    elif action == "research":
        topic = args.topic
        depth = args.depth
        if not topic:
            print("Error: --topic is required")
            return 1

        # Add to queue
        from helos.thoth import ResearchPriority
        existing = None
        for t in brain.queue.list_topics():
            if t.topic.lower() == topic.lower():
                existing = t
                break

        if existing:
            topic_id = existing.id
        else:
            t = brain.queue.add_topic(topic, priority=ResearchPriority.HIGH, tags=["cli-research"])
            topic_id = t.id

        print(f"Thoth researching: {topic} (depth={depth})...")
        result = brain.research_topic(topic_id, depth=depth)
        print(json.dumps(result, indent=2, default=str))
        return 0

    elif action == "cycle":
        max_topics = 3
        print(f"Thoth running autonomous cycle (max {max_topics} topics)...")
        result = brain.autonomous_cycle(max_topics=max_topics)
        print(json.dumps(result, indent=2, default=str))
        return 0

    elif action == "gaps":
        gaps = brain.analyze_gaps()
        report = brain._gap_analyzer.format_report(gaps)
        print(report)
        return 0

    elif action == "init":
        status = brain.initialize()
        print(json.dumps(status, indent=2, default=str))
        return 0

    return 0


def _cmd_vault(args):
    import json
    from helos.knowledge.obsidian import ObsidianBridge

    bridge = ObsidianBridge()

    if args.action == "scan":
        result = bridge.scan_vault()
        print(f"Vault scan: {result['total_notes']} MD notes, {result.get('total_excalidraw', 0)} excalidraw files")
        for n in result.get("notes", [])[:5]:
            print(f"  - {n['title']} ({n.get('size', 0)} bytes)")
        for ef in result.get("excalidraw", [])[:5]:
            print(f"  📊 {ef['title']} ({ef.get('element_count', 0)} elements)")
        return 0

    elif args.action == "sync":
        result = bridge.sync_index()
        print(f"Vault sync: {result.get('indexed', 0)} indexed, {result.get('total_indexed', 0)} total")
        return 0

    elif args.action == "search":
        if not args.query:
            print("Error: --query required"); return 1
        results = bridge.search_notes(args.query, limit=args.limit)
        print(f"Search '{args.query}': {len(results)} results")
        for r in results:
            print(f"  [{r['score']:.1f}] {r['title']}")
        return 0

    elif args.action == "index":
        bridge._index = {}
        result = bridge.sync_index()
        print(f"Re-indexed: {result.get('total_indexed', 0)} files")
        return 0

    elif args.action == "stats":
        result = bridge.scan_vault()
        print(json.dumps({"notes": result["total_notes"], "excalidraw": result.get("total_excalidraw", 0)}, indent=2))
        return 0

    return 0
