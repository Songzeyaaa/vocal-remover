---
name: vocal-remover
description: 从音乐分享链接（汽水音乐/抖音音乐等）或本地音视频文件中提取音频并用 AI 分离人声与伴奏，输出可直接使用的伴奏（WAV/MP3/M4A）和人声轨。当用户发来音乐平台链接、提到"去掉人声""只要伴奏""消音""提取伴奏""人声分离""K歌伴奏""扒伴奏""karaoke""vocal remover""acapella"，或想从视频/录屏中提取干净音轨时使用。
agent_created: true
---

# Vocal Remover（人声分离 / 提取伴奏）

把一首歌变成纯伴奏。核心价值：**不靠录屏**——直接从音乐平台分享页拿到原始音频流，再跑 AI 分离，音质和同步性都远好于录屏再分离。

## 何时使用

触发场景：
- 用户发来音乐平台链接（`qishui.douyin.com/s/...`、`music.douyin.com/qishui/share/track?...`）
- 用户说"去掉人声""只要伴奏""消音""提取伴奏""人声分离""做个伴奏"
- 用户提供视频/录屏文件，要求提取干净音轨或分离人声
- 用户要 acapella（纯人声）做 remix 或采样

不适用：纯音乐处理需求（降噪、母带、均衡）——那走普通 ffmpeg 流程即可。

## 工作流

### 第 1 步：拿到音频

**优先路径：分享链接 → 原始音频（不要录屏）**

```bash
python3 ~/.workbuddy-ai/skills/vocal-remover/scripts/fetch_audio.py "<链接>" -o "<工作目录>"
```

脚本输出 JSON。`ok:true` 时取 `path` 字段进入下一步；`ok:false` 时读 `error` 和 `hint` 决定补救。

**备用路径**（脚本失败或非汽水平台）：
- 用户提供的本地文件（mp4/mov/mp3/m4a/flac）直接进入第 2 步，脚本会自动抽音轨
- 平台链接尝试 `yt-dlp <url>`（本机已装）。注意：抖音音乐直链常被 yt-dlp 识别为单条 mp4 格式，作用有限
- 都失败才建议用户录屏，并明确告知代价：音质损失一层、可能音画不同步

### 第 2 步：AI 分离

```bash
python3 ~/.workbuddy-ai/skills/vocal-remover/scripts/separate.py "<音频路径>" -o "<输出目录>" --name "<歌名>"
```

脚本自动完成：转 WAV 44.1k → demucs 分离 → 导出格式 → 削顶检测 → 清理中间文件，最后打印 JSON。

常用参数：
- `--model htdemucs_ft`（默认，4 模型集成，质量最好）／`htdemucs`（单模型，约快 4 倍）／`htdemucs_6s`（额外分出钢琴、吉他）
- `--stems vocals`（默认，只出伴奏+人声两轨）／不传该参数则出四轨（鼓/贝斯/其他/人声），适合要单独调某件乐器
- `--formats mp3,m4a,wav` 按需裁剪，只给 mp3 能省一半时间
- `--device auto` 会自动选 mps（Apple Silicon）/ cuda / cpu

### 第 3 步：交付

1. 用 `present_files` 展示成品，**伴奏的 320k MP3 放第一个**（便于直接试听），其次 WAV
2. 回复里说明：歌名歌手、时长、用了哪个模型、原曲是否削顶
3. 提醒一句：分离伴奏仅限自用，不要商用

## 关键约束与坑

- **不要在没试过 fetch_audio.py 之前就建议录屏。** 分享页里通常有可直接下载的音频流，音质优势很大。
- **不要对削顶的音源做音量标准化。** 脚本会在 `checks.clipped_source` 标记，若为 true 则跳过标准化并在回复里说明原因。
- **模型文件下载走镜像。** 脚本已设 `HF_ENDPOINT=https://hf-mirror.com`；首次运行需下载约 300MB 模型，之后走缓存。
- **环境已就绪时不要重复安装。** 先跑 `python3 -c "import demucs, torch"` 探测；报错才按 `references/setup.md` 安装。
- 输出目录用歌名命名，避免多次任务互相覆盖。

## 环境依赖

详见 `references/setup.md`（含国内网络下 torch 大文件续传安装的完整方法）。ffmpeg 由脚本自动探测，优先用 `imageio_ffmpeg` 自带二进制，无需系统安装。

## 参考资料

- `references/setup.md` — 依赖安装、国内网络加速、故障排查
- `references/qishui.md` — 汽水音乐分享页解析规则（页面结构变更时更新此处）
