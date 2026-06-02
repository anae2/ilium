# Dual Vault Configuration — Status Report

## Current Setup

Helos operates TWO separate Obsidian vaults:

### 1. Helos Vault (`C:\helos`)
- **Purpose**: System-generated content, agent outputs, internal knowledge
- **Contents**: 38 MD files, 0 excalidraw
- **Plugins**: calendar, dataview, obsidian-excalidraw-plugin, obsidian-local-rest-api, periodic-notes, templater-obsidian
- **Managed by**: Helos agents (Thoth, Vishwakarma) write here

### 2. Obsidian Vault (`C:\helos\vault`)
- **Purpose**: Personal research, Helen's Hub Interfaces, your own notes
- **Contents**: 17 MD files, 0 excalidraw
- **Plugins**: calendar, dataview, obsidian-excalidraw-plugin, obsidian-local-rest-api, periodic-notes, realclaudian, templater-obsidian
- **Managed by**: You (Helena) write here

## Why Two Vaults?

**Separation of concerns:**
- System content (agent outputs, research notes, architecture docs) stays in Helos vault
- Personal content (your research, thoughts, diagrams) stays in your Obsidian vault
- Both are indexed into ChromaDB, so Helos can search across both
- Different backup strategies: Helos vault is part of system backup; your vault is your personal backup

**This is the right design.** Merging them would create chaos — agent outputs mixed with personal notes, different backup needs, different access patterns.

## Plugin Sync Status (After Fix)

Both vaults now have matching community plugins:
- ✅ calendar
- ✅ dataview
- ✅ obsidian-excalidraw-plugin (enabled in config, needs Obsidian restart to download)
- ✅ obsidian-local-rest-api
- ✅ periodic-notes
- ✅ templater-obsidian
- ✅ realclaudian (Obsidian vault only — your personal plugin)

**Note**: The excalidraw plugin directory doesn't exist yet in either vault. Obsidian needs to download it. When you next open Obsidian and enable the plugin, it will create the necessary files.

## Helos Integration

The ObsidianBridge now:
- Scans BOTH vaults for `.md` and `.excalidraw` files
- Parses frontmatter and extracts tags
- Indexes everything into ChromaDB (`helos_obsidian_index` collection)
- Supports real-time file watching (when `VaultWatcher` is running)
- CLI: `helos vault scan`, `helos vault sync`, `helos vault search --query "..."`

## Config Changes Made

1. Added `vault_sync_paths` to `HelosConfig` — both vaults are scanned
2. Added excalidraw plugin to both vaults' `community-plugins.json`
3. Synced community plugins between both vaults
4. Added `excalidraw_reader.py` — reads both `.excalidraw` files and embedded excalidraw in `.md` files
5. Added `vault_watcher.py` — real-time file monitoring with watchdog
6. Added `helos vault` CLI subcommand with scan/sync/search/index/stats
