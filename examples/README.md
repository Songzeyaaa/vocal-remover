# 示例

本目录存放演示用的样例文件。

## 目录说明

| 路径 | 说明 |
|---|---|
| `demo/` | 演示用的输入与输出样例 |

## 生成一份自己的样例

不需要版权素材也可以做演示。下面的命令用 ffmpeg 合成一段测试音频，
再跑一遍完整分离流程，产出可直接放进 README 的样例：

```bash
# 1. 合成一段 30 秒的双声道测试音频（440Hz + 660Hz 混合）
python -c "import imageio_ffmpeg, subprocess; \
  ff = imageio_ffmpeg.get_ffmpeg_exe(); \
  subprocess.run([ff,'-y','-f','lavfi','-i','sine=frequency=440:duration=30', \
  '-f','lavfi','-i','sine=frequency=660:duration=30', \
  '-filter_complex','[0:a][1:a]amix=inputs=2:duration=first', \
  '-ac','2','-ar','44100','demo/sample_input.wav'], check=True)"

# 2. 分离
python3 scripts/separate.py demo/sample_input.wav -o demo/separated --name sample

# 3. 结果在 demo/separated/
```

## 用真实歌曲做样例

```bash
python3 scripts/fetch_audio.py "<分享链接>" -o demo/
python3 scripts/separate.py demo/歌名.m4a -o demo/separated --name 歌名
```

## 提交样例时的注意事项

- **不要提交大文件。** 分离后的 WAV 约 30MB，用 MP3 代替（`--formats mp3`）
- **不要提交有版权争议的素材。** 演示最好用自己合成的音频
- 如果用真实歌曲，请只放极短片段（10~15 秒），并注明来源与作者

## 预期输出结构

```
demo/separated/
├── sample_伴奏.mp3
└── sample_人声.mp3
```
