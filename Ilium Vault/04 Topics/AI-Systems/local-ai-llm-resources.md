---
type: wiki
topic: Local AI & LLM Resources
tags: [wiki, ai-systems, local-llm, privacy, clippings]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\Clippings\
webclipper: true
---

# Local AI & LLM Resources

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[Helos-System-Architecture]] | [[Obsidian-Ilium-Integration]]*
> *Source: Clippings folder (WebClipper captures)*

## Overview

This note captures researched and curated resources for running AI models locally, with emphasis on privacy, air-gapped operation, and cost-free solutions. These align with Helen's preference for local-first, privacy-preserving AI.

## USB-Uncensored-LLM (techjarves)

**GitHub**: https://github.com/techjarves/USB-Uncensored-LLM

A fully air-gapped, zero-dependency, plug-and-play Local AI environment. Runs from USB/SSD.

### Key Features
- **Zero Dependency Setup**: Portable Python + isolated engine binaries. No registry edits or package managers.
- **Cross-Platform**: Windows, macOS, Linux via unified `Shared` volume system
- **Censorship Free**: Ablative and heretic fine-tuned models
- **Hardware Accelerated**: Custom Ollama engine with AVX/CUDA/Metal support
- **LAN Mobile Access**: Access from phone/tablet on same WiFi

### Curated Models
1. **Gemma 2 2B Abliterated** (~1.6 GB) — Fast, smart, safety alignment purged
2. **Gemma 4 E4B Ultra Uncensored Heretic** (~5.34 GB) — Aggressively uncensored
3. **Qwen 3.5 9B Uncensored Aggressive** (~5.2 GB) — Large, competent reasoning

### Requirements
- Storage: 8GB minimum (16GB recommended)
- RAM: 8GB for 2B/4B models, 16GB for 9B/12B
- USB 3.0+ or SSD preferred

### Android (Termux) Support
- Works directly on Android via Termux (install from F-Droid, not Play Store)
- 6GB+ RAM required (8GB recommended)
- ~3-10 tokens/sec on 2B model

## Free Model Recommendations (Hermes)

Source: Clipping — "This is the BEST FREE MODEL for Hermes"

The clipping (from `athronapi.com/best-free-local-llm-for-hermes/`) covers:
- Best free local LLM models compatible with the Hermes agent framework
- Performance benchmarks and trade-offs
- Setup instructions for local inference

*(Full content in Clippings folder)*

## Helos Model Policy

**FREE TIERS FIRST**:
1. OWL-Alpha / OpenRouter free
2. Local Ollama
3. Paid only if both exhausted

This policy aligns with the local-first approach documented in these clippings.

## WebClipping Workflow

The Clippings folder uses the **Obsidian WebClipper** browser extension to capture:
- Articles and blog posts
- Research papers
- Product pages and documentation
- Any web content for preservation

**Workflow**: WebClipper capture → `00 Inbox/` → Thoth research synthesis → Wiki notes

## Related Notes

- [[Helos-System-Architecture]]
- [[AI-Agent-Infrastructure-2026]]
- [[Obsidian-Ilium-Integration]]
- [[AI-Agent-Memory-Systems]]

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from Clippings folder (WebClipper) | 2026-06-01*
*Thoth Research Daimon → WebClipper Archive*
