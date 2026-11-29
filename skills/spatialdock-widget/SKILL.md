---
name: spatialdock-widget
description: >-
  Author, validate, preview, upload, and spatially place custom `.sdscreen` widgets for
  SpatialDock (空间扩展坞) and Rokid AR glasses via SpatialDock Panel (`127.0.0.1:28420`).
  Use whenever the user asks to create, edit, debug, validate, preview, or deploy a
  SpatialDock / 空间扩展坞 widget, `.sdscreen` screen package, HUD card, or custom data
  dashboard on the AR spatial canvas.
---

# SpatialDock Widget (`.sdscreen`)

Create declarative monochrome-green outline-only `.sdscreen` widget packages, validate them against the exact Rust schema (`spatialdock.screen/1`), upload them to **SpatialDock Panel**, configure HTTP API secrets safely, place them inside the AR glasses FOV, and verify live preview data.

Bundle layout:
- `scripts/spatialdock_widget.py` — zero-dependency Python 3 CLI (`validate`, `preview`, `upload`, `list`, `place`, `delete`)
- `references/sdscreen-schema.md` — full `.sdscreen` spec, all 8 source schemas, 7 filters, 10 node types, 16 icons, FOV math, and REST endpoints

## Workflow

Follow these steps in order:

### 1. Clarify Data Source, Auth & FOV Size
Before writing JSON, establish:
- **Data source(s)** (max 4): built-in (`system`, `todos`, `codex`, `clock`, `agents`, `weather`, `stocks`) or external JSON API (`http`, `https://` or `http://127.0.0.1|localhost` only, `intervalSecs` 60..86400).
- **Authentication**: if the HTTP source needs an `Authorization` header (API key / Bearer token), keep it **out** of the `.sdscreen` file and send it via `--secret` or `PUT /api/custom-screens/{id}/secrets`.
- **Physical size & FOV**: default AR canvas FOV is `±60°` yaw × `±30°` pitch (default viewing distance `2.2m`), with a **mandatory unobstructed center-clear zone** (`正前方`, `|yaw| <= 20°`, `pitch ∈ [-10°, +12°]`) that widgets must never overlap. Compact peripheral strips/cards (`widthM: 0.6–0.9`, `heightM: 0.22–0.35`) fit easily above/below `正前方` (`pitch ≈ +16°..+24°` or `-16°..-24°`) or on the side wings (`|yaw| >= 32°`).

### 2. Author the `.sdscreen` Package
Write valid UTF-8 JSON (`<= 64 KB`) using [references/sdscreen-schema.md](references/sdscreen-schema.md). Key rules:
- `format` must be `"spatialdock.screen/1"`; `id` must match `^[a-z0-9-]{3,40}$` (never reuse built-in IDs `agent-limits`, `weather`, `stocks`).
- `version` must be strict SemVer (`"1.0.0"`).
- Every `{{source.path}}` referenced in `root` must be declared in `sources` — **including `clock`** (`"clock": {"type": "clock"}`).
- Templates are purely declarative and **outline-only**: no `script` nodes, no JS expressions, and no `fill`/`bg`/`color` fields.
- Max **64 nodes**, max nesting **depth 6** (`root` = depth 1).
- Supported `text.tone`: `"g100"`, `"g72"` (default), `"g48"`, `"g24"`.
- Supported `text.size`: `10`, `12` (default), `24`.
- Supported filters: `round`, `fixed[:0..6]`, `percent`, `bytes`, `upper`, `truncate[:1..200]`, `countdown`.

Minimal local example:
```json
{
  "format": "spatialdock.screen/1",
  "id": "dev-pulse",
  "name": "开发脉搏",
  "author": "user",
  "version": "1.0.0",
  "description": "CPU、时钟与待办首条",
  "tags": ["system", "todo"],
  "size": { "widthM": 0.9, "heightM": 0.22 },
  "sources": {
    "sys": { "type": "system" },
    "clock": { "type": "clock" },
    "todos": { "type": "todos" }
  },
  "root": {
    "type": "column",
    "gap": 4,
    "children": [
      {
        "type": "row",
        "gap": 8,
        "align": "center",
        "children": [
          { "type": "text", "text": "{{clock.hh}}:{{clock.mm}}", "size": 24, "tone": "g100" },
          { "type": "metric", "label": "CPU", "value": "{{sys.cpuPercent | round}}", "unit": "%" },
          { "type": "spark", "values": "{{sys.cpuHistory}}", "flex": 1 }
        ]
      },
      { "type": "text", "text": "NEXT: {{todos.0.title | truncate:24}}", "size": 12, "tone": "g72", "visibleIf": "{{todos.0.title}}" }
    ]
  }
}
```

### 3. Validate Locally First
Run the bundled CLI validator before touching SpatialDock Panel:
```bash
python3 scripts/spatialdock_widget.py validate path/to/widget.sdscreen
```
- Exits `0` if valid, `1` with exact error messages if invalid. Pass `--json` for structured output.
- If an `Authorization` header was accidentally left inside `sources.<name>.headers`, `validate` rejects it. Strip it automatically with `--fix-strip-auth`:
  ```bash
  python3 scripts/spatialdock_widget.py validate path/to/widget.sdscreen --fix-strip-auth
  ```

### 4. Handle API Keys Securely
**NEVER** commit or store `Authorization` values inside `.sdscreen` JSON:
- `POST /api/custom-screens` strips any `headers.Authorization` on install, and `GET /api/custom-screens/{id}/export` / `GET /api/state` never expose secrets.
- Always store API keys separately in Panel's local `0600` `secrets.json` via `PUT /api/custom-screens/{id}/secrets` **after** installing the package.
- With the CLI, pass `--secret <sourceName>="<AuthorizationValue>"` on `upload` or `preview`:
  ```bash
  python3 scripts/spatialdock_widget.py upload widget.sdscreen --secret api="Bearer $API_TOKEN" --place
  ```

### 5. Check Running Panel, Upload & Place in FOV
Verify Panel is reachable (default `http://127.0.0.1:28420`, override with `--url` if testing on another port):
```bash
python3 scripts/spatialdock_widget.py list
```
Upload and automatically place onto an unused non-overlapping spot inside the active FOV (`±fovYawMaxDeg × ±fovPitchMaxDeg`, default `±60° × ±30°`, `slot: "free"`) and outside `正前方`:
```bash
python3 scripts/spatialdock_widget.py upload widget.sdscreen --place
```
Or specify explicit coordinates / distance:
```bash
python3 scripts/spatialdock_widget.py upload widget.sdscreen --place --yaw 0 --pitch 18 --distance 2.2
```
You can also reposition an already-installed widget anytime:
```bash
python3 scripts/spatialdock_widget.py place widget-id --yaw 28 --pitch 18 --distance 2.2
```
And remove one with:
```bash
python3 scripts/spatialdock_widget.py delete widget-id
```

### 6. Verify Preview & Live Data
Always verify that every data source fetches cleanly and bindings resolve instead of rendering `--`:
```bash
python3 scripts/spatialdock_widget.py preview widget-id
# Or install/update and preview directly from file:
python3 scripts/spatialdock_widget.py preview widget.sdscreen
```
Check:
1. `errors` array is empty (no HTTP 4xx/5xx, timeout, non-JSON MIME, or >256 KB response).
2. Expected keys exist in `data.<source>` with matching types (`spark` receives a finite number array; `bar` receives `0..1`; `list` receives an array).
3. Simulated rendered values match intent without `--` fallbacks on critical fields.
4. `list` shows the placed screen inside FOV bounds.
