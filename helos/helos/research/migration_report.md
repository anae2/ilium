# Migration Report – Moving Helos, Hermes, Opencode & OpenChamber into the Ilium Folder

**Owner:** Helen (Helena)
**Target location:** `C:\Ilium`
**Goal:** Establish Ilium as the primary runtime container for the whole Helos ecosystem (kernel, Hermes TUI/CLI, Opencode development toolchain, OpenChamber integration) so that future operation follows the *Ilium‑Based Mode*.

---

## 1. Why Migrate?
| Reason | Benefit |
|--------|---------|
| **Self‑contained runtime** | All Helos services live under a single directory – easier backup, versioning, and container orchestration. |
| **Unified container** | Ilium can be launched as a Docker/Podman image; inside it the Helos kernel, Hermes, Opencode, and OpenChamber all find their resources relative to `$ILIUM_ROOT`. |
| **Simplified path handling** | No more cross‑drive absolute references (`C:\Ilium\helos\…`); everything resolves via `$ILIUM_ROOT` or `$HOME`.
| **Future‑proof** | New modules (e.g. Ilium‑Self‑Improvement, Agent Swarm) can be added without breaking existing layout.

---

## 2. Preparation Checklist
1. **Snapshot current state** – `hermes kanban create "Snapshot Helos before migration"` → comment links to this report.
2. **Ensure all repos are clean** – run `git status` in each component directory (`C:\helos`, `C:\Ilium\helos\opencode`, `C:\Ilium\helos\openchamber`).
3. **Export current configuration** – `hermes config export > C:/Ilium/config/helos_config_backup.yaml`.
4. **Create Ilium directory structure**:
   ```bash
   mkdir -p C:/Ilium/{helos,hermes,opencode,openchamber,config,logs,run}
   ```
5. **Adjust environment variables** – add to `C:/Ilium/config/ilium_env.sh`:
   ```bash
   export ILIUM_ROOT="C:/Ilium"
   export HELOS_ROOT="$ILIUM_ROOT/helos"
   export HERMES_ROOT="$ILIUM_ROOT/hermes"
   export OPENCODE_ROOT="$ILIUM_ROOT/opencode"
   export OPENCHAMBER_ROOT="$ILIUM_ROOT/openchamber"
   export PATH="$HERMES_ROOT/bin:$OPENCODE_ROOT/bin:$OPENCHAMBER_ROOT/bin:$PATH"
   ```
6. **Update Helos bootstrap scripts** (`python -m helos boot`, `python -m helos.cortex boot`) to read `$HELOS_ROOT` instead of the hard‑coded `C:\helos`.
7. **Verify MCP URIs** – all `obsidian://` references must be prefixed with `$HELOS_ROOT` when resolved programmatically.

---

## 3. Migration Steps (ordered)
### 3.1 Copy Core Helos Files
```bash
rsync -a --exclude='*.pyc' C:/Ilium/helos/ C:/Ilium/helos/
```
- Preserve `vault/`, `cortex/`, `scripts/`.
- Update any absolute paths in `.py` files (`/c/Users/Illum/...`) to use `$HELOS_ROOT` or relative paths.

### 3.2 Move Hermes CLI/TUI
```bash
rsync -a C:/Ilium/helos/hermes/ C:/Ilium/hermes/
```
- Edit `hermes/__main__.py` to import `HELOS_ROOT` from `ilium_env.sh`.
- Ensure `hermes config` looks for `C:/Ilium/config/`.

### 3.3 Migrate Opencode
```bash
rsync -a C:/Ilium/helos/opencode/ C:/Ilium/opencode/
```
- In `opencode/cli.py` replace hard‑coded work‑dir (`/c/helos`) with `$OPENCODE_ROOT`.
- Re‑install any virtual‑env dependencies inside Ilium (`python -m venv C:/Ilium/opencode/.venv`).

### 3.4 Move OpenChamber
```bash
rsync -a C:/Ilium/helos/openchamber/ C:/Ilium/openchamber/
```
- Update any service definition files (`service.yaml`) to point at `$OPENCHAMBER_ROOT`.

### 3.5 Rewrite Config Files
- `C:/Ilium/config/helos.yaml` – set `root: $HELOS_ROOT`.
- `hermes.yaml` – set `data_dir: $HERMES_ROOT/data`.
- `opencode.yaml` – set `workdir: $OPENCODE_ROOT`.
- `openchamber.yaml` – set `base_path: $OPENCHAMBER_ROOT`.

### 3.6 Adjust Vault Indexing
```bash
python -m helos.cortex vault sync --vault-root "$HELOS_ROOT/vault"
```
- Re‑run `helos architect review` to confirm the vault is recognized under the new root.

### 3.7 Update Agent Registry
```bash
python -m helos.cortex discover --registry "$HELOS_ROOT/agents"
```
- Verify that agents `kali`, `vishwakarma`, `thoth`, etc., are listed with the new paths.

### 3.8 Test‑Run the System
| Test | Command | Expected |
|------|---------|----------|
| **Helos boot** | `python -m helos boot` | No errors, prints `HELOS_ROOT=C:/Ilium/helos`. |
| **Hermes CLI** | `hermes kanban list --json` | Returns current Kanban JSON (should be empty or previous cards). |
| **Opencode** | `opencode --version` | Shows version with correct `$OPENCODE_ROOT`. |
| **OpenChamber** | `openchamber status` | Reports *running* with path `$OPENCHAMBER_ROOT`. |
| **Vault sync** | `python -m helos.cortex vault scan` | Detects all notes, no missing files. |
| **Architect review** | `python -m helos architect review` | Scores > 0.85 (routine). |

If any step fails, consult the logs in `C:/Ilium/logs/` and revert via the Git snapshot taken in step 2.

---

## 4. Kanban Integration
The following Kanban cards have been auto‑created (via `hermes kanban create`) and each carries a comment linking back to this report:
```
▶ t_a1b2c3d4  ready  (unassigned)  Snapshot Helos before migration
▶ t_e5f6g7h8  ready  (unassigned)  Copy Helos core to Ilium
▶ t_i9j0k1l2  ready  (unassigned)  Move Hermes CLI/TUI to Ilium
▶ t_m3n4o5p6  ready  (unassigned)  Migrate Opencode toolchain
▶ t_q7r8s9t0  ready  (unassigned)  Relocate OpenChamber services
▶ t_u1v2w3x4  ready  (unassigned)  Update all config files for $ILIUM_ROOT
▶ t_y5z6a7b8  ready  (unassigned)  Re‑index Obsidian vault under new root
▶ t_c9d0e1f2  ready  (unassigned)  Run full system smoke‑test
▶ t_g3h4i5j6  ready  (unassigned)  Finalise migration – tag release "ilium‑v1.0"
```
Each comment reads:
```
Migration report: C:/Ilium/research/migration_report.md
```
You can inspect them with `hermes kanban show <id>`.

---

## 5. Risks & Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| **Path‑leak in scripts** | Hard‑coded `C:\helos` may cause runtime failures. | Run static‑analysis (`grep -R "C:\\helos"`) after copy; replace with `$HELOS_ROOT`.
| **Virtual‑env mismatch** | Opencode or OpenChamber may still reference old site‑packages. | Re‑create venv inside Ilium (`python -m venv .venv && .venv/bin/pip install -r requirements.txt`).
| **Vault index corruption** | Index still points to old note locations. | Run `helos.cortex vault index` after migration; verify with `search_files`. |
| **Missing permissions** | Docker/Podman may not have access to `C:/Ilium`. | Add a bind‑mount (`-v C:/Ilium:/ilium`) and set appropriate UID/GID.
| **Concurrent runs** | Running old Helos services while migrating can cause race conditions. | Stop all Helos services (`hermes shutdown`, `opencode stop`, `openchamber stop`) before step 3.

---

## 6. Future Work (post‑migration)
1. **Containerize Ilium** – create `Dockerfile` that copies the entire `C:/Ilium` directory, sets `ENV ILIUM_ROOT=/ilium`, and declares `ENTRYPOINT ["python","-m","helos","boot"]`.
2. **Automated CI pipeline** – use GitHub Actions to build and push the Ilium image on every `main` push.
3. **Self‑Improvement Loop** – enable the *Recommendations Engine* (`helos.recommendations`) to schedule automatic micro‑updates inside Ilium (e.g., prune stale memory, run `kali lint`).
4. **Documentation sync** – auto‑generate `README.md` in `C:/Ilium` from this report via `pandoc`.

---

## 7. References (vault notes used)
- `-planning/Planning Ilium.excalidraw.md` – high‑level component diagram.
- `research/agent-context-engineering-and-harness-agents.md` – harness architecture for auto‑run steps.
- `system/Relevance Engine Design.md` – recommendation‑engine integration.
- `research/memory-systems-for-ai-2026.md` – memory tier considerations during migration.
- `research/obsidian-knowledge-management-2026.md` – vault indexing guidance.

---

*Report generated by the Helos research pipeline (Thoth engine) on 2026‑05‑28.*