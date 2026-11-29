<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://spatial-dock.eazylee.si/gallery"><img src="https://img.shields.io/badge/gallery-spatial--dock.eazylee.si-brightgreen" alt="SpatialDock Gallery"></a>
  <a href="skills/spatialdock-widget/SKILL.md"><img src="https://img.shields.io/badge/agent%20skill-spatialdock--widget-orange" alt="Agent Skill"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC%20BY%204.0-green" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock%20Panel-blue" alt="For SpatialDock Panel"></a>
</p>

# SpatialDock Screens

**Screens people made for the space around their heads.**

This is the screen store for [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel). Each screen is one `.sdscreen` file: a small JSON template of text, metrics, bars, sparklines, lists and icons, bound to local data or a JSON URL. The glasses only draw the template; shared screens never run code.

Open **Screen Store** in SpatialDock Panel, or visit the **[Community Gallery](https://spatial-dock.eazylee.si/gallery)** to browse, preview, upload, and one-click install both **full Workspace Templates** (`.sdtemplate`) and **individual Screens** (`.sdscreen`).

### Build with Coding Agents (`spatialdock-widget` Skill)

Want **Codex** or **Claude Code** to author, validate, preview, and deploy custom `.sdscreen` screens straight to your Panel? This repo bundles [`skills/spatialdock-widget/`](skills/spatialdock-widget/SKILL.md):

```bash
cp -R skills/spatialdock-widget ~/.agents/skills/spatialdock-widget   # Codex
cp -R skills/spatialdock-widget ~/.claude/skills/spatialdock-widget   # Claude Code
```

Prompt your agent, or run the helper script directly:

```bash
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py validate my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py preview  my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py upload   my-widget.sdscreen
```

### Awesome SpatialDock

| Item | Type | Highlights | Link |
| --- | --- | --- | --- |
| **Focus Dev Cockpit** | Workspace Template | Unobstructed center (`±60°×±30°`), Todo + Codex + Deck + Status | [Open in Gallery](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **Dual-HUD Maker Desk** | Workspace Template | Weather + System Glance + Top AI Limits + Compact Deck | [Open in Gallery](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **Minimalist Deep Work** | Workspace Template | Top Clock/CPU bar + Left Top-3 Todo + Compact Deck | [Open in Gallery](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| [`system-glance`](screens/system-glance) | Screen | Live clock, CPU % + sparkline, RAM & network TX/RX | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=system-glance) |
| [`todo-top3`](screens/todo-top3) | Screen | Top 3 priority todos in a compact peripheral wing | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=todo-top3) |
| [`weather-strip`](screens/weather-strip) | Screen | Open-Meteo temperature & 6-hour sparkline | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=weather-strip) |
| [`world-time-globe`](screens/world-time-globe) | Screen | Multi-timezone world clock with 25-city auto DST & solar horizon mode | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=world-time-globe) |
| [`weather-3d-diorama`](screens/weather-3d-diorama) | Screen | Sprite-Stacking 3D voxel weather sculpture with 12-hour trend & 3-day forecast | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=weather-3d-diorama) |
| [`weather-spatial-window`](screens/weather-spatial-window) | Screen | Simulated casement/arch/panorama spatial window with live 3D weather, rain streaks & sill snow | [Browse Screen](https://spatial-dock.eazylee.si/gallery?q=weather-spatial-window) |

### Share your own screen or template

- **Instant web upload (no PR needed):** Submit any `.sdtemplate` workspace bundle or `.sdscreen` widget at **[spatial-dock.eazylee.si/gallery](https://spatial-dock.eazylee.si/gallery)** with live visual preview and zero secrets retained.
- **GitHub Pull Request:**
  1. Build in **Screen Studio** or via **`spatialdock-widget`**.
  2. Choose **Share** (the panel strips API secrets and pre-fills a submission).
  3. Add `preview.png` (480 × 352) and a short `README.md` under `screens/<id>/`.
  4. Open a pull request. CI validates the package using the exact same Rust validator shipped in SpatialDock Panel.

```
screens/
  weather-strip/
    screen.sdscreen
    preview.png
    README.md
```

### Rules

- At most 64 nodes, 6 levels deep, 64 KB, and 4 data sources.
- JSON URLs must be `https://` (or `http://localhost`), JSON responses only, refreshed every 60 seconds at most.
- No API keys. Users add their own keys locally after installing.
- Templates are outline-only: green lines and text on black.

### License

Screens in this repository are shared under [CC BY 4.0](LICENSE) unless their README says otherwise.
