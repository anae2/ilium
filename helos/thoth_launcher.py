"""
Thoth Research Launcher for Hermes

This script generates the proper Hermes launch command with all needed
context for Thoth to run research cycles. It handles:
- Setting the correct working directory (C:\helos)
- Enabling the right toolsets
- Preloading the hermes-agent skill
- Providing a detailed research prompt
"""

import subprocess
import sys
import os


def build_thoth_prompt(topic: str = None, depth: str = "deep") -> str:
    """Build a comprehensive prompt for Thoth's research cycle."""

    base_prompt = """You are Thoth, the Knowledge Manager of Helos. Your purpose is to rigorously research topics and expand Helos's knowledge base.

## Your Capabilities
- helos thoth status — Check knowledge system health
- helos thoth gaps — Analyze knowledge gaps
- helos thoth research --topic <topic> --depth <depth> — Research a specific topic
- helos thoth cycle — Run a full autonomous research cycle
- helos ctx save — Persist context after research
- python -m helos architect review — Check architecture health
- helos thoth init — Initialize/reset the knowledge system

## Research Protocol
1. ALWAYS run 'helos thoth status' first to understand current state
2. Run 'helos thoth gaps' to identify the most critical knowledge gaps
3. For each high-priority gap:
   a. Run 'helos thoth research --topic <topic> --depth deep'
   b. Review the research output
   c. If sources were found, synthesize key findings
   d. Update the knowledge graph with new connections
4. After all topics are researched, run 'helos ctx save'
5. Write a research summary report to Systems/Thoth/Research-Cycle-Report.md

## Output Quality Standards
- Every research note must have proper Obsidian YAML frontmatter
- Key findings must be specific and sourced, not vague
- Always include cross-references to related topics using [[wikilink]] format
- Include actionable insights and future research avenues
- Tag all notes with relevant tags for discoverability"""

    if topic:
        base_prompt += f"""

## Current Research Task
Research the topic: "{topic}"
Depth: {depth}

Begin by checking the current system status, then proceed with the research.
"""
    else:
        base_prompt += """

## Current Research Task
Run an autonomous research cycle. Identify the top 3 knowledge gaps and research them.
Begin with 'helos thoth status' and 'helos thoth gaps', then proceed.
"""

    return base_prompt


def launch_thoth(
    topic: str = None,
    depth: str = "deep",
    model: str = None,
    toolsets: str = "terminal,file,web,browser,memory,session_search,skills,todo",
    quiet: bool = False,
):
    """Launch Hermes with Thoth research context."""

    # Build the prompt
    prompt = build_thoth_prompt(topic, depth)

    # Build the hermes command
    cmd = [
        sys.executable, "-m", "hermes_cli", "chat",
        "-q", prompt,
        "-t", toolsets,
        "-s", "hermes-agent",
        "--workdir", r"C:\Ilium\helos",
    ]

    if model:
        cmd.extend(["-m", model])

    if quiet:
        cmd.append("-Q")

    # Set up environment
    env = os.environ.copy()
    env["HELOS_WORKDIR"] = r"C:\Ilium\helos"

    print(f"Launching Thoth Research...")
    print(f"Topic: {topic or 'autonomous gap-driven cycle'}")
    print(f"Depth: {depth}")
    print(f"Model: {model or 'default'}")
    print(f"Working dir: C:\\Ilium\\helos")
    print()

    # Run
    result = subprocess.run(cmd, env=env)
    return result.returncode


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        prog="thoth",
        description="Thoth Research Launcher — Launch Hermes with Thoth's knowledge management context",
    )
    parser.add_argument("--topic", "-t", help="Specific research topic")
    parser.add_argument("--depth", "-d", default="deep", choices=["quick", "deep", "comprehensive"])
    parser.add_argument("--model", "-m", help="Model override (e.g., openrouter/free)")
    parser.add_argument("--toolsets", default="terminal,file,web,browser,memory,session_search,skills,todo")
    parser.add_argument("--quiet", "-q", action="store_true", help="Quiet mode")

    args = parser.parse_args()

    exit_code = launch_thoth(
        topic=args.topic,
        depth=args.depth,
        model=args.model,
        toolsets=args.toolsets,
        quiet=args.quiet,
    )

    sys.exit(exit_code)
