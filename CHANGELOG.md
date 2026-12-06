# Changelog

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.1] — 2026-12-06

### 修复

- **缺少 numpy 依赖**：demucs 4.1 的 `requirements` 未声明 numpy，但其 `transformer.py`
  直接 `import numpy`，在全新环境安装后运行会报 `ModuleNotFoundError`。
  现已在 `requirements.txt` 中显式声明
- `separate.py` 的依赖检查改为逐个探测 `numpy` / `torch` / `demucs`，
  缺失时输出可直接复制的修复命令，而非抛出 traceback

### 新增

- `scripts/make_test_audio.py`：用 ffmpeg 的 lavfi 合成测试音频，无需外部素材
- GitHub Actions 工作流：Ubuntu + macOS 双平台，覆盖语法检查、冒烟测试、
  完整分离链路验证与 ruff 静态检查

## [1.0.0] — 2026-12-06

### 新增

- `scripts/fetch_audio.py`：从汽水音乐（抖音音乐）分享链接解析 track_id 并下载原始音频流
  - 支持短链（`qishui.douyin.com/s/xxx`）、分享页 URL、纯 track_id 三种输入
  - 自动还原 JS 转义（`\u002F`），按 `mime_type=audio_mp4` 精确匹配音频直链
  - 下载时携带 `Referer`，避免被拒
  - 输出结构化 JSON，含歌名、歌手、时长、track_id
- `scripts/separate.py`：AI 人声分离与多格式导出
  - 自动探测 ffmpeg（优先 `imageio-ffmpeg` 自带二进制，无需系统安装）
  - 自动选择计算设备（MPS / CUDA / CPU）
  - 支持两轨（伴奏+人声）与四轨（鼓/贝斯/其他/人声）模式
  - 导出 WAV / MP3 / M4A，自动清理中间文件
  - 削顶检测：源音频峰值超 0 dBFS 时跳过音量标准化
- `SKILL.md`：WorkBuddy Skill 定义，包含触发条件与三步工作流
- `references/setup.md`：依赖安装、国内网络 torch 断点续传方案、故障排查表
- `references/qishui.md`：汽水音乐分享页解析规则与已知坑位
- CI 工作流：Ubuntu + macOS 双平台，语法检查、冒烟测试、完整分离链路验证

### 已知限制

- 目前仅汽水音乐分享页可直取音频。QQ 音乐、网易云等需登录态接口，未支持
- 部分歌曲可能启用音源加密（`encrypt: true`），此时无法直取
- 直链带时效签名，过期返回 403，必须「先解析、立刻下载」
