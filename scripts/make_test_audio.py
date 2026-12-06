#!/usr/bin/env python3
"""make_test_audio.py — 合成一段测试音频，供 CI 与本地冒烟测试使用。

不依赖任何外部素材，只用 ffmpeg 的 lavfi 合成器生成正弦波混合音频。

用法:
    python3 make_test_audio.py <输出路径> [--duration 5]
"""

import argparse
import subprocess
import sys


def find_ffmpeg():
    import shutil
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", nargs="?", default="test_input.wav")
    ap.add_argument("--duration", type=int, default=5)
    args = ap.parse_args()

    ff = find_ffmpeg()
    if not ff:
        print("错误：找不到 ffmpeg（请 pip install imageio-ffmpeg）", file=sys.stderr)
        return 1

    d = str(args.duration)
    cmd = [
        ff, "-y", "-v", "error",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={d}",
        "-f", "lavfi", "-i", f"sine=frequency=660:duration={d}",
        "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first",
        "-ac", "2", "-ar", "44100", args.output,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ffmpeg 失败: {r.stderr[-800:]}", file=sys.stderr)
        return 1
    print(f"已生成 {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
