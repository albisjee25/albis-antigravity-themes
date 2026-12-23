# Albis Antigravity Themes · Antigravity 自定义主题皮肤合集

两套面向 **Google Antigravity**（App `v2.42.0+` / CLI `v1.6.1+`）自研的深浅双模式动态主题皮肤，包含可直接安装的成品插件包与两套主题使用的全部壁纸原画、精灵序列图及预览素材。

Two paired **Dark & Light** custom UI themes for **Google Antigravity**, shipping ready-to-install plugin bundles (with animated SVG wallpapers, composer companions, and model-reactive hooks) plus all source artwork and sprite assets.

---

## 主题一览 · Themes

| 主题预设名 (`Preset`) | 风格与核心特性 | 插件目录 | 独立 ZIP 下载 |
| :--- | :--- | :--- | :--- |
| **Starlight Neko** (`v1.1.0`) | 深浅双模式古希腊星域动态壁纸（Home / Chat 独立分镜 + 向量对齐流星）+ 27 帧赛璐璐猫娘「哈基米」与 4 形态贝塞尔变形小精灵 | [`plugins/starlight-neko-theme`](./plugins/starlight-neko-theme) | [starlight-neko-theme-v1.1.0.zip](https://github.com/albisjee25/albis-antigravity-themes/releases/download/v1.1.1/starlight-neko-theme-v1.1.0.zip) (`660 KB`) |
| **Dragon Ball Z** (`v1.1.1`) | 深浅双模式 `768×432` 高清细像素风；首页七龙珠召唤动态神龙（赤红眼眸缓闪 + 云后盘身微浮）；4 大拳皇风对话动态场景新对话随机不连重；Hook 联动龙珠大魔小悟空随单模型及 Orchestrator 规划/执行双阶段实时变身（常态 / 超赛 1 / 超赛 2 / 超赛 3），并内置前台会话锁隔离后台任务/子 Agent 干扰 | [`plugins/dragonball-pixel-theme`](./plugins/dragonball-pixel-theme) | [dragonball-pixel-theme-v1.1.1.zip](https://github.com/albisjee25/albis-antigravity-themes/releases/download/v1.1.1/dragonball-pixel-theme-v1.1.1.zip) (`4.9 MB`) |

---

## 效果预览 · Previews

### 1. Starlight Neko（深 / 浅双模式 × 27 帧逐帧哈基米 + 变形精灵）

| 深色主页 · 银河星夜峡谷 | 浅色主页 · 晴空暖粉云谷 |
| :---: | :---: |
| ![Starlight Neko Dark Home](./assets/starlight-neko/previews/home-dark.png) | ![Starlight Neko Light Home](./assets/starlight-neko/previews/home-light.png) |

| 对话页 · 输入框上方哈基米与胖星星伴飞 | 侧边栏展开适配（防裁切校验） |
| :---: | :---: |
| ![Starlight Neko Dark Chat](./assets/starlight-neko/previews/chat-dark.png) | ![Starlight Neko Sidebar Home](./assets/starlight-neko/previews/home-dark-sidebar.png) |

### 2. Dragon Ball Z（七龙珠召唤神龙 × 4 大随机动态场景 × 模型联动小悟空）

| 深色主页 · 七龙珠召唤神龙 | 浅色主页 · 暖纸底色与逆遮罩补偿 |
| :---: | :---: |
| ![Dragon Ball Z Dark Home](./assets/dragonball-z/previews/home-dark.png) | ![Dragon Ball Z Light Home](./assets/dragonball-z/previews/home-light.png) |

| 对话页 · 天下第一武道大会 + 超赛 3 小悟空 | 场景 1 · 天下第一武道大会（双帧看台欢呼） |
| :---: | :---: |
| ![Dragon Ball Z Dark Chat](./assets/dragonball-z/previews/chat-dark.png) | ![Tenkaichi Budokai](./assets/dragonball-z/previews/scene-budokai-dark.png) |

| 场景 2 · 那美克星雷暴 | 场景 3 · 沙鲁游戏擂台（ZTV 现场直播） |
| :---: | :---: |
| ![Stormy Namek](./assets/dragonball-z/previews/scene-namek-dark.png) | ![Cell Games ZTV Live](./assets/dragonball-z/previews/scene-cell-dark.png) |

| 场景 4 · 界王神界（三层云海视差） | 细像素局部放大（768×432 硬边像素） |
| :---: | :---: |
| ![Kaioshin Realm](./assets/dragonball-z/previews/scene-kaioshin-dark.png) | ![Shenron HD-Pixel Zoom](./assets/dragonball-z/previews/zoom-shenron.png) |

**Dragon Ball Z 模型联动对照**：
- `Hydrogen` / 默认 → **常态小悟空**
- `Helium` → **超级赛亚人 1**
- `Neon` → **超级赛亚人 2**（环绕短闪电）
- `Carbon` → **超级赛亚人 3**（及腰金色长发 + 环绕短闪电）
- 切换单模型或开启 **Orchestrator** 规划 / 执行双阶段交接时，自动播放 12 组定向变身动画，并循环释放 **龟派气功**、**瞬间移动** 与 **元气弹**。

---

## 快速安装 · Quick Install

### 方式一：Antigravity CLI 一键安装（推荐 / Recommended）

已安装 `agy` CLI 时，直接复制运行即可（装完会自动同步到 Antigravity 桌面端 App）：

```bash
# 安装 Starlight Neko 主题
agy plugin install https://github.com/albisjee25/albis-antigravity-themes/tree/main/plugins/starlight-neko-theme

# 安装 Dragon Ball Z 主题
agy plugin install https://github.com/albisjee25/albis-antigravity-themes/tree/main/plugins/dragonball-pixel-theme
```

### 方式二：下载 ZIP 解压即用（无需命令行 / Desktop App Manual Install）

如果你只用 Antigravity 桌面端、不想敲命令：

1. 前往 [**Releases 页面**](https://github.com/albisjee25/albis-antigravity-themes/releases/latest) 下载对应主题的 `.zip` 压缩包：
   - `starlight-neko-theme-v1.1.0.zip`
   - `dragonball-pixel-theme-v1.1.1.zip`
2. 双击解压得到 `starlight-neko-theme/` 或 `dragonball-pixel-theme/` 文件夹。
3. 将解压后的整个文件夹放进 Antigravity 全局插件目录：
   - **macOS / Linux**：`~/.gemini/config/plugins/`（macOS 在 Finder 按 `Cmd + Shift + G`，粘贴 `~/.gemini/config/plugins` 回车即可直达）
   - **Windows**：`%USERPROFILE%\.gemini\config\plugins\`（文件资源管理器地址栏粘贴回车即可直达）

### 方式三：克隆仓库按需复制

```bash
git clone https://github.com/albisjee25/albis-antigravity-themes.git
cp -R albis-antigravity-themes/plugins/starlight-neko-theme ~/.gemini/config/plugins/
cp -R albis-antigravity-themes/plugins/dragonball-pixel-theme ~/.gemini/config/plugins/
```

---

## 启用与切换 · How to Apply

Antigravity 安装主题插件后**不会自动替换你当前的主题**，请手动启用一次：

1. 打开 Antigravity App，点击左侧栏 **Plugins → Installed**，点进 **Starlight Neko** 或 **Dragon Ball Z**，在 **Themes** 卡片上点击 **Apply**（新开对话或切回 Home 即可看到动态壁纸）；
2. 或直接在 **Settings > Appearance > Preset** 下拉菜单中随时切换 **Starlight Neko** / **Dragon Ball Z** / `Default`（深色与浅色模式自动配对）。

> **Dragon Ball Z 动态联动说明**：每次新对话随机切场景与随模型切变身由零依赖的 Python 3 钩子脚本（`hooks.json` → `scripts/sync_theme_state.py`）驱动。macOS / Linux 开箱即用；若 Windows 电脑未安装 `python3` 到 `PATH`，钩子会自动静默跳过、不影响正常对话，主题仍以默认的「天下第一武道大会 + 常态小悟空」稳定显示。

---

## 仓库目录与图片素材 · Repository Layout

```text
albis-antigravity-themes/
├── plugins/                     # 可直接安装的两套主题插件成品包（均通过 agy plugin validate --strict）
│   ├── starlight-neko-theme/    # v1.1.0（深浅主题 JSON + 7 个内嵌动态 SVG）
│   └── dragonball-pixel-theme/  # v1.1.1（深浅主题 JSON + 47 个 SVG + hooks.json 状态联动脚本）
├── assets/                      # 两套主题用到的全部图片素材与预览图
│   ├── starlight-neko/
│   │   ├── wallpapers/          # 深浅古希腊星域壁纸原画
│   │   ├── sprites/             # 哈基米立绘、4 套动作序列原图、侧跑人偶卡与去背 WebP 条带
│   │   └── previews/            # 深浅主页与聊天页实机预览图
│   └── dragonball-z/
│       ├── wallpapers/          # 神龙召唤原画、4 大场景原画与解说员/ZTV 精灵原图
│       ├── sprites/             # 大魔迷你小悟空 4 形态 2×4 原图与 152×152 透明精灵条带
│       └── previews/            # 深浅主页、4 大场景与细像素局部放大预览图
└── LICENSE                      # MIT License（附龙珠同人非商用说明）
```

---

## 许可与致谢 · License

主题配置、SVG 动画编排与 Hook 脚本采用 [MIT License](./LICENSE) 开源。`Dragon Ball Z` 主题为非商用个人同人定制皮肤，相关角色与世界观版权归 Bird Studio / Shueisha / Toei Animation 所有。
