# vox-director

[English](README.md) | [简体中文](README.zh-CN.md)

<p align="center">
  <img src="assets/logo.svg" alt="vox-director logo" width="96" height="96">
</p>

一个独立开源的 **Agent Skill** 与 **Antigravity 插件**，用于策划、制作和续改原创 **Vox 风格中文解说短片**。它强调用画面与动作承担解释（而非堆叠文字标题卡），并随附两个基于 FFmpeg 的核对脚本，支持全解码抽帧检查与无损时间轴增补校验。

> **声明**：`vox-director` 是受视觉新闻解说工艺启发的独立开源项目，与 Vox Media **无**隶属、赞助或背书关系。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 视觉参考

![参考分镜](skills/vox-director/references/moon-board.jpg)

*参考分镜板（`moon-board.jpg`）：问题钩子 → 实物证据 → 机制尺度 → 量化结论。图内含 NASA 阿波罗 14 号公有领域影像与月球激光测距数据（约 3.8 厘米/年），详情见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。*

## 适用场景

### 推荐使用
- **原创中文解说短片**：科普、新闻、地理、历史等题材，围绕一个值得拍的视觉变化纠正观众直觉。
- **在原片里无损补讲概念**：保留其余镜头、原声与节奏，在合适接点插入新镜头和同步旁白，并整体顺延后续字幕。
- **替换堆字画面**：把重复的大段标题换成可对照的图示、比例尺与运动证据，做到“去掉标题仍能看懂大部分内容”。
- **按镜头难度选实现**：根据画面需要选择 Python/Pillow/NumPy + FFmpeg、Remotion、交互式 HTML/SVG/Canvas 或真实三维渲染。

### 无需启用
- 指定使用旧拼贴模板或旧流水线生成。
- 单纯的转码、压缩或格式转换。
- 不涉及分镜、画面或视频导演的泛化概念问答。

## 仓库结构

```text
vox-director/
├── plugin.json                         # Antigravity 插件清单
├── assets/
│   └── logo.svg                        # 方形矢量图标
├── skills/
│   └── vox-director/                   # 跨端自包含 Skill 本体
│       ├── SKILL.md                    # 核心导演指令
│       ├── agents/
│       │   └── openai.yaml             # Codex / OpenAI 界面元数据
│       ├── references/
│       │   └── moon-board.jpg          # 四格参考分镜图
│       └── scripts/
│           ├── review_frames.py        # 全解码带时间抽帧检查图工具
│           └── verify_insert.py        # 纯插入视频与 SRT 顺延核对工具
├── scripts/
│   └── package-release.ps1             # 生成离线发布 ZIP 与 SHA256SUMS
├── tests/
│   └── test_vox_director.py            # 元数据、隐私自检与 FFmpeg 端到端测试
├── install.ps1                         # PowerShell 安装脚本（Windows / pwsh）
├── install.sh                          # Bash 安装脚本（macOS / Linux / Git Bash）
├── .github/workflows/ci.yml            # GitHub Actions 自动化检查
├── CHANGELOG.md
├── LICENSE                             # MIT 协议
└── THIRD_PARTY_NOTICES.md              # NASA 署名与商标免责声明
```

## 安装方式

### 方式一：通用 Skills CLI（`npx skills`）

```bash
npx skills add abosstt/vox-director
```

### 方式二：安装脚本

克隆仓库后运行对应平台的安装脚本。默认启用防覆盖保护，若目标目录已存在，需显式传入 `-Force` / `--force` 才会覆盖。

**PowerShell（Windows / pwsh）：**

```powershell
# 可选目标：codex | claude | antigravity-skill | antigravity-plugin | cursor | all
.\install.ps1 -Target codex
.\install.ps1 -Target antigravity-plugin
.\install.ps1 -Target all -Force

# 或安装 Skill 本体到自定义目录
.\install.ps1 -Dest "D:\path\to\skills\vox-director"
```

**Bash（macOS / Linux / Git Bash）：**

```bash
chmod +x install.sh
# 可选目标：codex | claude | antigravity-skill | antigravity-plugin | cursor | all
./install.sh --target codex
./install.sh --target antigravity-plugin
./install.sh --target all --force

# 或安装 Skill 本体到自定义目录
./install.sh --dest /path/to/skills/vox-director
```

### 方式三：手动复制

将 `skills/vox-director/` 复制到对应客户端的 skills 目录即可：

| 客户端 | 目标路径 |
| --- | --- |
| Codex | `~/.codex/skills/vox-director/` |
| Claude Code | `~/.claude/skills/vox-director/` |
| Antigravity（Skill） | `~/.gemini/config/skills/vox-director/` |
| Cursor | `~/.cursor/skills/vox-director/` |
| Antigravity（插件） | 将 `plugin.json`、`assets/logo.svg`、`skills/vox-director/`、`README*.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md` 复制到 `~/.gemini/config/plugins/vox-director/` |

### 方式四：离线 Release ZIP 包

可使用或下载两个独立压缩包：
- `vox-director-skill-v1.0.0.zip` — 解压到各客户端的 `skills/` 目录。
- `vox-director-plugin-v1.0.0.zip` — 解压到 `~/.gemini/config/plugins/` 目录。

## 随附核对脚本

### 运行依赖

- **Python 3.10+**
- **Pillow**（`pip install pillow` 或 `uv run --with pillow`）
- **FFmpeg 与 FFprobe**（已加入 `PATH`，或通过 `FFMPEG`、`FFPROBE` 环境变量指定绝对路径）

### 1. 抽帧检查工具（`review_frames.py`）

完整解码首条视频轨（及可选首条音轨），生成带精确时间戳的检查图（拒绝覆盖已有文件）：

```bash
# 默认均匀抽取 12 帧
python skills/vox-director/scripts/review_frames.py 成片.mp4 review/均匀抽帧.png

# 指定秒数抽帧（单张最多 30 个时刻）
python skills/vox-director/scripts/review_frames.py 成片.mp4 review/关键帧.png --at 1.2 3.8 4.1
```

### 2. 增补核对工具（`verify_insert.py`）

针对同画幅、同恒定帧率的短片，逐帧核对一次纯插入是否完整保留原片画面，并验证可选 UTF-8 SRT 字幕的顺延精度：

```bash
python skills/vox-director/scripts/verify_insert.py \
  原片.mp4 新版.mp4 \
  --at-frame 1108 \
  --added-frames 439 \
  --srt 原片.srt 新版.srt
```

## 开发、测试与打包

运行完整自动化测试（元数据校验、隐私自检、JPEG EXIF 检查与 FFmpeg 端到端测试）：

```bash
# 已安装 Pillow 的 Python 环境
python -m unittest discover -s tests -v

# 或使用 uv 免配置运行
uv run --python 3.12 --with pillow python -m unittest discover -s tests -v
```

在 `dist/` 下构建离线发布 ZIP 包与 `SHA256SUMS.txt`：

```powershell
pwsh -NoLogo -NoProfile -NonInteractive -File .\scripts\package-release.ps1
```

## 开源协议与声明

- 本项目采用 [MIT License](LICENSE)（`Copyright (c) 2026 abosstt`）。
- 第三方素材署名与商标声明详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
