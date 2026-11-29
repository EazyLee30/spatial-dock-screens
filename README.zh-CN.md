<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="README.zh-TW.md">繁體中文</a></p>
<p align="center">
  <a href="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml"><img src="https://github.com/EazyLee30/spatial-dock-screens/actions/workflows/validate.yml/badge.svg" alt="校验"></a>
  <a href="https://spatial-dock.eazylee.si/gallery"><img src="https://img.shields.io/badge/gallery-spatial--dock.eazylee.si-brightgreen" alt="SpatialDock 分享广场"></a>
  <a href="skills/spatialdock-widget/SKILL.md"><img src="https://img.shields.io/badge/agent%20skill-spatialdock--widget-orange" alt="Agent 开发技能"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/screens-CC%20BY%204.0-green" alt="CC BY 4.0"></a>
  <a href="https://github.com/EazyLee30/spatial-dock-panel"><img src="https://img.shields.io/badge/for-SpatialDock%20Panel-blue" alt="适用于 SpatialDock Panel"></a>
</p>

# SpatialDock Screens · 屏幕商店

**大家为头部周围的空间做的屏幕。**

这里是 [SpatialDock Panel](https://github.com/EazyLee30/spatial-dock-panel) 的屏幕商店。每块屏幕是一个 `.sdscreen` 文件：一份由文字、数值、进度条、曲线、列表和图标组成的小型 JSON 模板，绑定本地数据或一个 JSON 地址。眼镜只负责按模板绘制，分享的屏幕不会执行任何代码。

在 SpatialDock Panel 里打开「屏幕商店」，或直接访问 **[社区分享广场](https://spatial-dock.eazylee.si/gallery)** 在线浏览、实时预览、上传分享并一键安装 **整套空间布局模版（`.sdtemplate`）** 与 **单个屏幕小组件（`.sdscreen`）**。

### 用 AI Agent 开发小组件（`spatialdock-widget` 技能）

想让 **Codex** 或 **Claude Code** 自动按规范编写、校验、预览并上传 `.sdscreen` 小组件到本机 Panel？本仓库已自带开源技能 [`skills/spatialdock-widget/`](skills/spatialdock-widget/SKILL.md)：

```bash
cp -R skills/spatialdock-widget ~/.agents/skills/spatialdock-widget   # Codex
cp -R skills/spatialdock-widget ~/.claude/skills/spatialdock-widget   # Claude Code
```

在对话框里对 Agent 描述你想要的小组件即可，或手动调用脚本：

```bash
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py validate my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py preview  my-widget.sdscreen
python3 skills/spatialdock-widget/scripts/spatialdock_widget.py upload   my-widget.sdscreen
```

### Awesome SpatialDock 精选区

| 名称 | 类型 | 亮点 | 链接 |
| --- | --- | --- | --- |
| **专注开发工作舱** | 整套空间模版 | 无遮挡正前净空（`±60°×±30°`），待办 + Codex + Deck + 状态条 | [去 Gallery 预览](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **极客多屏监控台** | 整套空间模版 | 天气曲线 + 系统一览 + 顶部 AI 额度监控 + 紧凑 Deck | [去 Gallery 预览](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| **极简心流专注模式** | 整套空间模版 | 顶部时钟/CPU 细条 + 左侧待办前三 + 下方 Deck | [去 Gallery 预览](https://spatial-dock.eazylee.si/gallery?tab=templates) |
| [`system-glance`](screens/system-glance) | 单个屏幕 | 大号时钟、CPU % 与 30 点曲线、内存及实时网速 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=system-glance) |
| [`todo-top3`](screens/todo-top3) | 单个屏幕 | 精简列出前三项高优先级待办 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=todo-top3) |
| [`weather-strip`](screens/weather-strip) | 单个屏幕 | Open-Meteo 实时气温与 6 小时走势折线 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-strip) |
| [`world-time-globe`](screens/world-time-globe) | 单个屏幕 | 全球多时区世界时钟：主城大字、25 城自动夏令时与昼夜晨昏线模式 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=world-time-globe) |
| [`weather-3d-diorama`](screens/weather-3d-diorama) | 单个屏幕 | Sprite-Stacking 3D 体素天气雕塑、12 小时温度走势与三日预报 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-3d-diorama) |
| [`weather-spatial-window`](screens/weather-spatial-window) | 单个屏幕 | 空间模拟十字格窗/拱形天窗/落地宽窗，实时透视窗外 3D 天气与雨雪 | [在 Gallery 查看](https://spatial-dock.eazylee.si/gallery?q=weather-spatial-window) |

欢迎把你搭配好的工作空间模版或小组件分享到社区交流展示！

### 分享你做的屏幕或模版

- **在线广场直传（免 PR）：** 前往 **[spatial-dock.eazylee.si/gallery](https://spatial-dock.eazylee.si/gallery)**，支持整套 `.sdtemplate` 与单个 `.sdscreen` 上传、在线绿色单色 HUD 实时预览与一键发送到本地控制端（自动拦截密钥字段）。
- **GitHub Pull Request 长期收录：**
  1. 在 **Screen Studio** 或使用 **`spatialdock-widget`** 技能做好屏幕。
  2. 点「分享」（控制端会自动剔除认证头等私密信息）。
  3. 在 `screens/<id>/` 下补上 `preview.png`（480 × 352）和一份简短的 `README.md`。
  4. 提交 Pull Request。CI 会用与控制端完全一致的 Rust 校验器严格检查。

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
