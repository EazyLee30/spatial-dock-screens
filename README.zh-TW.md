<p align="center"><a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>繁體中文</strong></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="驗證"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC_BY_4.0-40ff5e?style=flat-square&labelColor=0b120d" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock_Panel-40ff5e?style=flat-square&labelColor=0b120d" alt="適用於 SpatialDock Panel"></a>
</p>

# SpatialDock Screens · 螢幕商店

**大家為頭部周圍的空間所做的螢幕。**

這裡是 [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel) 的螢幕商店。每塊螢幕是一個 `.sdscreen` 檔案：一份由文字、數值、進度條、曲線、清單與圖示組成的小型 JSON 範本，綁定本機資料或一個 JSON 網址。眼鏡只負責依範本繪製，分享的螢幕不會執行任何程式碼。

在 SpatialDock Panel 中開啟「螢幕商店」，即可一鍵瀏覽與安裝。

### 分享你做的螢幕

1. 在 **Screen Studio** 中做好螢幕，確認即時預覽。
2. 按「分享」。控制端會儲存檔案，並開啟一個已填好內容的 GitHub 頁面。
3. 在 `screens/<id>/` 下補上 `preview.png`（480 × 352，使用控制端的預覽截圖）與一份簡短的 `README.md`。
4. 提交 Pull Request。CI 會以與控制端相同的規則檢查檔案，維護者審核後合併。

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
