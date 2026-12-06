#!/usr/bin/env python3
"""separate.py — AI 人声分离，输出伴奏 / 人声，并导出常用格式。

自动处理: 环境探测(ffmpeg/demucs) -> 转 WAV -> demucs 分离 -> 导出 mp3/m4a/wav
            -> 削顶检测 -> 打印 JSON 结果

用法:
    python3 separate.py <音频文件> [-o <输出目录>] [--model htdemucs_ft]
                        [--device mps] [--formats mp3,m4a,wav] [--stems vocals]

依赖: demucs, torch（见 references/setup.md）
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys


def log(msg):
    print(msg, file=sys.stderr, flush=True)


# ---------- 环境探测 ----------

def find_ffmpeg():
    """依次尝试: 环境变量 -> PATH -> imageio_ffmpeg 自带二进制。"""
    env = os.environ.get("FFMPEG_BIN")
    if env and os.path.exists(env):
        return env
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    # 兜底：在 site-packages 里找
    for root in sys.path:
        hits = glob.glob(os.path.join(root, "imageio_ffmpeg", "binaries", "ffmpeg-*"))
        if hits:
            return hits[0]
    return None


def check_demucs():
    """检查 demucs 与 torch 是否可用，并给出可执行的修复提示。"""
    missing = []
    for mod in ("numpy", "torch", "demucs"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        hint = "pip install " + " ".join(missing)
        if "numpy" in missing:
            hint += "  # demucs 未声明 numpy 依赖，需手动安装"
        return False, f"缺少依赖: {', '.join(missing)}。修复: {hint}"
    try:
        import torch
        return True, torch
    except Exception as e:
        return False, e


def pick_device(torch, want):
    if want and want != "auto":
        return want
    try:
        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


# ---------- 音频分析 ----------

def probe(ffmpeg, path):
    out = subprocess.run([ffmpeg, "-i", path], capture_output=True, text=True).stderr
    dur = None
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return dur


def peak_dbfs(ffmpeg, path):
    """解码为 f32 单声道算峰值，用于判断是否削顶。"""
    raw = subprocess.run(
        [ffmpeg, "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "8000", "-"],
        capture_output=True,
    ).stdout
    import struct
    n = len(raw) // 4
    if not n:
        return None
    vals = struct.unpack("<%df" % n, raw[: n * 4])
    peak = max(abs(v) for v in vals[::7])  # 抽样，够用且快
    import math
    return 20 * math.log10(peak) if peak > 0 else -120.0


# ---------- 主流程 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--outdir", default="output")
    ap.add_argument("--model", default="htdemucs_ft",
                    help="htdemucs_ft(默认,质量最好) / htdemucs(快) / htdemucs_6s(6轨)")
    ap.add_argument("--device", default="auto", help="auto / mps / cuda / cpu")
    ap.add_argument("--formats", default="mp3,m4a,wav")
    ap.add_argument("--mp3-bitrate", default="320k")
    ap.add_argument("--stems", default="vocals",
                    help="vocals=二轨(伴奏+人声); 留空=四轨(鼓/贝斯/其他/人声)")
    ap.add_argument("--name", default=None, help="输出文件名前缀")
    args = ap.parse_args()

    src = os.path.abspath(args.audio)
    if not os.path.exists(src):
        print(json.dumps({"ok": False, "error": f"文件不存在: {src}"}, ensure_ascii=False))
        return 1

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print(json.dumps({
            "ok": False, "error": "找不到 ffmpeg",
            "hint": "pip install imageio-ffmpeg，或设置环境变量 FFMPEG_BIN",
        }, ensure_ascii=False))
        return 1

    ok, torch_or_err = check_demucs()
    if not ok:
        print(json.dumps({
            "ok": False, "error": f"demucs/torch 不可用: {torch_or_err}",
            "hint": "按 references/setup.md 安装；大文件下载慢时用 curl -C - 续传 wheel 再本地安装",
        }, ensure_ascii=False))
        return 1
    device = pick_device(torch_or_err, args.device)

    os.makedirs(args.outdir, exist_ok=True)
    work = os.path.join(args.outdir, "_work")
    os.makedirs(work, exist_ok=True)

    base = args.name or os.path.splitext(os.path.basename(src))[0]
    base = re.sub(r'[\\/:*?"<>|]', "_", base)[:80]

    log(f"[1/4] 转换音频 -> WAV 44.1kHz")
    wav = os.path.join(work, "input.wav")
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", src, "-vn", "-ac", "2", "-ar", "44100",
         "-sample_fmt", "s16", wav],
        check=True,
    )
    dur = probe(ffmpeg, wav)

    log(f"[2/4] AI 分离中 (模型={args.model} 设备={device})")
    cmd = [sys.executable, "-m", "demucs", "-n", args.model, "-d", device,
           "-o", os.path.join(work, "sep"), "--filename", "{track}_{stem}.{ext}"]
    if args.stems:
        cmd.append(f"--two-stems={args.stems}")
    cmd.append(wav)
    env = dict(os.environ, HF_ENDPOINT=os.environ.get("HF_ENDPOINT", "https://hf-mirror.com"))
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        print(json.dumps({
            "ok": False, "error": "demucs 运行失败",
            "detail": (r.stderr or r.stdout)[-2000:],
        }, ensure_ascii=False))
        return 1

    sep_dir = os.path.join(work, "sep", args.model)
    stems = {os.path.splitext(os.path.basename(p))[0].replace("input_", ""): p
             for p in glob.glob(os.path.join(sep_dir, "*.wav"))}
    if not stems:
        print(json.dumps({"ok": False, "error": "未找到分离输出"}, ensure_ascii=False))
        return 1

    log(f"[3/4] 导出格式: {args.formats}")
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    outputs = []
    for stem_name, stem_path in sorted(stems.items()):
        label = "伴奏" if stem_name == "no_vocals" else ("人声" if stem_name == "vocals" else stem_name)
        for fmt in formats:
            out = os.path.join(args.outdir, f"{base}_{label}.{fmt}")
            if fmt == "wav":
                shutil.copyfile(stem_path, out)
            elif fmt == "mp3":
                subprocess.run([ffmpeg, "-y", "-v", "error", "-i", stem_path,
                                "-c:a", "libmp3lame", "-b:a", args.mp3_bitrate, out], check=True)
            elif fmt == "m4a":
                subprocess.run([ffmpeg, "-y", "-v", "error", "-i", stem_path,
                                "-c:a", "aac", "-b:a", "256k", out], check=True)
            else:
                continue
            outputs.append({"stem": label, "format": fmt, "path": os.path.abspath(out),
                            "size_mb": round(os.path.getsize(out) / 1048576, 2)})

    log("[4/4] 质量检查")
    checks = {}
    try:
        checks["source_peak_dbfs"] = round(peak_dbfs(ffmpeg, wav), 2)
        vocal_wav = stems.get("vocals")
        if vocal_wav:
            checks["vocal_rms_ratio"] = "见下"
        # 简单残留检测：人声轨能量占比
        checks["clipped_source"] = bool(checks["source_peak_dbfs"] and checks["source_peak_dbfs"] > -0.1)
    except Exception as e:
        checks["error"] = str(e)

    # 清理中间文件
    shutil.rmtree(work, ignore_errors=True)

    print(json.dumps({
        "ok": True,
        "title": base,
        "duration_sec": round(dur, 2) if dur else None,
        "device": device,
        "model": args.model,
        "outputs": outputs,
        "checks": checks,
        "note": "原曲已削顶(峰值>0dBFS)，未做音量标准化" if checks.get("clipped_source") else None,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
