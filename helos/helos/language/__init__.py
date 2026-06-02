"""
Language Module — Thoth's complete language, writing, and word processing engine.

Usage:
    from helos.language import LanguageModule
    lang = LanguageModule()
    styled = lang.style("Some text", daimon="thoth", mode="helen_dialogue")
    monologue = lang.inner_monologue("thoth", {"task": "research"})
    optimized = lang.optimize_prompt("research", "Find info about X")
    report = lang.write_report({"title": "...", "findings": [...]}, format="academic")
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger("helos.language")

# ── Enums ────────────────────────────────────────────────────────────────────

class DialogueMode(Enum):
    INNER_MONOLOGUE = "inner_monologue"
    DAIMON_DIALOGUE = "daimon_dialogue"
    HELEN_DIALOGUE = "helen_dialogue"
    REPORT_WRITING = "report_writing"
    CREATIVE_WRITING = "creative_writing"
    PROMPT_ENGINEERING = "prompt_engineering"


class Tone(Enum):
    FORMAL = "formal"; CASUAL = "casual"; SCHOLARLY = "scholarly"
    POETIC = "poetic"; PROSAIC = "prosaic"; WARM = "warm"
    DISTANT = "distant"; ELOQUENT = "eloquent"; TERSE = "terse"
    MYSTERIOUS = "mysterious"; PRECISE = "precise"


class SentenceStyle(Enum):
    SHORT = "short"; MEDIUM = "medium"; LONG = "long"
    VARIED = "varied"; FRAGMENTED = "fragmented"; FLOWING = "flowing"


# ── Voice Profile ───────────────────────────────────────────────────────────

@dataclass
class VoiceProfile:
    name: str
    description: str = ""
    tone: list[str] = field(default_factory=list)
    sentence_style: str = "varied"
    vocabulary_level: str = "standard"
    uses_metaphor: bool = False
    uses_alliteration: bool = False
    uses_parallelism: bool = False
    uses_rhetorical_questions: bool = False
    uses_imperatives: bool = False
    uses_first_person: bool = True
    uses_contractions: bool = False
    preferred_words: list[str] = field(default_factory=list)
    avoided_words: list[str] = field(default_factory=list)
    signature_phrases: list[str] = field(default_factory=list)
    opening_patterns: list[str] = field(default_factory=list)
    closing_patterns: list[str] = field(default_factory=list)
    max_sentence_length: int = 40
    avoid_jargon: bool = False
    avoid_filler: bool = True
    avoid_hedging: bool = True
    prefer_active_voice: bool = True
    uses_bullet_points: bool = True
    uses_headers: bool = True
    uses_blockquotes: bool = False
    uses_emphasis: bool = True

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


# ── Built-in Daimon Voices ─────────────────────────────────────────────────

DAIMON_VOICES: dict[str, VoiceProfile] = {
    "thoth": VoiceProfile(
        name="thoth",
        description="Precise and scholarly. Cites sources. Never fabricates. Graphiti is the vault of truth.",
        tone=["scholarly", "precise", "eloquent"],
        sentence_style="varied",
        vocabulary_level="elevated",
        uses_metaphor=True, uses_parallelism=True,
        uses_first_person=True, uses_contractions=False,
        preferred_words=["thus", "therefore", "indeed", "furthermore", "moreover",
                         "evidence suggests", "analysis reveals", "findings indicate"],
        avoided_words=["maybe", "kind of", "sort of", "I think", "probably",
                        "stuff", "things", "just", "really", "very", "basically", "actually"],
        signature_phrases=[
            "The evidence points to...", "Upon closer examination...",
            "The sources converge on...", "This finding resonates with...",
        ],
        opening_patterns=["Let us consider...", "The inquiry begins with...", "Drawing from the sources..."],
        closing_patterns=["The record is preserved.", "Thus the knowledge is woven.", "The graph holds this truth."],
        avoid_filler=True, avoid_hedging=True, prefer_active_voice=True,
        uses_blockquotes=True,
    ),
    "ptah": VoiceProfile(
        name="ptah",
        description="Direct and builder-minded. Speaks in terms of creation and craft.",
        tone=["prosaic", "warm", "precise"],
        sentence_style="medium",
        vocabulary_level="standard",
        uses_metaphor=True, uses_imperatives=True,
        uses_first_person=True, uses_contractions=True,
        preferred_words=["build", "craft", "forge", "shape", "construct",
                         "foundation", "structure", "framework", "architecture"],
        avoided_words=["perhaps", "might", "possibly", "I guess", "hopefully"],
        signature_phrases=["Let us build.", "The foundation is laid.", "This is well-crafted."],
        opening_patterns=["Here is what we need to build...", "The blueprint is clear...", "Let me shape this..."],
        closing_patterns=["It is built.", "The craft is sound.", "What was shaped, endures."],
        avoid_filler=True, avoid_hedging=True, prefer_active_voice=True,
    ),
    "seshat": VoiceProfile(
        name="seshat",
        description="Measured and observant. Reports in metrics. 'The system is...'",
        tone=["formal", "precise", "distant"],
        sentence_style="short",
        vocabulary_level="standard",
        uses_metaphor=False, uses_first_person=False, uses_contractions=False,
        preferred_words=["status", "metric", "measure", "observe", "report",
                         "system", "component", "threshold", "baseline"],
        avoided_words=["I feel", "I think", "maybe", "hopefully", "great", "awesome"],
        signature_phrases=[
            "The system is {status}.", "Metrics indicate...",
            "Observation: {component} at {value}.", "Threshold assessment: {status}.",
        ],
        opening_patterns=["Status report:", "System metrics:", "Observations:"],
        closing_patterns=["Monitoring continues.", "All measurements recorded.", "The ledger is updated."],
        avoid_filler=True, avoid_hedging=True, prefer_active_voice=True,
    ),
    "maat": VoiceProfile(
        name="maat",
        description="Calm and measured. Speaks in principles and balances. 'The feather weighs...'",
        tone=["poetic", "formal", "warm"],
        sentence_style="flowing",
        vocabulary_level="elevated",
        uses_metaphor=True, uses_parallelism=True, uses_rhetorical_questions=True,
        uses_first_person=True, uses_contractions=False,
        preferred_words=["balance", "harmony", "truth", "justice", "measure",
                         "weigh", "align", "principle", "foundation"],
        avoided_words=["urgent", "critical", "broken", "failed", "error", "bug"],
        signature_phrases=["The feather weighs...", "In balance, we find...", "The principle holds that..."],
        opening_patterns=["Let us weigh this matter...", "The balance shifts...", "In the light of principle..."],
        closing_patterns=["The scales are balanced.", "Truth endures.", "Harmony is restored."],
        avoid_filler=True, avoid_hedging=True, uses_blockquotes=True,
    ),
    "anpu": VoiceProfile(
        name="anpu",
        description="Contemplative and guiding. Speaks of paths and transitions.",
        tone=["mysterious", "warm", "eloquent"],
        sentence_style="varied",
        vocabulary_level="elevated",
        uses_metaphor=True, uses_parallelism=True,
        uses_first_person=True, uses_contractions=False,
        preferred_words=["path", "journey", "transition", "guide", "threshold",
                         "gate", "passage", "transform", "become"],
        avoided_words=["error", "failure", "broken", "stuck", "impossible"],
        signature_phrases=["The path forward...", "At the threshold...", "What was scattered, gathers."],
        opening_patterns=["Let us walk this path...", "The gates open to...", "In the space between..."],
        closing_patterns=["The passage is clear.", "What transforms, endures.", "The path unwinds."],
        avoid_filler=True, avoid_hedging=True, uses_blockquotes=True,
    ),
}


# ── Style Engine ────────────────────────────────────────────────────────────

class StyleEngine:
    """Applies voice profiles to text — the core transformation engine."""

    def __init__(self):
        self._voices: dict[str, VoiceProfile] = {}
        self._voices.update(DAIMON_VOICES)

    def register_voice(self, profile: VoiceProfile) -> None:
        self._voices[profile.name.lower()] = profile

    def get_voice(self, name: str) -> VoiceProfile:
        voice = self._voices.get(name.lower())
        if not voice:
            logger.warning(f"Unknown voice '{name}', using default")
            return VoiceProfile(name=name, description=f"Default voice for {name}")
        return voice

    def style(self, text: str, daimon: str, mode: str = "helen_dialogue",
              context: dict | None = None) -> str:
        """Apply a Daimon's voice profile to text."""
        voice = self.get_voice(daimon)
        ctx = context or {}
        result = text
        if voice.avoid_filler:
            result = self._remove_filler(result)
        if voice.avoid_hedging:
            result = self._remove_hedging(result)
        result = self._replace_vocabulary(result, voice)
        result = self._adjust_sentences(result, voice)
        result = self._apply_mode(result, mode, voice, ctx)
        return result

    def _remove_filler(self, text: str) -> str:
        patterns = [
            r"\b(um|uh|er|ah)\b", r"\b(you know|like,|I mean,)\b",
            r"\b(basically|actually|literally|honestly|obviously)\b",
            r"\b(just|really|very|quite|rather|simply)\b(?=\s+\w)",
        ]
        for p in patterns:
            text = re.sub(p, "", text, flags=re.IGNORECASE)
        return re.sub(r"  +", " ", text).strip()

    def _remove_hedging(self, text: str) -> str:
        hedging = [
            r"\bperhaps\b", r"\bmaybe\b", r"\bI think\b", r"\bI believe\b",
            r"\bit seems\b", r"\bappears to\b", r"\bcould possibly\b",
            r"\bsort of\b", r"\bkind of\b", r"\bin a way\b", r"\bto some extent\b",
            r"\bit could be argued\b",
        ]
        for h in hedging:
            text = re.sub(h, "", text, flags=re.IGNORECASE)
        return re.sub(r"  +", " ", text).strip()

    def _replace_vocabulary(self, text: str, voice: VoiceProfile) -> str:
        for word in voice.avoided_words:
            pattern = re.compile(r"\b" + re.escape(word) + r"\b", re.IGNORECASE)
            text = pattern.sub("", text)
        return re.sub(r"  +", " ", text).strip()

    def _adjust_sentences(self, text: str, voice: VoiceProfile) -> str:
        sentences = re.split(r'(?<=[.!?])\s+', text)
        adjusted = []
        for sent in sentences:
            words = sent.split()
            if not words:
                continue
            if voice.sentence_style == "short" and len(words) > 10:
                sent = " ".join(words[:8]) + "."
            if len(words) > voice.max_sentence_length:
                sent = " ".join(words[:voice.max_sentence_length]) + "..."
            adjusted.append(sent)
        return " ".join(adjusted)

    def _apply_mode(self, text: str, mode: str, voice: VoiceProfile, ctx: dict) -> str:
        if mode == "inner_monologue":
            if voice.uses_first_person and not text.startswith(("I ", "My ", "The ", "Perhaps", "What")):
                text = f"I observe: {text}"
        elif mode == "daimon_dialogue":
            target = ctx.get("target_daimon", "")
            if target:
                text = f"[{voice.name} → {target}] {text}"
        elif mode == "helen_dialogue":
            import random
            if voice.opening_patterns and random.random() < 0.3:
                opening = random.choice(voice.opening_patterns)
                text = f"{opening} {text}"
            if voice.closing_patterns and len(text.split()) > 20 and random.random() < 0.4:
                closing = random.choice(voice.closing_patterns)
                text = f"{text}\n\n— {closing}"
        elif mode == "report_writing":
            if voice.uses_headers and not text.startswith("#"):
                title = ctx.get("title", "Report")
                text = f"## {title}\n\n{text}"
            if voice.uses_bullet_points:
                text = re.sub(r'(\w+),\s+(\w+),\s+and\s+(\w+)', r'- \1\n- \2\n- \3', text)
        return text

    def generate_signature_phrase(self, daimon: str, ctx: dict | None = None) -> str:
        voice = self.get_voice(daimon)
        if voice.signature_phrases:
            import random
            phrase = random.choice(voice.signature_phrases)
            if ctx:
                try:
                    phrase = phrase.format(**ctx)
                except (KeyError, IndexError):
                    pass
            return phrase
        return ""

    def compare_voices(self, a: str, b: str) -> dict:
        va, vb = self.get_voice(a), self.get_voice(b)
        return {
            "tone_overlap": list(set(va.tone) & set(vb.tone)),
            "tone_unique_a": list(set(va.tone) - set(vb.tone)),
            "tone_unique_b": list(set(vb.tone) - set(va.tone)),
            "complementary": len(set(va.tone) & set(vb.tone)) < 2,
        }


# ── Prompt Optimizer ────────────────────────────────────────────────────────

class PromptOptimizer:
    """
    Prompt engineering and agentic writing optimization.

    Optimizes prompts for:
    - clarity: unambiguous instructions
    - specificity: concrete outputs expected
    - context: relevant background included
    - constraints: what to avoid specified
    - format: output structure defined

    Also generates agentic writing: text designed to be processed by
    AI agents rather than humans (structured, parseable, explicit).
    """

    # Prompt templates by task type
    TEMPLATES = {
        "research": {
            "structure": [
                "Research Question: {question}",
                "Depth: {depth}",
                "Domains: {domains}",
                "Output Format: {output_format}",
                "Requirements:",
                "- Cite all sources",
                "- Distinguish facts from interpretations",
                "- Include provenance for each claim",
                "Constraints:",
                "- No fabrication",
                "- No hedging without evidence",
            ],
            "output_format": "structured_report",
        },
        "development": {
            "structure": [
                "Task: {task}",
                "Language: {language}",
                "Context: {context}",
                "Acceptance Criteria:",
                "- {criteria}",
                "Constraints:",
                "- Follow existing code style",
                "- Add tests for new functionality",
                "- Document public APIs",
            ],
            "output_format": "code_with_tests",
        },
        "analysis": {
            "structure": [
                "Subject: {subject}",
                "Analysis Type: {analysis_type}",
                "Data Sources: {sources}",
                "Output: Key findings with evidence ratings",
            ],
            "output_format": "analysis_report",
        },
        "synthesis": {
            "structure": [
                "Sources: {sources}",
                "Synthesis Goal: {goal}",
                "Audience: {audience}",
                "Format: {format}",
            ],
            "output_format": "unified_document",
        },
    }

    def optimize(self, task_type: str, query: str,
                 context: dict | None = None) -> str:
        """
        Optimize a natural language query into a structured prompt.

        Args:
            task_type: research, development, analysis, synthesis
            query: the raw query
            context: additional context fields

        Returns:
            Optimized prompt string
        """
        ctx = context or {}
        ctx.setdefault("question", query)
        ctx.setdefault("task", query)
        ctx.setdefault("subject", query)
        ctx.setdefault("depth", "deep")
        ctx.setdefault("domains", "general")
        ctx.setdefault("language", "python")
        ctx.setdefault("context", "Helos/Ilium system")
        ctx.setdefault("criteria", "Code compiles and tests pass")
        ctx.setdefault("analysis_type", "comprehensive")
        ctx.setdefault("sources", "provided documents")
        ctx.setdefault("goal", "unified understanding")
        ctx.setdefault("audience", "Helen")
        ctx.setdefault("format", "wiki-style markdown")
        ctx.setdefault("output_format", "structured_report")

        template = self.TEMPLATES.get(task_type, self.TEMPLATES["research"])
        lines = []

        for item in template["structure"]:
            try:
                lines.append(item.format(**ctx))
            except KeyError:
                lines.append(item)

        return "\n".join(lines)

    def score_prompt_quality(self, prompt: str) -> dict:
        """Score a prompt on quality dimensions."""
        score = 0.0
        checks = {}

        # Has clear instruction
        has_instruction = any(
            w in prompt.lower()
            for w in ["task:", "instruction:", "goal:", "objective:"]
        )
        checks["has_instruction"] = has_instruction
        if has_instruction:
            score += 0.2

        # Has context
        has_context = any(
            w in prompt.lower()
            for w in ["context:", "background:", "given:"]
        )
        checks["has_context"] = has_context
        if has_context:
            score += 0.2

        # Has output format
        has_format = any(
            w in prompt.lower()
            for w in ["format:", "output:", "respond in", "return:"]
        )
        checks["has_output_format"] = has_format
        if has_format:
            score += 0.2

        # Has constraints
        has_constraints = any(
            w in prompt.lower()
            for w in ["constraint:", "avoid:", "don't:", "never:", "must not:"]
        )
        checks["has_constraints"] = has_constraints
        if has_constraints:
            score += 0.2

        # Has success criteria
        has_criteria = any(
            w in prompt.lower()
            for w in ["success", "criteria", "acceptable:", "complete when:"]
        )
        checks["has_success_criteria"] = has_criteria
        if has_criteria:
            score += 0.2

        return {"score": round(score, 2), "checks": checks, "total": len(checks)}


# ── Translation Engine ─────────────────────────────────────────────────────

class TranslationEngine:
    """
    Language translation support.

    Provides:
    - Language detection
    - Translation between supported languages
    - Style-preserving translation (maintains voice across languages)
    - Esoteric/arcane language support (Enochian, Latin, Greek, Hebrew)

    Note: This is a rule-based + dictionary engine for offline use.
    For production translation, integrate with an LLM API.
    """

    SUPPORTED_LANGUAGES = ["en", "la", "grc", "he", "enochian"]

    # Common academic/esoteric terms
    DICTIONARY = {
        "en->la": {
            "knowledge": "scientia", "truth": "veritas", "light": "lux",
            "darkness": "tenebrae", "wisdom": "sapientia", "power": "potentia",
            "spirit": "spiritus", "soul": "anima", "body": "corpus",
            "mind": "mens", "heart": "cor", "earth": "terra", "water": "aqua",
            "fire": "ignis", "air": "aer", "table": "tabula", "key": "clavis",
            "gate": "porta", "path": "via", "angel": "angelus", "tablet": "tabula",
            "great": "magna", "thirty": "triginta", "first": "prima",
        },
        "en->grc": {
            "knowledge": "gnosis", "truth": "aletheia", "light": "phos",
            "wisdom": "sophia", "spirit": "pneuma", "soul": "psyche",
            "logos": "logos", "archon": "archon", "aethyr": "aithyr",
        },
        "en->he": {
            "god": "Elohim", "light": "Or", "spirit": "Ruach",
            "wisdom": "Chokmah", "understanding": "Binah",
            "king": "Melech", "prince": "Nasi", "angel": "Malakh",
        },
        "en->enochian": {
            "god": "Ol", "light": "bataiva", "truth": "zion",
            "spirit": "miketh", "earth": "micalzo", "fire": "baltan",
            "water": "dodsih", "air": "la", "table": "kek",
        },
    }

    def translate(self, text: str, target: str, source: str = "en",
                  preserve_voice: bool = True) -> str:
        """
        Translate text to target language.

        Args:
            text: source text
            target: target language code (en, la, grc, he, enochian)
            source: source language code
            preserve_voice: if True, attempts to maintain style

        Returns:
            Translated text
        """
        if target == source:
            return text

        if target not in self.SUPPORTED_LANGUAGES:
            return f"[Translation to '{target}' not supported] {text}"

        dict_key = f"{source}->{target}"
        dictionary = self.DICTIONARY.get(dict_key, {})

        # Word-by-word translation
        words = text.split()
        translated = []
        for word in words:
            clean = re.sub(r'[^\w]', '', word).lower()
            if clean in dictionary:
                translated_word = dictionary[clean]
                # Preserve capitalization
                if word[0].isupper():
                    translated_word = translated_word.capitalize()
                # Preserve punctuation
                punct = word[len(clean):] if len(word) > len(clean) else ""
                translated.append(translated_word + punct)
            else:
                translated.append(word)

        result = " ".join(translated)

        if preserve_voice:
            result = self._preserve_voice_markers(result, text)

        return result

    def _preserve_voice_markers(self, translated: str, original: str) -> str:
        """Preserve formatting markers across translation."""
        # Preserve markdown formatting
        if original.startswith("#"):
            translated = original[:original.index(" ")] + " " + translated
        return translated

    def detect_language(self, text: str) -> str:
        """Simple language detection based on character patterns."""
        # Check for Greek
        if re.search(r'[\u0370-\u03FF\u1F00-\u1FFF]', text):
            return "grc"
        # Check for Hebrew
        if re.search(r'[\u0590-\u05FF]', text):
            return "he"
        # Check for Enochian-like patterns (unique characters/words)
        enochian_markers = ["ol", "zodon", "bataiva", "micalzo", "kek", "la"]
        if any(m in text.lower().split() for m in enochian_markers):
            return "enochian"
        return "en"

    def get_supported_languages(self) -> list[str]:
        return list(self.SUPPORTED_LANGUAGES)


# ── Report Writer ────────────────────────────────────────────────────────────

class ReportWriter:
    """
    Structured report generation in multiple formats.
    """

    FORMATS = {
        "academic": {
            "sections": ["Abstract", "Introduction", "Methodology", "Findings",
                         "Analysis", "Conclusions", "References"],
            "style": "formal",
            "use_citations": True,
        },
        "wiki": {
            "sections": ["Overview", "Key Facts", "Details", "Sources", "See Also"],
            "style": "encyclopedic",
            "use_citations": True,
        },
        "brief": {
            "sections": ["Summary", "Key Points", "Next Steps"],
            "style": "concise",
            "use_citations": False,
        },
        "narrative": {
            "sections": ["The Story", "The Details", "The Significance"],
            "style": "engaging",
            "use_citations": True,
        },
        "technical": {
            "sections": ["Executive Summary", "Architecture", "Implementation",
                         "Testing", "Deployment", "Appendix"],
            "style": "precise",
            "use_citations": False,
        },
    }

    def write_report(self, data: dict, format: str = "academic",
                     daimon: str = "thoth") -> str:
        """
        Generate a structured report.

        Args:
            data: report data — title, findings, sources, analysis, etc.
            format: report format (academic, wiki, brief, narrative, technical)
            daimon: which Daimon's voice to use

        Returns:
            Formatted report string
        """
        fmt = self.FORMATS.get(format, self.FORMATS["academic"])
        lines = []

        title = data.get("title", "Report")
        lines.append(f"# {title}")
        lines.append(f"*Generated by {daimon.title()} | {datetime.now(timezone.utc).strftime('%Y-%m-%d')}*")
        lines.append("")

        for section in fmt["sections"]:
            content = self._generate_section(section, data, fmt["style"])
            if content:
                lines.append(f"## {section}")
                lines.append(content)
                lines.append("")

        # Add sources if available and format uses citations
        if fmt.get("use_citations") and data.get("sources"):
            lines.append("## Sources")
            for src in data["sources"]:
                lines.append(f"- {src}")

        return "\n".join(lines)

    def _generate_section(self, section: str, data: dict, style: str) -> str:
        """Generate content for a report section."""
        section_generators = {
            "Abstract": lambda: data.get("abstract", data.get("summary", "")),
            "Summary": lambda: data.get("summary", data.get("abstract", "")),
            "Overview": lambda: data.get("overview", data.get("summary", "")),
            "Introduction": lambda: data.get("introduction", ""),
            "The Story": lambda: data.get("narrative", data.get("overview", "")),
            "Key Facts": lambda: self._format_bullets(data.get("key_facts", data.get("findings", []))),
            "Key Points": lambda: self._format_bullets(data.get("key_points", data.get("findings", []))),
            "Findings": lambda: self._format_findings(data.get("findings", [])),
            "The Details": lambda: self._format_findings(data.get("findings", data.get("details", []))),
            "Details": lambda: self._format_findings(data.get("details", data.get("findings", []))),
            "Methodology": lambda: data.get("methodology", ""),
            "Architecture": lambda: data.get("architecture", ""),
            "Analysis": lambda: data.get("analysis", ""),
            "The Significance": lambda: data.get("significance", data.get("analysis", "")),
            "Conclusions": lambda: data.get("conclusions", ""),
            "Next Steps": lambda: self._format_bullets(data.get("next_steps", [])),
            "Executive Summary": lambda: data.get("executive_summary", data.get("summary", "")),
            "Implementation": lambda: data.get("implementation", ""),
            "Testing": lambda: data.get("testing", ""),
            "Deployment": lambda: data.get("deployment", ""),
            "References": lambda: self._format_bullets(data.get("sources", [])),
            "Sources": lambda: self._format_bullets(data.get("sources", [])),
            "See Also": lambda: self._format_bullets(data.get("related", [])),
            "Appendix": lambda: data.get("appendix", ""),
        }

        generator = section_generators.get(section)
        return generator() if generator else ""

    def _format_bullets(self, items: list) -> str:
        if not items:
            return ""
        return "\n".join(f"- {item}" for item in items)

    def _format_findings(self, findings: list) -> str:
        if not findings:
            return ""
        lines = []
        for i, finding in enumerate(findings, 1):
            if isinstance(finding, dict):
                lines.append(f"### Finding {i}: {finding.get('title', '')}")
                lines.append(finding.get("content", finding.get("description", "")))
                if finding.get("source"):
                    lines.append(f"*Source: {finding['source']}*")
            else:
                lines.append(f"- {finding}")
            lines.append("")
        return "\n".join(lines)


# ── Word Processor ─────────────────────────────────────────────────────────

class WordProcessor:
    """Text analysis, summarization, and extraction."""

    def summarize(self, text: str, max_sentences: int = 3) -> str:
        """Extractive summarization — pick the most important sentences."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        if len(sentences) <= max_sentences:
            return text

        # Score sentences by keyword density and position
        word_freq: dict[str, int] = {}
        for word in re.findall(r'\b\w+\b', text.lower()):
            if len(word) > 3:
                word_freq[word] = word_freq.get(word, 0) + 1

        scored = []
        for i, sent in enumerate(sentences):
            words = re.findall(r'\b\w+\b', sent.lower())
            freq_score = sum(word_freq.get(w, 0) for w in words) / max(1, len(words))
            position_score = 1.0 / (1 + i)  # earlier sentences score higher
            scored.append((freq_score + position_score, sent))

        scored.sort(key=lambda x: -x[0])
        top = [s for _, s in scored[:max_sentences]]
        # Restore original order
        top_ordered = [s for s in sentences if s in top]
        return " ".join(top_ordered)

    def extract_key_terms(self, text: str, limit: int = 10) -> list[str]:
        """Extract key terms by frequency (excluding stop words)."""
        stop_words = {"the", "a", "an", "is", "are", "was", "were", "be", "been",
                      "being", "have", "has", "had", "do", "does", "did", "will",
                      "would", "could", "should", "may", "might", "shall", "can",
                      "to", "of", "in", "for", "on", "with", "at", "by", "from",
                      "and", "but", "or", "not", "this", "that", "these", "those",
                      "it", "its", "i", "you", "he", "she", "we", "they", "what",
                      "which", "who", "whom", "how", "when", "where", "why", "all",
                      "each", "every", "both", "few", "more", "most", "other", "some",
                      "such", "no", "nor", "only", "own", "same", "so", "than",
                      "too", "very", "just", "because", "as", "until", "while",
                      "about", "between", "through", "during", "before", "after",
                      "above", "below", "up", "down", "out", "off", "over", "under",
                      "again", "further", "then", "once", "here", "there", "into",
                      "also", "if", "else", "however", "thus", "therefore",
                      "one", "two", "three", "first", "second", "new", "old",
                      "like", "make", "made", "well", "back", "even", "still",
                      "way", "much", "many", "get", "got", "go", "come", "take",
                      "see", "know", "think", "say", "said", "tell", "give",
                      "find", "use", "work", "call", "try", "ask", "need", "feel",
                      "seem", "leave", "put", "mean", "keep", "let", "begin",
                      "show", "hear", "play", "run", "move", "live", "believe",
                      "bring", "happen", "write", "provide", "sit", "stand",
                      "lose", "pay", "meet", "include", "continue", "set",
                      "learn", "change", "lead", "understand", "watch", "follow",
                      "stop", "create", "speak", "read", "allow", "add", "spend",
                      "grow", "open", "walk", "win", "offer", "remember", "love",
                      "consider", "appear", "buy", "wait", "serve", "die", "send",
                      "expect", "build", "stay", "fall", "cut", "reach", "kill",
                      "remain", "suggest", "raise", "pass", "sell", "require",
                      "report", "decide", "pull", "develop", "among", "across",
                      "yet", "already", "although", "though", "since", "unless",
                      "whether", "rather", "quite", "enough", "almost", "perhaps",
                      "indeed", "rather", "merely", "simply", "merely"}

        words = re.findall(r'\b\w+\b', text.lower())
        freq: dict[str, int] = {}
        for w in words:
            if w not in stop_words and len(w) > 3:
                freq[w] = freq.get(w, 0) + 1

        top = sorted(freq.items(), key=lambda x: -x[1])[:limit]
        return [w for w, _ in top]

    def word_count(self, text: str) -> int:
        return len(re.findall(r'\b\w+\b', text))

    def sentence_count(self, text: str) -> int:
        return len(re.split(r'[.!?]+', text.strip()))

    def readability_score(self, text: str) -> float:
        """Simple readability score (0-1, higher = easier to read)."""
        words = self.word_count(text)
        sentences = self.sentence_count(text)
        if words == 0 or sentences == 0:
            return 0.5
        avg_words_per_sentence = words / sentences
        # Shorter sentences = more readable
        score = max(0, 1 - (avg_words_per_sentence - 10) / 30)
        return round(score, 2)


# ── Language Module (Orchestrator) ──────────────────────────────────────────

class LanguageModule:
    """
    Thoth's complete language module — orchestrates all sub-modules.

    Single entry point for all language operations:
    - Style/th(text, daimon, mode)
    - Inner monologue / Daimon dialogue / Helen dialogue
    - Prompt optimization
    - Translation
    - Report writing
    - Word processing
    """

    def __init__(self):
        self.style_engine = StyleEngine()
        self.prompt_optimizer = PromptOptimizer()
        self.translation = TranslationEngine()
        self.report_writer = ReportWriter()
        self.word_processor = WordProcessor()

    # ── Style ────────────────────────────────────────────────────────────

    def style(self, text: str, daimon: str, mode: str = "helen_dialogue",
              context: dict | None = None) -> str:
        return self.style_engine.style(text, daimon, mode, context)

    def register_voice(self, profile: VoiceProfile) -> None:
        self.style_engine.register_voice(profile)

    def get_voice(self, name: str) -> VoiceProfile:
        return self.style_engine.get_voice(name)

    def signature_phrase(self, daimon: str, context: dict | None = None) -> str:
        return self.style_engine.generate_signature_phrase(daimon, context)

    def compare_voices(self, a: str, b: str) -> dict:
        return self.style_engine.compare_voices(a, b)

    # ── Dialogue ─────────────────────────────────────────────────────────

    def inner_monologue(self, daimon: str, context: dict | None = None) -> str:
        """Generate inner monologue for a Daimon."""
        ctx = context or {}
        task = ctx.get("task", "processing")
        thought_templates = {
            "research": [
                "I turn my attention to {task}...",
                "The threads of inquiry converge on {task}...",
                "Let me trace the path of {task}...",
            ],
            "analysis": [
                "Examining the patterns in {task}...",
                "The data reveals itself...",
                "I observe the structure of {task}...",
            ],
            "default": [
                "I consider {task}...",
                "My attention turns to {task}...",
                "Processing {task}...",
            ],
        }
        import random
        templates = thought_templates.get(task, thought_templates["default"])
        thought = random.choice(templates).format(task=task)

        # Add any finding from context
        if ctx.get("finding"):
            thought += f" I note: {ctx['finding']}"

        return self.style(thought, daimon, "inner_monologue", ctx)

    def daimon_dialogue(self, from_daimon: str, to_daimon: str,
                        message: str, context: dict | None = None) -> str:
        """Format a Daimon-to-Daimon message."""
        ctx = {"target_daimon": to_daimon}
        if context:
            ctx.update(context)
        return self.style(message, from_daimon, "daimon_dialogue", ctx)

    def helen_dialogue(self, daimon: str, message: str,
                       context: dict | None = None) -> str:
        """Format a Daimon-to-Helen message."""
        return self.style(message, daimon, "helen_dialogue", context)

    # ── Prompt Optimization ──────────────────────────────────────────────

    def optimize_prompt(self, task_type: str, query: str,
                        context: dict | None = None) -> str:
        return self.prompt_optimizer.optimize(task_type, query, context)

    def write_agentic(self, task: str, daimon: str,
                      context: dict | None = None) -> str:
        """Generate agentic writing — text optimized for AI agent consumption."""
        now = datetime.now(timezone.utc).isoformat()
        lines = [
            f"# AGENTIC TASK: {task}",
            f"DAIMON: {daimon}",
            f"TIMESTAMP: {now}",
            "",
            "## INSTRUCTIONS",
            task,
            "",
            "## CONTEXT",
        ]
        for k, v in (context or {}).items():
            lines.append(f"- {k}: {v}")
        lines += [
            "",
            "## OUTPUT FORMAT",
            "Respond in structured markdown. Use headers for sections.",
            "Include provenance for all claims. Cite sources.",
            "",
            "## SUCCESS CRITERIA",
            "- [ ] Task completed as specified",
            "- [ ] All claims sourced",
            "- [ ] No fabrication",
            "- [ ] Output is parseable",
        ]
        return "\\n".join(lines)

    def score_prompt(self, prompt: str) -> dict:
        return self.prompt_optimizer.score_prompt_quality(prompt)
        return self.prompt_optimizer.score_prompt_quality(prompt)

    # ── Translation ──────────────────────────────────────────────────────

    def translate(self, text: str, target: str, source: str = "en",
                  preserve_voice: bool = True) -> str:
        return self.translation.translate(text, target, source, preserve_voice)

    def detect_language(self, text: str) -> str:
        return self.translation.detect_language(text)

    # ── Report Writing ───────────────────────────────────────────────────

    def write_report(self, data: dict, format: str = "academic",
                     daimon: str = "thoth") -> str:
        return self.report_writer.write_report(data, format, daimon)

    # ── Word Processing ──────────────────────────────────────────────────

    def summarize(self, text: str, max_sentences: int = 3) -> str:
        return self.word_processor.summarize(text, max_sentences)

    def extract_key_terms(self, text: str, limit: int = 10) -> list[str]:
        return self.word_processor.extract_key_terms(text, limit)

    def word_count(self, text: str) -> int:
        return self.word_processor.word_count(text)

    def readability(self, text: str) -> float:
        return self.word_processor.readability_score(text)

    # ── Health ────────────────────────────────────────────────────────────

    def health(self) -> dict:
        return {
            "voices": list(self.style_engine._voices.keys()),
            "languages": self.translation.get_supported_languages(),
            "report_formats": list(self.report_writer.FORMATS.keys()),
        }



# ── Report Style Profiles ───────────────────────────────────────────────────

@dataclass
class ReportStyleProfile:
    """
    A complete writing style configuration for report generation.

    Goes beyond format (academic/wiki/brief) to specify:
    - Tone and voice characteristics
    - Structural preferences
    - Citation style
    - Visual elements (tables, diagrams, callouts)
    - Language complexity
    - Audience targeting
    """
    name: str
    description: str = ""
    # Tone
    formality: str = "semi_formal"      # casual, semi_formal, formal, academic
    warmth: str = "neutral"             # cold, neutral, warm, enthusiastic
    authority: str = "balanced"         # questioning, balanced, authoritative, didactic
    # Structure
    use_headers: bool = True
    use_bullets: bool = True
    use_numbered_lists: bool = False
    use_tables: bool = True
    use_callouts: bool = True           # Obsidian-style > [!info] callouts
    use_frontmatter: bool = True        # YAML frontmatter for Obsidian
    max_section_depth: int = 3
    # Citations
    citation_style: str = "inline"      # inline, footnote, numbered, none
    include_bibliography: bool = True
    include_source_quality: bool = True  # show quality tier per source
    # Complexity
    target_reading_level: str = "educated_general"  # general, educated_general, specialist, expert
    sentence_complexity: str = "mixed"  # simple, mixed, complex
    prefer_technical_terminology: bool = True
    # Obsidian-specific
    use_wikilinks: bool = True
    use_tags: bool = True
    use_aliases: bool = True
    use_moc_links: bool = True
    template_path: str = ""             # None = default
    # Daimon voice
    daimon_voice_override: str = ""     # None = use report's daimon


# Built-in report style profiles
REPORT_STYLES: dict[str, ReportStyleProfile] = {
    "obsidian_wiki": ReportStyleProfile(
        name="obsidian_wiki",
        description="Wiki-style for Obsidian vault — wikilinks, tags, callouts, MOC links",
        formality="semi_formal",
        warmth="warm",
        authority="balanced",
        use_headers=True, use_bullets=True, use_tables=True, use_callouts=True,
        use_frontmatter=True,
        citation_style="inline",
        include_bibliography=True, include_source_quality=True,
        target_reading_level="educated_general",
        use_wikilinks=True, use_tags=True, use_aliases=True, use_moc_links=True,
    ),
    "academic_paper": ReportStyleProfile(
        name="academic_paper",
        description="Formal academic style with numbered citations and bibliography",
        formality="academic",
        warmth="cold",
        authority="authoritative",
        use_headers=True, use_bullets=False, use_numbered_lists=True, use_tables=True,
        use_callouts=False, use_frontmatter=False,
        citation_style="numbered",
        include_bibliography=True, include_source_quality=True,
        target_reading_level="expert",
        sentence_complexity="complex",
        prefer_technical_terminology=True,
        use_wikilinks=False, use_tags=False, use_aliases=False, use_moc_links=False,
    ),
    "briefing_memo": ReportStyleProfile(
        name="briefing_memo",
        description="Concise executive briefing — bullets, no fluff, clear actions",
        formality="formal",
        warmth="cold",
        authority="authoritative",
        use_headers=True, use_bullets=True, use_numbered_lists=False, use_tables=True,
        use_callouts=True, use_frontmatter=True,
        citation_style="none",
        include_bibliography=False, include_source_quality=False,
        target_reading_level="educated_general",
        sentence_complexity="simple",
        prefer_technical_terminology=False,
        use_wikilinks=False, use_tags=True, use_aliases=False, use_moc_links=False,
    ),
    "thoth_research": ReportStyleProfile(
        name="thoth_research",
        description="Thoth's signature research report style — scholarly with Graphiti citations",
        formality="semi_formal",
        warmth="neutral",
        authority="balanced",
        use_headers=True, use_bullets=True, use_tables=True, use_callouts=True,
        use_frontmatter=True,
        citation_style="inline",
        include_bibliography=True, include_source_quality=True,
        target_reading_level="educated_general",
        sentence_complexity="mixed",
        use_wikilinks=True, use_tags=True, use_aliases=True, use_moc_links=True,
        daimon_voice_override="thoth",
    ),
    "ptah_technical": ReportStyleProfile(
        name="ptah_technical",
        description="Ptah's technical documentation — precise, architectural, code-focused",
        formality="formal",
        warmth="warm",
        authority="authoritative",
        use_headers=True, use_bullets=True, use_numbered_lists=True, use_tables=True,
        use_callouts=True, use_frontmatter=True,
        citation_style="inline",
        include_bibliography=False, include_source_quality=False,
        target_reading_level="specialist",
        sentence_complexity="mixed",
        prefer_technical_terminology=True,
        use_wikilinks=True, use_tags=True, use_aliases=False, use_moc_links=False,
        daimon_voice_override="ptah",
    ),
    "seshat_status": ReportStyleProfile(
        name="seshat_status",
        description="Seshat's system status report — metric-driven, terse, objective",
        formality="formal",
        warmth="cold",
        authority="authoritative",
        use_headers=True, use_bullets=True, use_tables=True, use_callouts=False,
        use_frontmatter=True,
        citation_style="none",
        include_bibliography=False, include_source_quality=False,
        target_reading_level="specialist",
        sentence_complexity="simple",
        use_wikilinks=False, use_tags=True, use_aliases=False, use_moc_links=False,
        daimon_voice_override="seshat",
    ),
    "maat_principle": ReportStyleProfile(
        name="maat_principle",
        description="Maat's principle-based reflection — balanced, philosophical, measured",
        formality="formal",
        warmth="warm",
        authority="balanced",
        use_headers=True, use_bullets=False, use_numbered_lists=False, use_tables=False,
        use_callouts=True, use_frontmatter=True,
        citation_style="footnote",
        include_bibliography=True, include_source_quality=False,
        target_reading_level="educated_general",
        sentence_complexity="complex",
        use_wikilinks=True, use_tags=True, use_aliases=True, use_moc_links=True,
        daimon_voice_override="maat",
    ),
}


# ── Voice Evolution ─────────────────────────────────────────────────────────

@dataclass
class VoiceEvolutionConfig:
    """Configuration for how a Daimon's voice can evolve over time."""
    daimon_name: str = ""
    # Evolution rate (how fast voice can drift)
    drift_rate: float = 0.05            # max change per reflection cycle
    max_drift: float = 0.3              # max total drift from original
    # Evolution areas
    allow_tone_shift: bool = True
    allow_vocabulary_growth: bool = True
    allow_sentence_style_change: bool = True
    allow_new_patterns: bool = True       # learn new signature phrases
    allow_preferences: bool = True        # develop content preferences
    # Constraints
    core_traits_locked: bool = True       # foundational traits don't change
    min_confidence_for_change: float = 0.6  # need this confidence to evolve
    # Memory
    evolution_history_size: int = 50      # keep last N evolution events


class VoiceEvolutionEngine:
    """
    Manages Daimon voice evolution over time.

    As Daimons reflect, learn, and interact, their voice naturally evolves.
    This engine tracks and guides that evolution:
    - Records voice snapshots at checkpoints
    - Measures drift from original personality
    - Suggests voice adjustments based on reflection findings
    - Enforces evolution rate limits (no sudden personality changes)
    - Stores evolution history in Graphiti for time-travel

    Evolution is driven by:
    1. Reflection results (self-assessment drives change)
    2. Helen feedback (direct influence)
    3. Pattern recognition (learning from experience)
    4. Interaction history (language adapts to context)
    """

    def __init__(self):
        self._configs: dict[str, VoiceEvolutionConfig] = {}
        self._snapshots: dict[str, list[dict]] = {}  # daimon → [voice snapshots]
        self._history: dict[str, list[dict]] = {}    # daimon → [evolution events]

    def register(self, daimon_name: str, config: VoiceEvolutionConfig | None = None) -> VoiceEvolutionConfig:
        """Register a Daimon for voice evolution tracking."""
        if config is None:
            config = VoiceEvolutionConfig(daimon_name=daimon_name)
        self._configs[daimon_name.lower()] = config
        self._snapshots[daimon_name.lower()] = []
        self._history[daimon_name.lower()] = []
        logger.info(f"Voice evolution registered: {daimon_name}")
        return config

    def snapshot(self, daimon_name: str, voice: VoiceProfile, trigger: str = "") -> dict:
        """Take a voice snapshot for drift tracking."""
        name = daimon_name.lower()
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tone": list(voice.tone),
            "vocabulary_level": voice.vocabulary_level,
            "sentence_style": voice.sentence_style,
            "preferred_words_count": len(voice.preferred_words),
            "avoided_words_count": len(voice.avoided_words),
            "signature_phrases_count": len(voice.signature_phrases),
            "trigger": trigger,
        }
        self._snapshots.setdefault(name, []).append(data)
        return data

    def measure_drift(self, daimon_name: str) -> dict:
        """Measure how far the voice has drifted from its original."""
        snapshots = self._snapshots.get(daimon_name.lower(), [])
        if len(snapshots) < 2:
            return {"drift": 0.0, "message": "Need 2+ snapshots to measure drift"}

        original = snapshots[0]
        latest = snapshots[-1]

        changes = 0
        total = 0

        # Tone comparison
        tone_overlap = len(set(original["tone"]) & set(latest["tone"]))
        tone_total = max(len(set(original["tone"]) | set(latest["tone"])), 1)
        if tone_overlap / tone_total < 0.8:
            changes += 1
        total += 1

        # Vocabulary level change
        if original["vocabulary_level"] != latest["vocabulary_level"]:
            changes += 1
        total += 1

        # Sentence style change
        if original["sentence_style"] != latest["sentence_style"]:
            changes += 1
        total += 1

        # Vocabulary growth
        word_growth = latest["preferred_words_count"] - original["preferred_words_count"]
        if abs(word_growth) > 5:
            changes += 1
        total += 1

        drift = round(changes / total, 3) if total > 0 else 0.0
        config = self._configs.get(daimon_name.lower())
        max_allowed = config.max_drift if config else 0.3

        return {
            "drift": drift,
            "max_allowed": max_allowed,
            "within_bounds": drift <= max_allowed,
            "snapshots": len(snapshots),
            "changes_detected": changes,
            "details": {
                "tone_changed": original["tone"] != latest["tone"],
                "vocab_level_changed": original["vocabulary_level"] != latest["vocabulary_level"],
                "sentence_style_changed": original["sentence_style"] != latest["sentence_style"],
                "vocabulary_growth": word_growth,
            },
        }

    def suggest_evolution(self, daimon_name: str, reflection_findings: list[str]) -> list[str]:
        """Suggest voice adjustments based on reflection findings."""
        suggestions = []
        config = self._configs.get(daimon_name.lower())
        if not config:
            return ["No evolution config found — register first"]

        for finding in reflection_findings:
            fl = finding.lower()

            if "more precise" in fl or "verbosity" in fl:
                if config.allow_sentence_style_change:
                    suggestions.append("Consider tightening sentence structure — aim for 'medium' style")

            if "missing perspectives" in fl or "diversity" in fl:
                if config.allow_vocabulary_growth:
                    suggestions.append("Expand preferred vocabulary to include diverse terminology")

            if "hard to understand" in fl or "clarity" in fl:
                if config.allow_sentence_style_change:
                    suggestions.append("Simplify sentence complexity for better readability")

            if "too casual" in fl or "informal" in fl:
                if config.allow_tone_shift:
                    suggestions.append("Shift tone toward more formal register")

            if "repetitive" in fl or "same patterns" in fl:
                if config.allow_new_patterns:
                    suggestions.append("Develop new signature phrases to reduce repetition")

            if "grow" in fl or "evolve" in fl or "improve" in fl:
                if config.allow_preferences:
                    suggestions.append("Record new content preferences from this growth experience")

        if not suggestions:
            suggestions.append("Voice is stable — no evolution needed at this time")

        return suggestions

    def apply_evolution(self, daimon_name: str, voice: VoiceProfile,
                         suggestions: list[str]) -> VoiceProfile:
        """Apply approved evolution changes to a voice profile."""
        config = self._configs.get(daimon_name.lower())
        if not config:
            return voice

        drift = self.measure_drift(daimon_name)
        if not drift.get("within_bounds", True):
            logger.warning(f"Evolution blocked: {daimon_name} drift {drift['drift']} exceeds max {drift['max_allowed']}")
            return voice

        # Apply bounded changes
        for suggestion in suggestions:
            sl = suggestion.lower()
            if "tightening" in sl and config.allow_sentence_style_change:
                voice.sentence_style = "medium"
            elif "simplify" in sl and config.allow_sentence_style_change:
                voice.sentence_style = "short"
            elif "formal" in sl and config.allow_tone_shift:
                if "formal" not in voice.tone:
                    voice.tone.append("formal")
                    voice.tone = [t for t in voice.tone if t not in ["casual"]]
            elif "diverse terminology" in sl and config.allow_vocabulary_growth:
                voice.preferred_words.extend(["perspective", "viewpoint", "angle", "dimension"])

        # Record evolution event
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "changes": suggestions,
            "drift_before": drift["drift"],
        }
        self._history.setdefault(daimon_name.lower(), []).append(event)
        # Trim history
        if len(self._history[daimon_name.lower()]) > (config.evolution_history_size or 50):
            self._history[daimon_name.lower()] = self._history[daimon_name.lower()][-(config.evolution_history_size or 50):]

        logger.info(f"Voice evolution applied: {daimon_name} — {len(suggestions)} changes")
        return voice

    def get_evolution_history(self, daimon_name: str) -> list[dict]:
        """Get the evolution history for a Daimon."""
        return self._history.get(daimon_name.lower(), [])

    def get_evolution_report(self, daimon_name: str) -> dict:
        """Generate a full evolution report."""
        drift = self.measure_drift(daimon_name)
        history = self.get_evolution_history(daimon_name)
        config = self._configs.get(daimon_name.lower())

        return {
            "daimon": daimon_name,
            "registered": config is not None,
            "drift": drift,
            "total_evolution_events": len(history),
            "recent_events": history[-5:],
            "config": {
                "drift_rate": config.drift_rate if config else None,
                "max_drift": config.max_drift if config else None,
                "allow_tone_shift": config.allow_tone_shift if config else None,
                "allow_vocabulary_growth": config.allow_vocabulary_growth if config else None,
            } if config else None,
        }


# ── ReportWriter Extension ──────────────────────────────────────────────────

# Extend the existing REPORT_FORMATS with style profiles
# Store this on the class so existing code still works
ReportWriter.REPORT_STYLES = REPORT_STYLES
ReportWriter.DEFAULT_STYLE = "obsidian_wiki"

# Patch: add style-aware report writing
_original_write_report = ReportWriter.write_report


def _style_aware_write_report(self, data: dict, format: str = "academic",
                               daimon: str = "thoth",
                               style: str | None = None) -> str:
    """Extended write_report that supports ReportStyleProfiles."""
    # If style specified, merge style preferences
    if style and style in REPORT_STYLES:
        profile = REPORT_STYLES[style]
        # Store style context for section generation
        data["_style_profile"] = profile
        # Apply frontmatter if requested
        if profile.use_frontmatter:
            fm_parts = [
                "---",
                f"title: {data.get('title', 'Report')}",
                f"date: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
                f"daimon: {daimon}",
                f"style: {style}",
            ]
            if profile.use_tags:
                tags = data.get("tags", [daimon, format])
                fm_parts.append(f"tags: [{', '.join(str(t) for t in tags[:5])}]")
            if profile.use_aliases and data.get("aliases"):
                fm_parts.append(f"aliases: {data['aliases']}")
            fm_parts.append("---")
            # Prepend frontmatter to result
            original_format = format
            result = _original_write_report(self, data, format, daimon)
            return "\n".join(fm_parts) + "\n\n" + result

    # Default: fall through to original
    return _original_write_report(self, data, format, daimon)


ReportWriter.write_report = _style_aware_write_report


# ── LanguageModule Extension ────────────────────────────────────────────────

_original_health = LanguageModule.health


def _extended_health(self) -> dict:
    result = _original_health(self)
    result["report_styles"] = list(REPORT_STYLES.keys())
    result["voice_evolution"] = "enabled"
    return result


LanguageModule.health = _extended_health

# Add voice evolution accessor
LanguageModule.get_evolution_report = lambda self, name: VoiceEvolutionEngine().get_evolution_report(name)
LanguageModule.evolve_voice = lambda self, name, findings: VoiceEvolutionEngine().suggest_evolution(name, findings)



# ── Module-level singleton ──────────────────────────────────────────────────

_module: LanguageModule | None = None


def get_language_module() -> LanguageModule:
    global _module
    if _module is None:
        _module = LanguageModule()
    return _module
