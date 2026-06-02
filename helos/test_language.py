"""Comprehensive test of the Language Module."""

import asyncio


async def test_language_module():
    from helos.language import LanguageModule, VoiceProfile

    lang = LanguageModule()
    print("=" * 60)
    print("  Language Module — Comprehensive Test")
    print("=" * 60)

    # ── 1. Voice Profiles ────────────────────────────────────────────
    print("\n[1] Built-in Voice Profiles")
    for name in ["thoth", "ptah", "seshat", "maat", "anpu"]:
        v = lang.get_voice(name)
        print(f"  {name:10s} | tone: {', '.join(v.tone[:3])} | style: {v.sentence_style}")
        sig = lang.signature_phrase(name)
        print(f"             | signature: {sig[:60]}")
    print("  ✓ Voices loaded")

    # 2. Style Thoth ──────────────────────────────────────────────────
    print("\n[2] Style Thoth — Helen Dialogue")
    raw = "The research findings indicate a strong correlation between the Great Table's structure and the practitioners' reported experiences. This is really very interesting and basically confirms our hypothesis."
    styled = lang.style(raw, "thoth", "helen_dialogue")
    print(f"  Raw:      {raw[:80]}...")
    print(f"  Styled:   {styled[:100]}...")
    assert "basically" not in styled
    print("  ✓ Thoth style applied")

    # 3. Style Ptah ───────────────────────────────────────────────────
    print("\n[3] Style Ptah — Helen Dialogue")
    styled = lang.style("We need to build a new module for language processing.", "ptah", "helen_dialogue")
    print(f"  Styled: {styled[:100]}...")
    print("  ✓ Ptah style applied")

    # 4. Style Seshat ─────────────────────────────────────────────────
    print("\n[4] Style Seshat — Report")
    styled = lang.style("The system is healthy. All components are operating within normal parameters.", "seshat", "helen_dialogue")
    print(f"  Styled: {styled[:100]}...")
    print("  ✓ Seshat style applied")

    # 5. Style Maat ───────────────────────────────────────────────────
    print("\n[5] Style Maat — Helen Dialogue")
    styled = lang.style("The system architecture needs rebalancing. The monitoring module and self-improvement module should be integrated.", "maat", "helen_dialogue")
    print(f"  Styled: {styled[:120]}...")
    print("  ✓ Maat style applied")

    # 6. Inner Monologue ──────────────────────────────────────────────
    print("\n[6] Inner Monologue")
    for daimon in ["thoth", "ptah", "seshat"]:
        thought = lang.inner_monologue(daimon, {"task": "research"})
        print(f"  {daimon:10s}: {thought[:80]}...")
    print("  ✓ Inner monologue generated")

    # 7. Daimon Dialogue ──────────────────────────────────────────────
    print("\n[7] Daimon-to-Daimon Dialogue")
    msg = lang.daimon_dialogue("thoth", "ptah", "I have found three relevant sources for the research query.")
    print(f"  {msg}")
    msg2 = lang.daimon_dialogue("maat", "anpu", "The system coherence has decreased. Rebalancing recommended.")
    print(f"  {msg2}")
    print("  ✓ Daimon dialogue formatted")

    # 8. Helen Dialogue ───────────────────────────────────────────────
    print("\n[8] Daimon-to-Helen Dialogue")
    msg = lang.helen_dialogue("thoth", "I have completed the research on Enochian magic. The findings are comprehensive.")
    print(f"  {msg[:120]}...")
    print("  ✓ Helen dialogue styled")

    # 9. Prompt Optimization ──────────────────────────────────────────
    print("\n[9] Prompt Optimization")
    optimized = lang.optimize_prompt("research", "Find information about Enochian Aethyrs",
                                      {"depth": "deep", "domains": "esoteric"})
    print(f"  Optimized prompt (first 200 chars):")
    print(f"  {optimized[:200]}...")
    assert "Research Question:" in optimized
    print("  ✓ Prompt optimized")

    # 10. Agentic Writing ─────────────────────────────────────────────
    print("\n[10] Agentic Writing")
    agentic = lang.write_agentic("Research Enochian Aethyrs", "thoth",
                                  {"sources": "Dee diaries, modern guides"})
    print(f"  Agentic (first 150 chars):")
    print(f"  {agentic[:150]}...")
    assert "AGENTIC TASK" in agentic
    print("  ✓ Agentic writing generated")

    # 11. Prompt Quality Scoring ──────────────────────────────────────
    print("\n[11] Prompt Quality Scoring")
    good_prompt = """Task: Research Enochian magic
Context: Building knowledge graph for esoteric research
Output: Structured report with citations
Constraints: No fabrication, cite all sources
Success Criteria: 10+ sources, all claims sourced"""
    score = lang.score_prompt(good_prompt)
    print(f"  Score: {score['score']:.1f}")
    print(f"  Checks: {score['checks']}")
    assert score["score"] >= 0.6
    print("  ✓ Prompt quality scored")

    # 12. Translation ─────────────────────────────────────────────────
    print("\n[12] Translation")
    translated = lang.translate("The knowledge of truth is the light of wisdom", "la")
    print(f"  Latin: {translated}")
    assert "scientia" in translated.lower() or "veritas" in translated.lower()

    detected = lang.detect_language("The quick brown fox")
    assert detected == "en"
    print(f"  Language detection: {detected}")
    print(f"  Supported: {lang.translation.get_supported_languages()}")
    print("  ✓ Translation works")

    # 13. Report Writing ──────────────────────────────────────────────
    print("\n[13] Report Writing")
    report_data = {
        "title": "Enochian Magic: A Comprehensive Overview",
        "summary": "This report synthesizes research on the Enochian magical system.",
        "findings": [
            {"title": "Historical Origins", "content": "Developed by John Dee and Edward Kelley in the late 16th century.",
             "source": "Harkness (1999)"},
            {"title": "The Great Table", "content": "A complex grid divided into four elemental quadrants.",
             "source": "Sloane MS 3188"},
            {"title": "The Thirty Aethyrs", "content": "Hierarchical spiritual realms from TEX to LIL.",
             "source": "Crowley, Vision and the Voice"},
        ],
        "key_facts": ["Developed 1581-1587", "Uses Enochian language", "30 Aethyrs", "4 Watchtowers"],
        "sources": ["Harkness (1999)", "Crowley (1911)", "Laycock (1994)"],
        "next_steps": ["Deep dive into individual Aethyrs", "Compare with Golden Dawn adaptations"],
    }

    for fmt in ["academic", "wiki", "brief"]:
        report = lang.write_report(report_data, format=fmt)
        wc = lang.word_count(report)
        print(f"  {fmt:10s} | {wc} words | first line: {report.split(chr(10))[0][:60]}")
    print("  ✓ Report writing works")

    # 14. Word Processing ─────────────────────────────────────────────
    print("\n[14] Word Processing")
    long_text = """
    Enochian magic is a system of ceremonial magic developed by John Dee and Edward Kelley 
    in the late 16th century. The system was revealed through scrying sessions and recorded 
    in Dee's diaries. It consists of several interconnected components including the Enochian 
    language, the Great Table, the Thirty Aethyrs, and the Angelical Keys. The system can be 
    practiced progressively starting with Foundation work, then Heptarchic work, Watchtower 
    work, and finally Aethyr exploration. Safety considerations include the use of banishing 
    rituals and maintaining a detailed diary.
    """
    summary = lang.summarize(long_text, max_sentences=2)
    print(f"  Summary: {summary[:120]}...")

    terms = lang.extract_key_terms(long_text, limit=8)
    print(f"  Key terms: {terms}")

    wc = lang.word_count(long_text)
    print(f"  Word count: {wc}")

    readability = lang.readability(long_text)
    print(f"  Readability: {readability:.2f}")
    assert len(terms) >= 5
    print("  ✓ Word processing works")

    # 15. Voice Comparison ────────────────────────────────────────────
    print("\n[15] Voice Comparison")
    comparison = lang.compare_voices("thoth", "ptah")
    print(f"  Thoth vs Ptah:")
    print(f"    Tone overlap: {comparison['tone_overlap']}")
    print(f"    Complementary: {comparison['complementary']}")
    assert isinstance(comparison["complementary"], bool)
    print("  ✓ Voice comparison works")

    # 16. Custom Voice Registration ───────────────────────────────────
    print("\n[16] Custom Voice Registration")
    custom_voice = VoiceProfile(
        name="khepri",
        description="Dawn-bringer. Speaks of renewal and transformation.",
        tone=["poetic", "warm", "mysterious"],
        sentence_style="flowing",
        uses_metaphor=True,
        preferred_words=["dawn", "renew", "transform", "illuminate", "awaken"],
        avoided_words=["destroy", "end", "final", "death"],
        signature_phrases=["As the dawn breaks...", "From the ashes of the old..."],
        opening_patterns=["Let us begin anew...", "In the first light..."],
        closing_patterns=["The sun rises.", "Dawn breaks."],
    )
    lang.register_voice(custom_voice)
    v = lang.get_voice("khepri")
    assert v.name == "khepri"
    styled = lang.style("The system has been updated with new capabilities.", "khepri", "helen_dialogue")
    print(f"  Custom voice 'khepri' registered and working")
    print(f"  Styled: {styled[:100]}...")
    print("  ✓ Custom voice registration works")

    # 17. Health Check ────────────────────────────────────────────────
    print("\n[17] Health Check")
    health = lang.health()
    print(f"  Voices: {len(health['voices'])}")
    print(f"  Languages: {len(health['languages'])}")
    print(f"  Report formats: {len(health['report_formats'])}")
    print("  ✓ Health check complete")

    print(f"\n{'=' * 60}")
    print("  All Language Module tests PASSED ✓")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    asyncio.run(test_language_module())
