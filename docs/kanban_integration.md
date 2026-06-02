# Kanban Integration Guide

## Automated Context Generation
When a new **feature** card is created, the following actions should run automatically:
1. Generate **planning** context.
2. Generate **research** context.
3. Generate **synthesis** context.

These steps are defined in `C:/Ilium/kanban_hooks/feature_context_hook.json`. Although the current Hermés Kanban CLI does not expose a direct `hook add` subcommand, the hook can be registered internally by the Helos cortex:
```bash
python -m helos.cortex kanban register-hook C:/Ilium/kanban_hooks/feature_context_hook.json
```
(If this command is unavailable, a system administrator can add the JSON to the Helos configuration file `~/.helos/kanban_hooks.yaml`.)

## Recommended Workflow
1. **Create a feature card**
   ```bash
   hermes kanban create "Implement Ilium Search API" --label feature
   ```
2. The hook fires and creates three context files under `C:/Ilium/context/`.
3. **Run research** using the generated context:
   ```bash
   python -m helos.cortex ask --agent thoth --action research \
       --params '{"query":"Ilium Search API design","depth":"deep"}' \
       --context "C:/Ilium/context/ilium-search-api-research.md"
   ```
4. **Write the final report** – include the synthesis context file.
5. **Update documentation** – the Kanban card already contains comments linking to the freshly generated spec and usage guides.

## Manual Hook Execution (fallback)
If automatic registration is not possible, you can manually invoke the generator after creating a card:
```bash
FEATURE=$(hermes kanban show t_5a81088d --field title | tr ' ' '-' | tr '[:upper:]' '[:lower:]')
python -m helos.cortex ask --agent effective-context-generator --action generate --params "{\"feature\":\"$FEATURE\",\"stage\":\"planning\"}"
python -m helos.cortex ask --agent effective-context-generator --action generate --params "{\"feature\":\"$FEATURE\",\"stage\":\"research\"}"
python -m helos.cortex ask --agent effective-context-generator --action generate --params "{\"feature\":\"$FEATURE\",\"stage\":\"synthesis\"}"
```

---
*Documented on 2026‑05‑28.*
