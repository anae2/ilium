---
type: home
tags: [home, dashboard]
---

# 🏠 Ilium Vault — Home

> *"The temple of knowledge, organized for action and inquiry."*
> Maintained by **Helos** | Last updated: {{date:YYYY-MM-DD}}

---

## 🎯 Active Projects

| Project | Status | Priority | Notes |
|---------|--------|----------|-------|
| [[02 Projects/Ilium-Development/Project-Ilium.md\|Ilium Development]] | 🔴 Active | Critical | Daimon system, Graphiti integration |
| [[02 Projects/Enochian-Research/Project-Enochian.md\|Enochian Research]] | 🟡 In Progress | High | Research project on Enochian magic |

---

## 📊 Areas of Responsibility

| Area | Status | Last Review |
|------|--------|-------------|
| [[03 Areas/Ilium-System/Area-Ilium.md\|Ilium System]] | 🟢 Healthy | {{date:YYYY-MM-DD}} |
| [[03 Areas/Research-Practice/Area-Research.md\|Research Practice]] | 🟢 Active | {{date:YYYY-MM-DD}} |
| [[03 Areas/Esoteric-Practice/Area-Esoteric.md\|Esoteric Practice]] | 🟡 Ongoing | {{date:YYYY-MM-DD}} |

---

## 🗺️ Knowledge Wiki

> Browse synthesized knowledge with wiki-style page linking.

### Maps of Content (MOCs)
- [[MOC-AI-Systems]] — AI agents, knowledge graphs, LLMs
- [[MOC-Enochian-Magic]] — Enochian system, Æthyrs, Angelical Keys
- [[MOC-Ceremonial-Magic]] — Ceremonial magic broadly
- [[MOC-Esoteric-Studies]] — History, philosophy, traditions

### Wiki Navigation
- [[04 Topics/_README]] — All topic notes (wiki-style)
- [[04 Topics/_Links-Index]] — Cross-reference index
- [[06 Sources/_README]] — Source references
- [[05 People/_README]] — People index

---

## 📑 Research Reports

> Research outputs from Thoth, organized by mode and date.

### Report Categories
| Mode | Description | Count |
|------|-------------|-------|
| **Scan** | Quick surface research | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("scan_")).length` |
| **Deep** | Comprehensive deep research | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("deep_")).length` |
| **Explorer** | Open-ended exploration | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("explorer_")).length` |
| **Compare** | Comparative analysis | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("compare_")).length` |
| **Synthesize** | Merged research threads | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("synthesize_")).length` |
| **Harvest** | Technical pattern extraction | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("harvest_")).length` |
| **Audit** | Accuracy verification | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("audit_")).length` |
| **Timeline** | Chronological research | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("timeline_")).length` |
| **Monitor** | Ongoing monitoring | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("monitor_")).length` |
| **Extract** | Targeted extraction | `$= dv.pages('"09 Reports"').where(p => p.file.name.startsWith("extract_")).length` |

### Recent Reports
```dataview
TABLE file.name as "Report", file.mtime as "Date"
FROM "09 Reports"
SORT file.mtime DESC
LIMIT 5
```

### Run New Research
- `/research scan <query>` — Quick lookup
- `/research deep <query>` — Deep research
- `/research explore <query>` — Open exploration
- `/research compare <q1> <q2>` — Compare subjects
- `/research auto <query>` — Auto-detect mode
- Full list: `/research` supports all 10 modes

---

## 📝 Recent Activity

### Today's Daily Note
- [[{{date:YYYY-MM-DD}}]]

### Recently Created/Updated
```dataview
TABLE file.mtime as "Modified", file.folder as "Location"
FROM "04 Topics" OR "02 Projects" OR "03 Areas" OR "09 Reports"
SORT file.mtime DESC
LIMIT 10
```

---

## 🔍 Quick Search

```dataview
TABLE topic, tags
FROM "04 Topics"
SORT topic ASC
```

---

## 📥 Inbox

| Note | Created | Action Needed |
|------|---------|---------------|
- [[00 Inbox]] — *Review and process notes*

---

## 🔗 Key Links

- [[📋 _Index]] — Full vault index
- [[07 Templates]] — Note templates
- [[06 Sources]] — All sources
- [[05 People]] — People index
- [[99 Archive]] — Inactive items

---

## 📋 Vault Stats

**Total Notes**: `$= dv.pages().length`
**Total Topics**: `$= dv.pages('"04 Topics").length`
**Total Projects**: `$= dv.pages('"02 Projects").length`
**Total Sources**: `$= dv.pages('"06 Sources").length`
**Total Reports**: `$= dv.pages('"09 Reports").length`
**Total MOCs**: `$= dv.pages().where(p => p.file.name.startsWith("MOC-")).length`

---

## 🛠️ System Health

| Component | Status | Notes |
|-----------|--------|-------|
| Daimon Event Bus | 🟢 Running | Port 3001 |
| Graphiti Knowledge Graph | ⚪ Offline | Service on port 3100 |
| Obsidian Vault | 🟢 Active | Auto-sync enabled |
| Thoth Research Daimon | 🟢 Active | All 10 modes operational |
| Wiki Synthesis | 🟢 Active | Reports → Wiki → Vault |

---

## 🎛️ Vault Operations

- `/vault analyze` — Analyze vault structure
- `/vault reorganize` — Full reorganization
- `/vault mocs` — Create missing MOCs
- `/vault inbox` — Process inbox notes
- `/vault stats` — Show vault statistics

---

*This dashboard is auto-maintained by Helos. Manual edits are preserved.*
*To refresh: Run `python -m helos.cli vault sync`*
