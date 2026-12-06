#!/usr/bin/env python3
"""fetch_audio.py — 从音乐平台分享链接获取原始音频（不走录屏）。

用法:
    python3 fetch_audio.py <分享链接或track_id> -o <输出目录> [--name 歌名]

支持:
    - 汽水音乐分享短链  https://qishui.douyin.com/s/xxxx/
    - 汽水音乐分享页    https://music.douyin.com/qishui/share/track?track_id=xxxx
    - 纯 track_id      19位数字

输出:
    成功时打印 JSON: {"ok":true,"path":...,"title":...,"artist":...,"duration":...,"track_id":...}
    失败时打印 JSON: {"ok":false,"error":...,"hint":...} 并以退出码 1 结束
"""

import argparse
import json
import os
import re
import sys
import urllib.request

UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
UA_DESKTOP = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def http_get(url, ua=UA_DESKTOP, timeout=30, referer=None):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    if referer:
        req.add_header("Referer", referer)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def resolve_track_id(link):
    """把分享短链/长链解析成 track_id。"""
    link = link.strip()
    m = re.search(r"track_id=(\d+)", link)
    if m:
        return m.group(1)
    if re.fullmatch(r"\d{10,25}", link):
        return link
    if "qishui.douyin.com" in link or "music.douyin.com" in link:
        req = urllib.request.Request(link, headers={"User-Agent": UA_MOBILE})
        with urllib.request.urlopen(req, timeout=30) as r:
            final = r.geturl()
            body = r.read().decode("utf-8", "ignore")
        m = re.search(r"track_id=(\d+)", final)
        if m:
            return m.group(1)
        m = re.search(r"track_id=(\d+)", body) or re.search(r'"id":"(\d{15,25})"', body)
        if m:
            return m.group(1)
    return None


def parse_page(html):
    """从分享页 HTML 中提取音频直链与元信息。"""
    # 页面把 "/" 转义成 \u002F，先还原
    t = html.replace("\\u002F", "/").replace("\\/", "/")

    info = {}
    m = re.search(r'"trackName":"((?:[^"\\]|\\.)*)"', t)
    if m:
        info["title"] = json.loads('"' + m.group(1) + '"')
    m = re.search(r'"artistName":"((?:[^"\\]|\\.)*)"', t)
    if m:
        info["artist"] = json.loads('"' + m.group(1) + '"')
    m = re.search(r'"duration":([\d.]+)', t)
    if m:
        info["duration"] = float(m.group(1))

    # 音频直链：优先 mime_type=audio_mp4 的那条
    candidates = re.findall(r'"url":"(https://[^"]+)"', t)
    audio = [u for u in candidates if "mime_type=audio" in u]
    if not audio:
        audio = [u for u in candidates if "douyinvod.com" in u or "douyinpic" not in u]
    info["audio_url"] = audio[0] if audio else None
    return info


def safe_filename(name, default="audio"):
    name = re.sub(r'[\\/:*?"<>|]', "_", name or "").strip()
    return name[:80] or default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("link", help="分享链接或 track_id")
    ap.add_argument("-o", "--outdir", default=".", help="输出目录")
    ap.add_argument("--name", default=None, help="输出文件名（不含扩展名）")
    args = ap.parse_args()

    track_id = resolve_track_id(args.link)
    if not track_id:
        print(json.dumps({
            "ok": False,
            "error": "无法从链接中解析 track_id",
            "hint": "确认链接是否有效；若平台不是汽水音乐，改用本地文件或 yt-dlp",
        }, ensure_ascii=False))
        return 1

    page_url = (
        "https://music.douyin.com/qishui/share/track"
        f"?track_id={track_id}&auto_play_bgm=1"
    )
    log(f"[1/3] 打开分享页 track_id={track_id}")
    html = http_get(page_url, ua=UA_MOBILE).decode("utf-8", "ignore")
    info = parse_page(html)

    if not info.get("audio_url"):
        print(json.dumps({
            "ok": False,
            "error": "分享页中未找到音频直链",
            "hint": "页面结构可能已变更，需检查 references/qishui.md 中的解析规则",
        }, ensure_ascii=False))
        return 1

    os.makedirs(args.outdir, exist_ok=True)
    base = args.name or info.get("title") or track_id
    base = safe_filename(base)
    path = os.path.join(args.outdir, base + ".m4a")

    log(f"[2/3] 下载音频 {info.get('title')} - {info.get('artist')}")
    data = http_get(info["audio_url"], ua=UA_DESKTOP, timeout=120,
                    referer="https://music.douyin.com/")
    with open(path, "wb") as f:
        f.write(data)
    log(f"[3/3] 已保存 {path} ({len(data)/1024/1024:.1f} MB)")

    print(json.dumps({
        "ok": True,
        "path": os.path.abspath(path),
        "title": info.get("title"),
        "artist": info.get("artist"),
        "duration": info.get("duration"),
        "track_id": track_id,
        "size_bytes": len(data),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
