# 环境安装与故障排查

## 快速自检

```bash
python3 -c "import torch, demucs; print(torch.__version__, torch.backends.mps.is_available())"
python3 -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
```

两行都能打印出结果，就说明环境已就绪，**不需要重新安装**。

## 依赖清单

| 组件 | 用途 | 备注 |
|---|---|---|
| torch | 推理框架 | macOS 用官方 arm64 wheel，含 MPS 加速 |
| torchaudio | demucs 音频 IO | 版本需与 torch 匹配 |
| demucs | 分离模型 | 4.x 版本用 HF Hub 分发权重 |
| imageio-ffmpeg | 自带 ffmpeg 二进制 | 免去 brew 安装 |

## 标准安装

```bash
pip3 install -i https://pypi.tuna.tsinghua.edu.cn/simple torch torchaudio demucs
```

## 国内网络下的大文件安装（重要）

torch 的 wheel 约 138MB，国内直连 pypi.org 常只有 100KB/s，且镜像站会在下载到 80% 左右断连，pip 自带的续传（`--resume-retries`）经常失效。可靠做法是 **curl 手动续传 + 本地安装**：

```bash
# 1. 从镜像站获取 wheel 的真实地址（用 pip 的 dry-run 或浏览器打开 simple 索引）
#    例：https://pypi.tuna.tsinghua.edu.cn/packages/87/fa/.../torch-2.15.0-cp313-cp313-macosx_14_0_arm64.whl

# 2. 循环续传直到字节数完整
U="<wheel_url>"
mkdir -p wheels
for i in $(seq 1 12); do
  curl -sL -C - --max-time 120 -o wheels/torch.whl "$U"
  SZ=$(stat -f%z wheels/torch.whl 2>/dev/null || echo 0)
  echo "try$i size=$SZ"
  [ "$SZ" -ge 145200000 ] && break
done

# 3. 校验完整性（zip 能通过测试即完整）
unzip -t wheels/torch.whl > /dev/null && echo OK

# 4. 必须重命名为标准 wheel 名，否则 pip 报 "Invalid wheel filename"
mv wheels/torch.whl wheels/torch-2.15.0-cp313-cp313-macosx_14_0_arm64.whl

# 5. 本地安装（其余小包仍走镜像）
pip3 install -i https://pypi.tuna.tsinghua.edu.cn/simple \
  wheels/torch-2.15.0-cp313-cp313-macosx_14_0_arm64.whl torchaudio demucs
```

## 模型权重下载

demucs 首次运行会从 HuggingFace 拉取权重（htdemucs_ft 约 300MB，4 个模型）。脚本已默认设置：

```
HF_ENDPOINT=https://hf-mirror.com
```

若仍失败，手动预下载：访问 `https://hf-mirror.com/demucs/htdemucs_ft` 下载文件放入 `~/.cache/torch/hub/checkpoints/`。

## 常见错误

| 报错 | 原因 | 处理 |
|---|---|---|
| `Invalid wheel filename (wrong number of parts)` | wheel 被重命名成 `torch.whl` 等非标准名 | 改回含版本与平台标签的完整名 |
| `incomplete-download` / `not enough bytes received` | 网络中断 | 用上面的 curl 续传流程 |
| `Cannot connect to proxy` / handshake timeout | 代理不稳 | 换直连或换镜像源，或让用户切换网络 |
| `MPS backend out of memory` | 显存不足（长音频） | 加 `--segment 15` 缩短分段，或 `--device cpu` |
| `ffmpeg not found` | 未安装 imageio-ffmpeg | `pip install imageio-ffmpeg`，或设 `FFMPEG_BIN` 指向已有 ffmpeg |
| 分离结果人声残留明显 | 原曲混响重或和声多 | 换 `htdemucs_6s`，或用 `--shifts 2` 提升质量（速度变慢） |

## 性能参考

Apple M5 / MPS，2分57秒歌曲：
- `htdemucs_ft`（4 模型）：约 88 秒
- `htdemucs`（单模型）：约 22 秒
