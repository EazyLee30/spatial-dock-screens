<p align="center"><a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>繁體中文</strong></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="驗證"></a>
  <a href="https://spatial-dock.eazylee.si/gallery"><img src="https://img.shields.io/badge/gallery-spatial--dock.eazylee.si-brightgreen" alt="SpatialDock 分享廣場"></a>
  <a href="skills/spatialdock-widget/SKILL.md"><img src="https://img.shields.io/badge/agent%20skill-spatialdock--widget-orange" alt="Agent 開發技能"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC%20BY%204.0-green" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock%20Panel-blue" alt="適用於 SpatialDock Panel"></a>
</p>

# SpatialDock Screens · 螢幕商店

**大家為頭部周圍的空間所做的螢幕。**

這裡是 [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel) 的螢幕商店。每塊螢幕是一個 `.sdscreen` 檔案：一份由文字、數值、進度條、曲線、清單與圖示組成的小型 JSON 範本，綁定本機資料或一個 JSON 網址。眼鏡只負責依範本繪製，分享的螢幕不會執行任何程式碼。

在 SpatialDock Panel 中開啟「螢幕商店」，或直接造訪 **[社群分享廣場](https://spatial-dock.eazylee.si/gallery)** 線上瀏覽、即時預覽、上傳分享並一鍵安裝 **整套空間佈局範本（`.sdtemplate`）** 與 **單塊螢幕小工具（`.sdscreen`）**。

### 用 AI Agent 開發小工具（`spatialdock-widget` 技能）

想讓 **Codex** 或 **Claude Code** 自動依規範撰寫、驗證、預覽並上傳 `.sdscreen` 小工具到本機 Panel？本倉庫已內建開源技能 [`skills/spatialdock-widget/`](skills/spatialdock-widget/SKILL.md)：

```bash
cp -R skills/spatialdock-widget ~/.agents/skills/spatialdock-widget   # Codex
cp -R skills/spatialdock-widget ~/.claude/skills/spatialdock-widget   # Claude Code
```

在對話框裡對 Agent 描述你想要的小工具即可，或手動呼叫腳本：

```bash
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py validate my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py preview  my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py upload   my-widget.sdscreen
```

### Awesome SpatialDock 精選區

| 名稱 | 類型 | 亮點 | 連結 |
| --- | --- | --- | --- |
| **專注開發工作艙** | 整套空間範本 | 無遮擋正前淨空（`±60°×±30°`），待辦 + Codex + Deck + 狀態條 | [去 Gallery 預覽](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **極客多螢幕監控台** | 整套空間範本 | 天氣曲線 + 系統一覽 + 頂部 AI 額度監控 + 緊湊 Deck | [去 Gallery 預覽](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **極簡心流專注模式** | 整套空間範本 | 頂部時鐘/CPU 細條 + 左側待辦前三 + 下方 Deck | [去 Gallery 預覽](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| [`system-glance`](screens/system-glance) | 單塊螢幕 | 大字時鐘、CPU % 與 30 點曲線、記憶體及即時網速 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=system-glance) |
| [`todo-top3`](screens/todo-top3) | 單塊螢幕 | 精簡列出前三項高優先順序待辦 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=todo-top3) |
| [`weather-strip`](screens/weather-strip) | 單塊螢幕 | Open-Meteo 即時氣溫與 6 小時走勢折線 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-strip) |
| [`world-time-globe`](screens/world-time-globe) | 單塊螢幕 | 全球多時區世界時鐘：主城大字、25 城自動夏令時與晝夜晨昏線模式 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=world-time-globe) |
| [`weather-3d-diorama`](screens/weather-3d-diorama) | 單塊螢幕 | Sprite-Stacking 3D 體素天氣雕塑、12 小時溫度走勢與三日預報 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-3d-diorama) |
| [`weather-spatial-window`](screens/weather-spatial-window) | 單塊螢幕 | 空間模擬十字格窗/拱形天窗/落地寬窗，即時透視窗外 3D 天氣與雨雪 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-spatial-window) |

歡迎把你搭配好的工作空間範本或小工具分享到社群交流展示！

### 分享你做的螢幕或範本

- **線上廣場直傳（免 PR）：** 前往 **[spatial-dock.eazylee.si/gallery](https://spatial-dock.eazylee.si/gallery)**，支援整套 `.sdtemplate` 與單個 `.sdscreen` 上傳、線上綠色單色 HUD 即時預覽與一鍵傳送到本機控制端（自動攔截金鑰欄位）。
- **GitHub Pull Request 長期收錄：**
  1. 在 **Screen Studio** 或使用 **`spatialdock-widget`** 技能做好螢幕。
  2. 按「分享」（控制端會自動剔除認證標頭等私密資訊）。
  3. 在 `screens/<id>/` 下補上 `preview.png`（480 × 352）與一份簡短的 `README.md`。
  4. 提交 Pull Request。CI 會以與控制端完全一致的 Rust 驗證器嚴格檢查。

```
screens/
  weather-strip/
    screen.sdscreen
    preview.png
    README.md
```

### 規則

- 最多 64 個節點、6 層巢狀、64 KB、4 個資料來源。
- JSON 網址必須是 `https://`（或 `http://localhost`），只接受 JSON 回應，最快 60 秒更新一次。
- 不要放 API 金鑰。使用者安裝後在本機自行填寫。
- 範本只用描邊：黑底上的綠色線條與文字。

### 授權

除非螢幕本身的 README 另有說明，本倉庫中的螢幕皆以 [CC BY 4.0](LICENSE) 分享。
