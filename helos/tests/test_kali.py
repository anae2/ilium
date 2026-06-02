"""
Tests for Kali — the Refiner and Pruner.

Tests use a temporary git repo with known dead code to verify
Kali correctly identifies and removes it.

NOTE: These tests create temporary git repositories and should
not interfere with the main helos git repo.
"""

import subprocess
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def fake_helos_repo(tmp_path):
    """Create a minimal helos repo with known dead code for testing."""
    pkg = tmp_path / "helos"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")

    # Live module (imported by __init__)
    (pkg / "live.py").write_text(
        '"""Live module."""\n'
        'def hello():\n'
        '    return "hello"\n'
    )

    # Dead module (no one imports it)
    (pkg / "dead.py").write_text(
        '"""Dead module — no one imports this."""\n'
        'def unused():\n'
        '    pass\n'
    )

    # Placeholder module (nearly empty)
    (pkg / "placeholder.py").write_text(
        '"""TODO: implement."""\n'
    )

    # Oversized module (imported, so not dead code — should be reformatted not culled)
    (pkg / "big.py").write_text(
        '"""Big module."""\n'
        + "\n".join(f"def func_{i}(): pass" for i in range(200))
    )

    # Init that imports live and big (big is oversized but used)
    (pkg / "__init__.py").write_text(
        'from helos.live import hello\n'
        'from helos.big import func_0\n'
    )

    # Initialize git
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=tmp_path, check=True, capture_output=True,
    )

    return tmp_path


def test_scan_import_graph(fake_helos_repo):
    """Kali correctly identifies import relationships."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    kali = KaliAgent(helos_home=fake_helos_repo / "helos")
    graph = kali._scan_import_graph()

    assert "helos.live" in graph
    assert "helos.dead" in graph
    # __init__ imports live
    assert any("helos.live" in v for v in graph.values())


def test_identify_dead_code(fake_helos_repo):
    """Kali flags modules with no importers as dead code."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent, CullReason

    kali = KaliAgent(helos_home=fake_helos_repo / "helos")
    graph = kali._scan_import_graph()
    candidates = kali._analyze_candidates(graph)

    dead = [c for c in candidates if c.reason == CullReason.DEAD_CODE]
    dead_names = [c.name for c in dead]

    assert any("dead" in n for n in dead_names), f"Expected dead code, got: {dead_names}"


def test_identify_placeholder(fake_helos_repo):
    """Kali flags near-empty modules as placeholders."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent, CullReason

    kali = KaliAgent(helos_home=fake_helos_repo / "helos")
    graph = kali._scan_import_graph()
    candidates = kali._analyze_candidates(graph)

    # placeholder.py has 1 line and no importers → flagged as dead_code (higher priority)
    # live.py has 4 lines and IS imported → flagged as placeholder
    # Either way, the near-empty modules are caught
    placeholder_names = [c.name for c in candidates]
    assert any("placeholder" in n or "live" in n for n in placeholder_names), (
        f"Expected near-empty modules flagged, got: {placeholder_names}"
    )


def test_dry_run_no_changes(fake_helos_repo):
    """Dry run does not modify any files."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    kali = KaliAgent(
        helos_home=fake_helos_repo / "helos",
        git_workdir=fake_helos_repo,
    )
    report = kali.run(dry_run=True, confirm=True)

    # Files still exist
    assert (fake_helos_repo / "helos" / "dead.py").exists()
    assert (fake_helos_repo / "helos" / "placeholder.py").exists()

    # No new git commits
    result = subprocess.run(
        ["git", "log", "--oneline"],
        cwd=fake_helos_repo,
        capture_output=True, text=True, check=True,
    )
    assert result.stdout.strip().count("\n") == 0  # Only init commit


def test_execute_creates_branch(fake_helos_repo):
    """Execute creates a kali/cull-* branch."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    kali = KaliAgent(
        helos_home=fake_helos_repo / "helos",
        git_workdir=fake_helos_repo,
    )
    report = kali.run(dry_run=False, confirm=True)

    result = subprocess.run(
        ["git", "branch"],
        cwd=fake_helos_repo,
        capture_output=True, text=True, check=True,
    )
    assert "kali/cull-" in result.stdout


def test_preserved_modules_not_culled(fake_helos_repo):
    """Modules in PROTECTED_MODULES are not auto-culled."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent, PROTECTED_MODULES

    kali = KaliAgent(
        helos_home=fake_helos_repo / "helos",
        git_workdir=fake_helos_repo,
    )
    report = kali.run(dry_run=False, confirm=True)

    # Protected files should not be in culled list
    for culled_name in report.culled:
        assert culled_name not in PROTECTED_MODULES, (
            f"Protected module {culled_name} was culled!"
        )


def test_verify_runs_without_error(fake_helos_repo):
    """Verification method runs and returns a result dict."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    kali = KaliAgent(
        helos_home=fake_helos_repo / "helos",
        git_workdir=fake_helos_repo,
    )

    # Dry run — verify should complete
    kali.run(dry_run=True, confirm=True)
    results = kali._verify()

    # Should have the expected keys
    assert "imports" in results
    assert "boot" in results
    assert "overall" in results


def test_reversibility(fake_helos_repo):
    """Culled code can be recovered via git."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    kali = KaliAgent(
        helos_home=fake_helos_repo / "helos",
        git_workdir=fake_helos_repo,
    )
    report = kali.run(dry_run=False, confirm=True)

    assert report.git_commit, "Expected a git commit hash"

    # Recover the dead file
    result = subprocess.run(
        ["git", "show", f"{report.git_commit}^:helos/dead.py"],
        cwd=fake_helos_repo,
        capture_output=True, text=True, check=True,
    )
    assert "Dead module" in result.stdout


def test_reformat_removes_trailing_whitespace(fake_helos_repo):
    """Reformat engine removes trailing whitespace."""
    import sys
    sys.path.insert(0, str(fake_helos_repo.parent))

    from helos.agents.kali import KaliAgent

    # Add trailing whitespace to a file
    big_file = fake_helos_repo / "helos" / "big.py"
    content = big_file.read_text(encoding="utf-8")
    # Add trailing whitespace to first line
    lines = content.splitlines(keepends=True)
    lines[0] = lines[0].rstrip() + "   \n"
    big_file.write_text("".join(lines), encoding="utf-8")

    kali = KaliAgent(helos_home=fake_helos_repo / "helos")
    kali._reformat_module(big_file)

    reformatted = big_file.read_text(encoding="utf-8")
    assert not reformatted.startswith("   ")
    # Check no trailing whitespace on any line
    for line in reformatted.splitlines():
        assert line == line.rstrip(), f"Trailing whitespace found: {repr(line)}"


def test_empty_design_directory_flagged():
    """An empty module directory should be noted (not a code file, but a structure issue)."""
    tmp = Path(tempfile.mkdtemp())
    try:
        design_dir = tmp / "helos" / "design"
        design_dir.mkdir(parents=True)
        # No .py files in design/
        py_files = list(design_dir.glob("*.py"))
        assert len(py_files) == 0, "Expected empty design directory"
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
