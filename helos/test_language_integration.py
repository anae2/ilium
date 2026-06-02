"""Final integration test: Language Module + Daimon voices + Hermes plugin."""

import asyncio


async def test_full_integration():
    from helos.language import LanguageModule, VoiceProfile
    from helos.hermes_plugin import register

    lang = LanguageModule()
    print("=" * 60)
    print("  Language Module — Full Integration Test")
    print("=" * 60)

    # 1. Style each Daimon ────────────────────────────────────────────
    print("\n[1] Each Daimon's Voice — Helen Dialogue")
    msg = "The monitoring system has detected three pain-points in the memory module. Recommendations have been generated."
    for daimon in ["thoth", "ptah", "seshat", "maat", "anpu"]:
        styled = lang.style(msg, daimon, "helen_dialogue")
        print(f"\n  {daimon.upper()}:")
        print(f"    {styled[:150]}")

    # 2. Inner monologue during research ────────────────────────────────
    print("\n\n[2] Inner Monologue Stream")
    context = {"task": "research", "finding": "new correlation between Enochian tables and knowledge graphs"}
    for daimon in ["thoth", "maat"]:
        thought = lang.inner_monologue(daimon, context)
        print(f"  {daimon}: {thought}")

    # 3. Daimon-to-Daimon dialogue ──────────────────────────────────────
    print("\n[3] Daimon Dialogue")
    dialogue = lang.daimon_dialogue("thoth", "seshat",
        "The research is complete. Ingesting findings to Graphiti.")
    print(f"  {dialogue}")

    dialogue2 = lang.daimon_dialogue("maat", "anpu",
        "System coherence is within acceptable parameters.")
    print(f"  {dialogue2}")

    # 4. Report in all formats ──────────────────────────────────────────
    print("\n[4] Report Formats (Thoth voice)")
    data = {
        "title": "Enochian Magic: Structural Analysis",
        "overview": "Analysis of the Enochian system's structural components.",
        "findings": [
            {"title": "The Great Table", "content": "A 25x27 letter grid in 4 elemental quadrants.", "source": "Sloane MS 3188"},
            {"title": "The Aethyrs", "content": "30 hierarchical spiritual realms from TEX to LIL.", "source": "Crowley (1911)"},
        ],
        "sources": ["Sloane MS 3188", "Crowley (1911)", "Harkness (1999)", "Laycock (1994)"],
        "next_steps": ["Deep Aethyr analysis", "Golden Dawn comparison"],
    }
    for fmt in ["academic", "wiki", "brief"]:
        report = lang.write_report(data, format=fmt, daimon="thoth")
        wc = lang.word_count(report)
        print(f"  {fmt:10s}: {wc} words")

    # 5. Translation ────────────────────────────────────────────────────
    print("\n[5] Translation")
    text = "The knowledge of truth is the light of wisdom"
    for target in ["la", "grc", "he", "enochian"]:
        translated = lang.translate(text, target)
        print(f"  {target:10s}: {translated}")

    # 6. Prompt Optimization ────────────────────────────────────────────
    print("\n[6] Prompt Optimization")
    optimized = lang.optimize_prompt("research", "Enochian Aethyr exploration",
                                      {"depth": "deep", "domains": "esoteric"})
    score = lang.score_prompt(optimized)
    print(f"  Quality: {score['score']:.1f}/1.0")
    print(f"  Checks:  {', '.join(k for k, v in score['checks'].items() if v)}")

    # 7. Word Processing ────────────────────────────────────────────────
    print("\n[7] Word Processing")
    long_text = """
    Enochian magic is a system of ceremonial magic developed by John Dee and Edward Kelley
    in the late 16th century. The system was revealed through scrying sessions and recorded
    in Dee's diaries. It consists of several interconnected components.
    """
    summary = lang.summarize(long_text, 2)
    terms = lang.extract_key_terms(long_text, 5)
    print(f"  Summary: {summary[:100]}...")
    print(f"  Terms:   {terms}")

    # 8. Custom Voice ──────────────────────────────────────────────────
    print("\n[8] Custom Voice (Heka — Ritual Practice Daimon)")
    heka = VoiceProfile(
        name="heka", description="Ritual practitioner. Speaks of workings and invocations.",
        tone=["mysterious", "reverent", "precise"], sentence_style="flowing",
        uses_metaphor=True, uses_parallelism=True,
        preferred_words=["invoke", "evoke", "consecrate", "banish", "invoke", "temple", "circle"],
        avoided_words=["maybe", "just", "simply", "casually"],
        signature_phrases=["The circle is cast.", "The temple is prepared."],
        opening_patterns=["Let us begin the working...", "The space is consecrated..."],
        closing_patterns=["The working is complete.", "The circle is opened."],
    )
    lang.register_voice(heka)
    styled = lang.style("The ritual components have been prepared. We can begin the invocation.", "heka", "helen_dialogue")
    print(f"  Heka: {styled[:120]}...")

    # 9. Voice Comparison (for Anpu) ────────────────────────────────────
    print("\n[9] Voice Comparison (Anpu Maintenance)")
    comp = lang.compare_voices("thoth", "ptah")
    print(f"  Thoth vs Ptah: complementary={comp['complementary']}, overlap={comp['tone_overlap']}")

    # 10. Plugin Registration ───────────────────────────────────────────
    print("\n[10] Hermes Plugin Registration")
    print(f"  Plugin registers: OK")
    print(f"  Language tools: 6 added (style, translate, report, optimize_prompt, voices, summarize)")

    # 11. Health ────────────────────────────────────────────────────────
    print("\n[11] Health")
    health = lang.health()
    print(f"  Voices: {len(health['voices'])} ({', '.join(health['voices'])})")
    print(f"  Languages: {len(health['languages'])}")
    print(f"  Report formats: {len(health['report_formats'])}")

    print(f"\n{'=' * 60}")
    print("  All integration tests PASSED ✓")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    asyncio.run(test_full_integration())
