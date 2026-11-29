<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="README.zh-TW.md">繁體中文</a></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="校验"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC_BY_4.0-40ff5e?style=flat-square&labelColor=0b120d" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock_Panel-40ff5e?style=flat-square&labelColor=0b120d" alt="适用于 SpatialDock Panel"></a>
</p>

# SpatialDock Screens · 屏幕商店

**大家为头部周围的空间做的屏幕。**

这里是 [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel) 的屏幕商店。每块屏幕是一个 `.sdscreen` 文件：一份由文字、数值、进度条、曲线、列表和图标组成的小型 JSON 模板，绑定本地数据或一个 JSON 地址。眼镜只负责按模板绘制，分享的屏幕不会执行任何代码。

在 SpatialDock Panel 里打开「屏幕商店」，即可一键浏览和安装。

### 分享你做的屏幕

1. 在 **Screen Studio** 里做好屏幕，确认实时预览。
2. 点「分享」。控制端会保存文件，并打开一个已经填好内容的 GitHub 页面。
3. 在 `screens/<id>/` 下补上 `preview.png`（480 × 352，用控制端的预览截图）和一份简短的 `README.md`。
4. 提交 Pull Request。CI 会用和控制端相同的规则检查文件，维护者审核后合并。

```
screens/
  weather-strip/
    screen.sdscreen
    preview.png
    README.md
```

### 规则

- 最多 64 个节点、6 层嵌套、64 KB、4 个数据源。
- JSON 地址必须是 `https://`（或 `http://localhost`），只接受 JSON 响应，最快 60 秒刷新一次。
- 不要放 API 密钥。用户安装后在本机自己填写。
- 模板只用描边：黑底上的绿色线条和文字。

### 许可

除非屏幕自己的 README 另有说明，本仓库中的屏幕均以 [CC BY 4.0](LICENSE) 共享。
