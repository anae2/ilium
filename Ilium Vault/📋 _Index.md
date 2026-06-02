---
type: index
tags: [index, moc]
---

# 📋 Vault Index

> Complete index of all Maps of Content and entry points.
> Use this to navigate the vault when you don't know where something is.

---

## 🏠 Home & Infrastructure
- [[🏠 _Home.md]] — Dashboard (start here)
- [[📋 _Index.md]] — This file

---

## 🗺️ Maps of Content (MOCs)

### By Domain
| MOC | Domain | Notes Count |
|-----|--------|-------------|
| [[MOC-AI-Systems]] | Technology | AI agents, knowledge graphs |
| [[MOC-Enochian-Magic]] | Esoteric | Enochian system, Dee & Kelley |
| [[MOC-Ceremonial-Magic]] | Esoteric | Ceremonial magic broadly |
| [[MOC-Esoteric-Studies]] | Esoteric | History, philosophy, traditions |
| [[MOC-Ilium-Architecture]] | System | Ilium design decisions |
| [[MOC-Research-Methods]] | Meta | How Thoth researches |

### By Type
- **Projects**: See [[_Home]] → Active Projects
- **Areas**: See [[_Home]] → Areas of Responsibility
- **People**: [[05 People/_README]]
- **Sources**: [[06 Sources/_README]]

---

## 🗂️ Folder Guide

| Folder | Purpose | Naming Convention |
|--------|---------|-------------------|
| `00 Inbox/` | Fleeting notes, quick capture | Process daily |
| `01 Daily/` | Daily journal + work log | `YYYY-MM-DD.md` |
| `02 Projects/` | Active projects with goals | `Project-Name/` |
| `03 Areas/` | Ongoing responsibilities | `Area-Name/` |
| `04 Topics/` | Knowledge domains | `Topic-Name/` + MOC |
| `05 People/` | People notes | `First-Last.md` |
| `06 Sources/` | Source notes | `Source-Title.md` |
| `07 Templates/` | Note templates | `Template-Type.md` |
| `08 Attachments/` | Images, PDFs | By type |
| `09 Reports/` | Research reports | `mode_YYYYMMDD_<slug>.md` |
| `99 Archive/` | Inactive items | Mirror of active folders |

---

## 🔖 Tag Index

### Status Tags
- `#status/fleeting` — Quick capture, needs processing
- `#status/literature` — From a source, needs distillation
- `#status/permanent` — Evergreen, atomic note
- `#status/moc` — Map of Content

### Type Tags
- `#type/daily` — Daily note
- `#type/topic` — Topic note
- `#type/source` — Source note
- `#type/person` — Person note
- `#type/template` — Template note
- `#type/report` — Research report
- `#type/wiki` — Wiki-synthesized note
- `#type/moc` — Map of Content
- `#type/index` — Index/cross-reference note

### Domain Tags
- `#domain/ai` — AI systems
- `#domain/enochian` — Enochian magic
- `#domain/magic` — Magical practice
- `#domain/esoteric` — Esoteric studies
- `#domain/ilium` — Ilium system
- `#domain/research` — Research methods
- `#domain/development` — Software development

---

## 📊 Vault Statistics

```dataview
TABLE length(rows) as "Count"
FROM ""
WHERE contains(file.name, "_README") OR file.name = "_Home.md" OR file.name = "_Index.md"
```

**Total Notes**: `$= dv.pages().length`
**Total Folders**: 10 (00-99)
**Total MOCs**: 6
**Total Templates**: 4

---

## 🎯 How to Use This Vault

### Adding New Information
1. **Quick capture** → `00 Inbox/` or today's daily note
2. **During review** → Process into appropriate folder
3. **New project** → Create folder in `02 Projects/`
4. **New topic** → Create folder in `04 Topics/` with MOC
5. **Source note** → Create in `06 Sources/`

### Finding Information
1. Start at **[[🏠 _Home]]** for dashboard
2. Use **MOCs** for browsing by topic
3. Use **Dataview queries** for structured search
4. Use **Obsidian graph view** for visual exploration
5. Use **Graphiti search** for semantic queries

### Maintenance
- **Daily**: Process inbox into permanent notes
- **Weekly**: Update MOCs, review active projects
- **Monthly**: Archive completed projects, review areas
- **Quarterly**: Full vault review and reorganization

---

*This index is auto-maintained by Helos.*
*Last updated: {{date:YYYY-MM-DD}}*
