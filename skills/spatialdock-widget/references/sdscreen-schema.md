# `.sdscreen` Schema & SpatialDock Panel API Reference

Authoritative reference derived from `desktop-rust/src/sdscreen.rs`, `custom.rs`, `protocol.rs`, `server.rs`, `glasses-aiui/lib/custom-screen.js`, and `packages/protocol/icons.json`.

---

## 1. Package Limits & Top-Level Fields

- **Encoding & Size**: UTF-8 JSON, `<= 65,536` bytes (64 KB) for both raw file and compact JSON.
- **Node Tree Limits**: `<= 64` total nodes, max nesting depth `<= 6` (`root` is depth 1).
- **Sources Limit**: `<= 4` sources per package.
- **Allowed Top-Level Keys** (unknown keys are rejected):

| Key | Required | Constraints |
| --- | --- | --- |
| `format` | Yes | Exact string `"spatialdock.screen/1"` |
| `id` | Yes | `^[a-z0-9-]{3,40}$` (`agent-limits`, `weather`, `stocks` are reserved built-ins) |
| `name` | Yes | Non-empty string, `<= 24` chars, no control chars |
| `author` | Yes | Non-empty string, `<= 40` chars, no control chars |
| `version` | Yes | Strict SemVer 2.0.0 (`MAJOR.MINOR.PATCH[-pre][+build]`, `<= 64` chars) |
| `description` | No | String, `<= 120` chars, no control chars |
| `tags` | No | Array of `<= 6` non-empty strings, each `<= 16` chars |
| `size` | Yes | `{ "widthM": 0.2..2.0, "heightM": 0.1..1.5 }` (no extra keys) |
| `sources` | No | Object of `<= 4` source specs; key `^[A-Za-z_][A-Za-z0-9_]{0,23}$`, not `"item"` |
| `root` | Yes | Root UI node object |

---

## 2. Physical Size & FOV Geometry

SpatialDock places tangent screens in 3D space at `(yawDeg, pitchDeg, distanceM)`:
- `distanceM` ∈ `[0.8, 4.0]` (default `2.2`), `widthM` ∈ `[0.2, 2.0]`, `heightM` ∈ `[0.1, 1.5]`
- Angular half-extents:
  - `halfW = atan((widthM / 2) / distanceM) * 180 / π`
  - `halfH = atan((heightM / 2) / distanceM) * 180 / π`
- **Strict FOV bounds & mandatory center-clear no-occlusion** (`layout.fovYawMaxDeg` default `60°`, `layout.fovPitchMaxDeg` default `30°`):
  - `yawDeg - halfW >= -fovYawMaxDeg` and `yawDeg + halfW <= +fovYawMaxDeg`
  - `pitchDeg - halfH >= -fovPitchMaxDeg` and `pitchDeg + halfH <= +fovPitchMaxDeg`
  - Must NOT strictly overlap the center-clear rectangle (`正前方`: `|yaw| < 20°`, `pitch ∈ (-10°, +12°)`, touching edges allowed).
- At `distanceM = 2.2m`:
  - Full `±30°` vertical span allows max `heightM = 2 * 2.2 * tan(30°) ≈ 2.54m` (capped at schema max `1.5m`); above/below `正前方` corridors (`+12°..+30°` = `18°`, `-30°..-10°` = `20°`) easily fit horizontal strips (`heightM <= 0.68m`) without occluding `正前方`.
  - Recommended aspect ratios:
    - Compact status/ticker strip: `widthM: 0.9, heightM: 0.22` (`±11.55° × ±2.86°` at `2.2m`, e.g. `pitchDeg: 18`)
    - Standard widget card: `widthM: 0.6–0.9, heightM: 0.30` (`±7.77°–11.55° × ±3.90°` at `2.2m`)
    - Side card (near `pitch = 0°`, `|yaw| >= 32°`): `widthM: 0.7–0.88, heightM: 0.50–0.63` (`±8.1°` halfH at `2.2m`)
- Default center-clear no-occlusion zone (`PUT /api/screens` rejects overlap with 400): `|yaw| <= 20°`, `pitch in [-10°, +12°]`.
- Max screens on canvas: **24** (`slot: "free"`, `snapDeg` ∈ `{2, 4, 8}`).

---

## 3. Data Sources (`sources`)

### Built-in & Local Sources (`{"type": "<name>"}` — no extra keys allowed)

| Type | Shape / Notable Fields |
| --- | --- |
| `system` | `{ sampledAt, cpuPercent, cpuCores, memUsedBytes, memTotalBytes, swapUsedBytes, loadAvg1, uptimeSecs, battery: { percent, charging } \| null, netRxBps, netTxBps, cpuHistory: number[] }` |
| `todos` | Array sorted incomplete-first: `[{ id, title, done, priority ("p1"\|"p2"\|"p3"), tag, note, source, updatedAt }]` |
| `codex` | `{ available, activeModel, summary: { running, waitingApproval, doneToday }, tasks: [{ id, title, prompt, status, cwd, source, progressText, lastOutput, logs, startedAt, updatedAt }] }` |
| `clock` | `{ hh, mm, date, weekday }` (rendered locally on glasses, e.g. `"19"`, `"05"`, `"11/29"`, `"周六"`; **must still be declared in `sources`**!) |
| `agents` | `{ codex: AgentQuota, claude: AgentQuota }` where `AgentQuota` = `{ available, reason?, plan?, fiveHour: { usedPercent, resetsAt, windowMinutes, stale? } \| null, weekly: ..., observedAt, source, stale? }` |
| `weather` | `{ city, tempC, feelsC, humidity, windKmh, code, isDay, textZh, icon, hourly: [{ t, tempC, pop }], daily: [{ d, maxC, minC, code, icon }], sunrise, sunset, observedAt, stale, reason }` |
| `stocks` | `{ quotes: [{ code, name, price, prevClose, change, changePct, spark: number[] }], observedAt, stale, reason }` |

### HTTP Source (`"type": "http"`)

```json
{
  "type": "http",
  "url": "https://api.example.com/status.json",
  "intervalSecs": 300,
  "headers": {
    "Accept": "application/json",
    "User-Agent": "MyWidget/1.0"
  }
}
```

- `url`: `https://...` anywhere, or `http://127.0.0.1...` / `http://localhost...` only (max 2048 chars, no whitespace/control chars, no `@` userinfo).
- `intervalSecs`: integer in `[60, 86400]`.
- `headers` (optional): ONLY `Accept` and `User-Agent` should appear in `.sdscreen` (`Authorization` is stripped on install and rejected by local validation; values `<= 1024` bytes, no control chars).
- Backend fetch rules: 10 s timeout, response MIME must be `application/json` or `*+json`, body `<= 256 KB`, redirects only to allowed URLs.
- **Secrets**: send `Authorization` separately via `PUT /api/custom-screens/{id}/secrets` (`{"<sourceName>": "Bearer ..."}`); persisted in `data_dir/secrets.json` (`0600`) and never exported or sent to glasses.

---

## 4. Template Bindings & Filters

- **Path syntax**: `{{source.path.0.field}}` — dot-separated `[A-Za-z0-9_-]+` segments only; no arithmetic, ternary, or nested `{{...}}`.
- **Single-binding fields** (entire string must be one `{{...}}`): `visibleIf`, `bar.value` (if string), `spark.values` (if string), `list.items`.
- **Text-binding fields** (free text with 0+ `{{...}}`): `text.text`, `metric.label`, `metric.value` (if string), `metric.unit`, `list.itemText`.
- **`list.itemText` scope**: `{{item}}` or `{{item.field}}` is allowed in addition to declared sources.
- **Missing / null values**: resolve to `--` in text, or falsy in `visibleIf` (empty arrays and `"--"` are also falsy).
- **Binding string limit**: `<= 400` chars.

| Filter | Arg | Example | Output |
| --- | --- | --- | --- |
| `round` | none | `{{sys.cpuPercent \| round}}` | `"23"` |
| `fixed` | `:0..6` (def `0`) | `{{item.price \| fixed:2}}` | `"3606.49"` |
| `percent` | none | `{{ratio \| percent}}` | `"85%"` |
| `bytes` | none | `{{sys.memUsedBytes \| bytes}}` | `"11.0 GB"` |
| `upper` | none | `{{item.tag \| upper}}` | `"DEV"` |
| `truncate` | `:1..200` (def `12`) | `{{todos.0.title \| truncate:16}}` | `"Complete M0…"` |
| `countdown` | none | `{{agents.codex.fiveHour.resetsAt \| countdown}}` | `"2h14m"` / `"3d"` / `"已重置"` |

---

## 5. Node Types, Tones & Built-in Icons

All nodes accept optional `flex` (`0..12`) and `visibleIf` (`"{{...}}"`). Unknown keys are rejected. Strictly **outline-only** (no `fill`, `bg`, `color`).

| `type` | Fields | Notes |
| --- | --- | --- |
| `row` | `gap?` (`0..64`, def `4`), `align?` (`start`\|`center`\|`end`), `children?` | Horizontal flex container |
| `column` | `gap?` (`0..64`, def `4`), `align?` (`start`\|`center`\|`end`), `children?` | Vertical flex container |
| `spacer` | *(none beyond `flex`/`visibleIf`)* | Flexible empty gap |
| `divider` | *(none beyond `flex`/`visibleIf`)* | `1px` `g24` vertical (in `row`) or horizontal line |
| `text` | `text` (req), `size?` (`10`\|`12`\|`24`), `tone?` (`g100`\|`g72`\|`g48`\|`g24`), `maxLines?` (`1..4`) | Defaults: `size: 12`, `tone: "g72"`, `maxLines: 1` |
| `metric` | `label?`, `value` (req, num or binding), `unit?` | 10px `g48` label above 24px `g100` value+unit |
| `bar` | `value` (req, `0..1` num or single binding), `segments?` (`1..40`) | `g24` outline + `g100` fill or segmented ticks |
| `spark` | `values` (req, `<= 60` nums or single binding) | `g72` polyline + `g100` latest dot |
| `icon` | `icon` (req, built-in icon ID) | 24×24 monochrome-green pixel icon |
| `list` | `items` (req, single binding), `itemText` (req, allows `item.*`) | Renders up to 6 rows (`12px`, `g72`) |

**Valid `text.tone` values**: `g100` (100% accent), `g72` (72% primary), `g48` (48% secondary), `g24` (24% subtle).

**Valid `icon` IDs** (`packages/protocol/icons.json`, 16 total):
`cursor`, `terminal`, `chrome`, `codex`, `wechat`, `notes`, `figma`, `finder`, `music`, `mic`, `todo`, `calendar`, `bolt`, `window`, `globe`, `sync`

---

## 6. SpatialDock Panel REST API (`http://127.0.0.1:28420`)

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/health` | `GET` | Server readiness, `version`, `port`, `dataDir`, `activeFeeds` |
| `/api/state` | `GET` | Full `DockSnapshot` (`layout.fovYawMaxDeg`, `layout.fovPitchMaxDeg`, `layout.snapDeg`, `screens`, `customScreens`) |
| `/api/custom-screens` | `GET` | List installed custom & built-in packages (`id`, `name`, `version`, `size`, `sources`, `hosts`, `builtin`, `hidden`, `valid`, `errors`, `secrets`) |
| `/api/custom-screens` | `POST` | Install/update `.sdscreen` JSON -> `{ ok, package, hosts, strippedAuthorization }` |
| `/api/custom-screens/{id}` | `DELETE` | Uninstall custom package & remove placed screens referencing it (`{ ok, removedScreens }`) |
| `/api/custom-screens/{id}` | `PATCH` | Toggle hidden state `{ "hidden": boolean }` |
| `/api/custom-screens/{id}/preview` | `POST` | One-shot source fetch & snapshot resolution -> `{ template, data, errors }` |
| `/api/custom-screens/{id}/export` | `GET` | Export `.sdscreen` JSON (with `Authorization` stripped) |
| `/api/custom-screens/{id}/secrets` | `PUT` | Set/delete HTTP `Authorization` secrets `{ "<source>": "<value>" \| null }` |
| `/api/screens` | `GET` | Get current placed `Screen[]` array |
| `/api/screens` | `PUT` | Replace `Screen[]` array (validates FOV bounds, max 24 screens) |

`Screen` entry for placing a custom widget (`kind: "custom"`):
```json
{
  "id": "scr-my-widget",
  "slot": "free",
  "kind": "custom",
  "title": "My Widget",
  "yawDeg": -24,
  "pitchDeg": 11,
  "distanceM": 2.2,
  "widthM": 0.9,
  "heightM": 0.22,
  "deckPageIndex": null,
  "noteText": null,
  "customId": "my-widget",
  "widgets": null
}
```
