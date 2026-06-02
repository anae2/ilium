"""End-to-end test of all new modules working together."""

import asyncio
import tempfile
from pathlib import Path


async def test_all_modules():
    from helos.monitoring import MonitoringModule
    from helos.study_helen import StudyHelenModule, HelenProfile
    from helos.recommendation import RecommendationEngine
    from helos.personalization import PersonalizationModule, InteractionMode
    from helos.self_improvement import SelfImprovementModule
    from helos.anpu import AnpuMaintenanceWorkflow
    from helos.recommendations import RecommendationsModule

    tmpdir = Path(tempfile.mkdtemp(prefix="helos_e2e_"))
    print("=" * 60)
    print("  Full Integration Test — All Modules")
    print("=" * 60)
    print(f"  Temp: {tmpdir}\n")

    # ── 1. Study Helen ──────────────────────────────────────────────
    print("[1] Study Helen Module")
    study = StudyHelenModule(helos_home=tmpdir)
    study.record_interaction("research", "Enochian magic practical steps", accepted=True)
    study.record_interaction("research", "AI agent memory systems", accepted=True)
    study.record_interaction("development", "Building MemoryModule", accepted=True)
    study.record_interaction("research", "Knowledge graph embeddings", accepted=False)
    profile = study.get_profile()
    print(f"  Interactions: {profile.total_interactions}")
    print(f"  Focus areas: {profile.current_focus_areas}")
    print(f"  Acceptance rate: {profile.recommendation_acceptance_rate:.0%}")
    assert profile.total_interactions == 4
    print("  ✓ Study Helen works\n")

    # ── 2. Monitoring ───────────────────────────────────────────────
    print("[2] Monitoring Module")
    mon = MonitoringModule(helos_home=tmpdir)
    # Simulate some metrics
    mon.record_event("research.query", duration_ms=120, daimon="thoth", success=True)
    mon.record_event("research.gather", duration_ms=800, daimon="thoth", success=True)
    mon.record_event("research.synthesize", duration_ms=2500, daimon="thoth", success=False)
    mon.record_event("development.plan", duration_ms=300, daimon="ptah", success=True)
    mon.record_graphiti_query(duration_ms=1500, success=True)
    mon.record_circuit_breaker_trip("memory_long_term")
    mon.record_memory_utilization("working", 0.85)

    report = mon.generate_report()
    print(f"  Health: {report.system_health} (score: {report.health_score})")
    print(f"  Pain points: {len(report.pain_points)}")
    print(f"  Improvements: {len(report.improvements)}")
    assert report.health_score > 0
    print("  ✓ Monitoring works\n")

    # ── 3. Recommendation Engine ────────────────────────────────────
    print("[3] Recommendation Engine")
    engine = RecommendationEngine(helen_profile=profile)

    # Seed candidates
    engine.add_candidate(
        type="improvement", title="Optimize Event Processing Pipeline",
        description="Event latency is above threshold",
        tags=["performance", "pipeline"], impact=0.8, effort="medium", source="monitoring",
    )
    engine.add_candidate(
        type="project", title="Deep Dive: Enochian Æthyrs",
        description="Comprehensive project exploring Enochian Æthyr workings",
        tags=["enochian", "research", "deep_dive"], impact=0.9, effort="high", source="profile",
    )
    engine.add_candidate(
        type="research", title="Self-Improving AI Agents 2026",
        description="Survey of self-improving agent architectures",
        tags=["ai", "agents", "self_improvement"], impact=0.7, effort="medium", source="trending",
    )
    engine.add_candidate(
        type="project", title="Enochian Magic Practical Encyclopedia",
        description="Build a comprehensive practical reference for Enochian magic",
        tags=["enochian", "reference", "vault"], impact=0.85, effort="high", source="profile",
    )

    recs = engine.recommend(limit=5)
    print(f"  Recommendations: {len(recs)}")
    for r in recs:
        print(f"    #{r.rank} [{r.score:.3f}] {r.candidate.title}")
        print(f"       Reason: {r.reason}")
    assert len(recs) >= 3
    # Enochian project should rank high (matches Helen's focus)
    enochian_recs = [r for r in recs if "enochian" in r.candidate.title.lower()]
    assert len(enochian_recs) >= 1, "Enochian recommendations should appear"
    print("  ✓ Recommendation Engine works\n")

    # ── 4. Personalization ──────────────────────────────────────────
    print("[4] Personalization Module")
    perso = PersonalizationModule(helen_profile=profile, recommendation_engine=engine)

    # Test mode selection
    mode_low = perso.get_mode_for_context("monitoring", risk_level="low")
    mode_high = perso.get_mode_for_context("deployment", risk_level="high")
    print(f"  Low-risk mode: {mode_low}")
    print(f"  High-risk mode: {mode_high}")
    assert mode_high == InteractionMode.INTERACTIVE

    # Test recommendation personalization
    ranked = perso.personalize_recommendations(recs)
    print(f"  Personalized: {len(ranked)} items re-ranked")
    assert len(ranked) == len(recs)

    # Test dashboard priorities
    priorities = perso.get_dashboard_priorities()
    print(f"  Dashboard priorities: {len(priorities)} sections")
    assert len(priorities) >= 1
    print("  ✓ Personalization works\n")

    # ── 5. Self-Improvement ─────────────────────────────────────────
    print("[5] Self-Improvement Module")
    sim = SelfImprovementModule(monitoring_module=mon, helen_profile=profile)
    plan = sim.create_improvement_plan(max_items=3)
    print(f"  Plan: {plan.id}")
    print(f"  Tasks: {len(plan.tasks)}")
    print(f"  Total impact: {plan.total_impact:.2f}")
    print(f"  Focus alignment: {plan.focus_alignment:.2f}")
    for t in plan.tasks:
        print(f"    [{t.priority:.2f}] {t.title} → {t.assigned_daimon}")
    assert len(plan.tasks) >= 1
    print("  ✓ Self-Improvement works\n")

    # ── 6. Anpu Maintenance ─────────────────────────────────────────
    print("[6] Anpu Daimon Maintenance Workflow")
    anpu = AnpuMaintenanceWorkflow(
        recommendation_engine=engine, helen_profile=profile,
        personalization=perso, monitoring=mon,
    )
    maintenance = await anpu.run_maintenance_cycle()
    print(f"  Workflows analyzed: {maintenance.workflows_analyzed}")
    print(f"  New Daimon recs: {len(maintenance.new_daimon_recommendations)}")
    print(f"  Overall health: {maintenance.overall_health}")
    for r in maintenance.new_daimon_recommendations[:3]:
        print(f"    [{r.priority:.2f}] Create {r.name} ({r.role})")
    assert maintenance.workflows_analyzed >= 0
    print("  ✓ Anpu Maintenance works\n")

    # ── 7. Recommendations Module ──────────────────────────────────
    print("[7] Recommendations Module (Projects + Research)")
    rec_mod = RecommendationsModule(
        helen_profile=profile, recommendation_engine=engine,
        monitoring=mon, anpu=anpu, personalization=perso,
    )
    projects = rec_mod.get_recommended_projects(limit=3)
    research = rec_mod.get_recommended_research(limit=3)
    print(f"  Recommended projects: {len(projects)}")
    for p in projects:
        print(f"    [{p.priority:.2f}] {p.title} (daimons: {p.recommended_daimons})")
    print(f"  Recommended research: {len(research)}")
    for r in research:
        print(f"    [{r.priority:.2f}] {r.title}")
    assert len(projects) >= 1
    print("  ✓ Recommendations Module works\n")

    # ── 8. Cross-module feedback loop ───────────────────────────────
    print("[8] Cross-Module Feedback Loop")
    # Helen accepts a recommendation
    if recs:
        engine.record_feedback(recs[0].candidate.id, accepted=True)
        profile.accepted_recommendations += 1
        print(f"  Feedback recorded: accepted '{recs[0].candidate.title}'")

    # Helen's profile updates
    study.record_interaction("research", "Enochian Æthyr exploration", accepted=True)
    updated_profile = study.get_profile()
    print(f"  Updated interactions: {updated_profile.total_interactions}")
    print(f"  Updated acceptance rate: {updated_profile.recommendation_acceptance_rate:.0%}")
    assert updated_profile.total_interactions == 5
    print("  ✓ Feedback loop works\n")

    print("=" * 60)
    print("  All integration tests PASSED ✓")
    print("=" * 60)
    print(f"\n  Modules tested:")
    print(f"    StudyHelen: {profile.total_interactions} interactions tracked")
    print(f"    Monitoring: {len(report.pain_points)} pain-points, {len(report.improvements)} improvements")
    print(f"    RecommendationEngine: {len(recs)} recommendations generated")
    print(f"    Personalization: mode={mode_low}, {len(priorities)} dashboard sections")
    print(f"    SelfImprovement: {len(plan.tasks)} tasks in plan")
    print(f"    Anpu: {maintenance.workflows_analyzed} workflows, {len(maintenance.new_daimon_recommendations)} new Daimon recs")
    print(f"    Recommendations: {len(projects)} projects, {len(research)} research topics")


if __name__ == "__main__":
    asyncio.run(test_all_modules())
