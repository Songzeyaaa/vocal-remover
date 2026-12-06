<div align="center">

# 🎵 Vocal Remover

**从音乐分享链接直接提取伴奏——不用录屏，AI 分离人声，保留原始音质。**

[![CI](https://github.com/Songzeyaaa/vocal-remover/actions/workflows/ci.yml/badge.svg)](https://github.com/Songzeyaaa/vocal-remover/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey.svg)]()
[![Models](https://img.shields.io/badge/models-demucs%20htdemucs_ft-orange.svg)](https://github.com/facebookresearch/demucs)

[English](#english) · 简体中文

</div>

---

## 这是什么

你有一首歌，想要去掉人声只留伴奏（唱歌用、做视频用、当背景音乐用）。

常见的做法是**录屏**——在播放器里放歌然后录屏，再对录下来的音频做分离。这有两个问题：

- 录屏重新采集一遍，音质白白损失一层，分离出来的伴奏会更糊
- 录屏引入的延迟会让分离出的伴奏**和原曲对不上拍**

本项目换了个思路：

```
分享链接 ──► 原始音频流 ──► AI 分离 ──► 伴奏 (WAV / MP3 / M4A)
             ↑ 直接下载        ↑ demucs
             零画质损失        四轨可选
```

**直接拿原始音频，音质不打折。** 你之前录屏的功夫全都不需要了。

## 效果

| | 录屏后分离 | 本项目 |
|---|---|---|
| 音质 | 二次损伤 | 原始音源 |
| 音画同步 | 可能偏移 | 精确对齐 |
| 操作步骤 | 播放 → 录屏 → 传文件 | 贴链接 → 完事 |
| 耗时 | 录屏时长 + 处理 | ~90 秒 |

## 特性

- **链接直取**：支持汽水音乐（抖音音乐）分享短链，自动解析 track_id 与音频直链
- **AI 分离**：基于 Meta 的 [Demucs](https://github.com/facebookresearch/demucs)，`htdemucs_ft` 模型（4 模型集成），免费方案里质量第一梯队
- **Apple Silicon 加速**：自动使用 MPS，实测 M5 芯片上 3 分钟歌曲约 88 秒
- **多格式导出**：WAV 无损母版 / MP3 320k / M4A 256k
- **削顶检测**：自动识别已削顶的音源并跳过无意义的音量标准化
- **多平台兜底**：本地视频文件、YouTube / Bilibili 链接（走 yt-dlp）都能处理
- **无需安装 ffmpeg**：自动使用 `imageio-ffmpeg` 自带的二进制

## 快速开始

### 方式一：作为 WorkBuddy Skill（推荐）

本项目同时是一个 [WorkBuddy](https://www.workbuddy.ai) Skill。

**安装**：把仓库克隆到 `~/.workbuddy-ai/skills/vocal-remover/`

```bash
git clone https://github.com/Songzeyaaa/vocal-remover.git \
  ~/.workbuddy-ai/skills/vocal-remover
```

之后在 WorkBuddy 里直接甩链接：

```
https://qishui.douyin.com/s/xxxxxx/
```

说一声「帮我分离」，或者什么都不说——Skill 会自动触发，输出伴奏文件。

> 首次运行会下载约 300MB 模型权重（走 hf-mirror 镜像），之后走本地缓存。

### 方式二：命令行独立使用

```bash
# 1. 安装依赖
pip3 install -i https://pypi.tuna.tsinghua.edu.cn/simple torch torchaudio demucs imageio-ffmpeg

# 2. 从链接抓取原始音频
python3 scripts/fetch_audio.py "https://qishui.douyin.com/s/xxxxxx/" -o ./work

# 3. AI 分离
python3 scripts/separate.py ./work/歌名.m4a -o ./output --name "歌名"
```

## 用法

### fetch_audio.py — 取原始音频

```bash
python3 scripts/fetch_audio.py <链接或track_id> -o <输出目录> [--name 歌名]
```

| 参数 | 说明 |
|---|---|
| `链接` | 汽水音乐短链 / 分享页 URL / 纯 19 位 track_id |
| `-o, --outdir` | 输出目录，默认当前目录 |
| `--name` | 输出文件名（不含扩展名），默认用歌名 |

输出 JSON：

```json
{
  "ok": true,
  "path": "/abs/path/我要.m4a",
  "title": "我要(吉他弹唱祝福版)",
  "artist": "宋巨东",
  "duration": 177.5,
  "track_id": "7698583608839374875",
  "size_bytes": 2872432
}
```

失败时返回 `ok: false` 并附 `error` 与 `hint`。

### separate.py — AI 分离

```bash
python3 scripts/separate.py <音频文件> -o <输出目录> [选项]
```

| 选项 | 默认 | 说明 |
|---|---|---|
| `-o, --outdir` | `output` | 输出目录 |
| `--name` | 输入文件名 | 输出文件名前缀 |
| `--model` | `htdemucs_ft` | `htdemucs_ft` 质量最好 / `htdemucs` 快 4 倍 / `htdemucs_6s` 六轨 |
| `--stems` | `vocals` | `vocals` 出伴奏+人声两轨；留空出鼓/贝斯/其他/人声四轨 |
| `--formats` | `mp3,m4a,wav` | 逗号分隔，可选 `mp3` `m4a` `wav` |
| `--mp3-bitrate` | `320k` | MP3 码率 |
| `--device` | `auto` | `auto` / `mps` / `cuda` / `cpu` |

输出 JSON 包含每个文件的路径、大小、时长、设备、模型与削顶状态。

### 常用组合

```bash
# 只要无损伴奏，最快
python3 scripts/separate.py song.m4a -o out --formats wav --model htdemucs

# 分出鼓和贝斯，自己混
python3 scripts/separate.py song.m4a -o out --stems "" --formats wav

# 多分出钢琴和吉他（配合 stemger）
python3 scripts/separate.py song.m4a -o out --model htdemucs_6s

# 处理本地视频（自动抽音轨）
python3 scripts/separate.py video.mp4 -o out
```

## 常见问题

<details>
<summary><b>抓不到音频直链？</b></summary>

平台可能改版或对特定歌曲启用了加密。先跑：

```bash
python3 scripts/fetch_audio.py "<链接>" -o ./work
```

看返回的 `hint`。若提示无直链，可换用本地文件，或用 `yt-dlp` 尝试。
</details>

<details>
<summary><b>pip 安装 torch 很慢或中断？</b></summary>

国内直连 pypi.org 常只有 100KB/s，镜像站也会在 80% 处断连。可靠做法是 curl 断点续传后本地安装，完整步骤见 [`references/setup.md`](references/setup.md)。
</details>

<details>
<summary><b>分离后人声残留明显？</b></summary>

原曲混响重或和声多时会有残留。试试换 `htdemucs_6s`，或加 `--shifts 2` 提升质量（速度会变慢）。
</details>

<details>
<summary><b>macOS 报 MPS 内存不足？</b></summary>

长音频可加 `--segment 15` 缩短分段，或改用 `--device cpu`。
</details>

<details>
<summary><b>能用来做商用视频吗？</b></summary>

分离出的伴奏仍受原曲录音著作权保护。仅供个人练习、翻唱、非商业用途。
</details>

## 技术原理

### 音频获取

汽水音乐分享短链 `qishui.douyin.com/s/xxx` 会 302 跳转到 `music.douyin.com/qishui/share/track?track_id=...`。分享页的 SSR HTML 中内联了曲目 JSON，其中包含带时效签名的音频直链（`mime_type=audio_mp4`）。

解析时的两个坑：
1. URL 在 JS 字符串中被转义为 `\u002F`，需先还原才能用正则提取
2. 直链带时效签名，过期返回 403，必须「先解析、立刻下载」

细节见 [`references/qishui.md`](references/qishui.md)。

### 分离模型

`htdemucs_ft` 是 4 个模型的集成（bag），比单模型 `htdemucs` 质量更好。分离输出 4 个 stem：`drums` / `bass` / `other` / `vocals`，两轨模式（`--stems vocals`）将 `vocals` 之外合并为 `no_vocals`，即伴奏。

模型基于 Transformer 架构（Hybrid Transformer Demucs），在 MusDB18-HQ 数据集上训练。

## 项目结构

```
vocal-remover/
├── SKILL.md                 # WorkBuddy Skill 定义（触发条件与工作流）
├── README.md
├── LICENSE
├── requirements.txt
├── scripts/
│   ├── fetch_audio.py       # 链接 → 原始音频
│   └── separate.py          # 音频 → 分离 → 多格式导出
├── references/
│   ├── setup.md             # 安装、国内网络加速、故障排查
│   └── qishui.md            # 汽水分享页解析规则
└── .github/workflows/
    └── ci.yml
```

## 环境要求

| 组件 | 要求 | 备注 |
|---|---|---|
| Python | 3.9+ | 已在 3.13 验证 |
| PyTorch | 2.x | macOS 官方 arm64 wheel 含 MPS |
| torchaudio | 与 torch 匹配 | |
| demucs | 4.x | 权重走 HF Hub |
| imageio-ffmpeg | 任意 | 自带 ffmpeg 二进制，免系统安装 |

磁盘：依赖约 1.5GB，模型缓存约 300MB。

## 参考

- [Demucs](https://github.com/facebookresearch/demucs) — Facebook AI 的音乐源分离模型
- [Hybrid Transformer Demucs](https://arxiv.org/abs/2211.08553) — 论文
- [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) — 想要 GUI 的看这个

## License

MIT

---

<div align="center">

**如果这个项目帮到你了，点个 ⭐ Star 吧**

</div>

---

## English

Extract instrumental tracks from music sharing links — no screen recording required.

**The problem with screen recording:** you lose audio quality to a second lossy pass, and the recording delay makes the separated instrumental drift out of sync with the original.

**This project instead:** fetches the original audio stream directly from the share page, then runs Meta's [Demucs](https://github.com/facebookresearch/demucs) (`htdemucs_ft`, an ensemble of 4 models) to split vocals from accompaniment.

### Features

- Direct fetch from Qishui Music (Douyin Music) share links — parse `track_id`, download the original audio stream
- AI separation via Demucs `htdemucs_ft`; two-stem (accompaniment) or four-stem (drums/bass/other/vocals)
- Native Apple Silicon acceleration via MPS — a 3-minute track takes ~88s on an M5
- Export WAV (lossless), MP3 320k, M4A 256k
- Automatic clipping detection (skips pointless normalization on already-clipped sources)
- Works on local audio/video files too; no system ffmpeg required

### Install

```bash
git clone https://github.com/Songzeyaaa/vocal-remover.git \
  ~/.workbuddy-ai/skills/vocal-remover
```

### Usage

```bash
python3 scripts/fetch_audio.py "<share-link>" -o ./work
python3 scripts/separate.py ./work/song.m4a -o ./output --name "song"
```

See [`references/setup.md`](references/setup.md) for the full dependency walkthrough (including a workaround for slow or interrupted PyTorch downloads on CN networks).

**License:** MIT. Extracted instrumentals remain subject to the original recording's copyright — personal practice and non-commercial use only.
