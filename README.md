<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC_BY_4.0-40ff5e?style=flat-square&labelColor=0b120d" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock_Panel-40ff5e?style=flat-square&labelColor=0b120d" alt="For SpatialDock Panel"></a>
</p>

# SpatialDock Screens

**Screens people made for the space around their heads.**

This is the screen store for [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel). Each screen is one `.sdscreen` file: a small JSON template of text, metrics, bars, sparklines, lists and icons, bound to local data or a JSON URL. The glasses only draw the template; shared screens never run code.

Open **Screen Store** in SpatialDock Panel to browse and install them in one click.

### Share your own screen

1. Build it in **Screen Studio** and check the live preview.
2. Choose **Share**. The panel saves the file and opens a GitHub page with it already filled in.
3. Add `preview.png` (480 × 352, taken from the panel's preview) and a short `README.md` next to it under `screens/<id>/`.
4. Open a pull request. CI checks the file against the same rules the panel uses; a maintainer reviews and merges it.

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
