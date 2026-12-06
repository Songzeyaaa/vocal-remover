# 汽水音乐分享页解析规则

## 链接形态

用户分享出来的是短链：

```
https://qishui.douyin.com/s/i48KcbA2/
```

302 跳转到：

```
https://music.douyin.com/qishui/share/track?track_id=7698583608839374875&sec_sharer_id=...&auto_play_bgm=1
```

**track_id 是 19 位数字**，是唯一需要的参数。用移动端 UA 请求能拿到完整的 SSR 页面。

## 数据藏在哪

页面里没有 `RENDER_DATA` 之类的标准 JSON 容器，数据是直接序列化进内联 `<script>` 的 JSON 片段。特征字段：

```json
{
  "duration": 177.5,
  "encrypt": false,
  "artistName": "宋巨东",
  "trackName": "我要(吉他弹唱祝福版)",
  "trackInfo": {
    "id": "7698583608839374875",
    "album": { "id": "...", "name": "...", "release_date": 1792425600 }
  },
  "url": "https://v5-luna.douyinvod.com/.../?mime_type=audio_mp4&qs=6&..."
}
```

## 关键坑

1. **斜杠被转义**：URL 在 JS 字符串中写作 `https:\u002F\u002Fv5-luna...`。解析前必须先做 `html.replace('\\u002F', '/')`，否则正则抓不到。

2. **`"url"` 字段不止一个**。封面图、背景图也各有 `urls` 数组。音频直链的判别依据是查询串里带 **`mime_type=audio_mp4`**，或者域名是 `*-luna.douyinvod.com`。

3. **直链有时效签名**：路径中的 `6b155a25` 段和 `ft=` 参数是签名，过期后返回 403。因此必须**先解析页面再立刻下载**，不能缓存 URL 复用。

4. **下载需要 Referer**：请求音频时带 `Referer: https://music.douyin.com/`，否则可能被拒。

5. 文件实际是 **AAC-in-MP4**（`audio/mp4`），扩展名用 `.m4a` 即可，ffmpeg 能直接读。

## 解析代码骨架

```python
t = html.replace("\\u002F", "/").replace("\\/", "/")

title    = re.search(r'"trackName":"((?:[^"\\]|\\.)*)"', t)
artist   = re.search(r'"artistName":"((?:[^"\\]|\\.)*)"', t)
duration = re.search(r'"duration":([\d.]+)', t)

urls  = re.findall(r'"url":"(https://[^"]+)"', t)
audio = [u for u in urls if "mime_type=audio" in u]
```

## 页面结构变更时

若 `fetch_audio.py` 报 "分享页中未找到音频直链"：

1. 用移动端 UA 手动抓一次页面，确认 `"url"` 字段是否还存在
2. 检查是否新增了 `encrypt: true`（加密音源，需要 DRM 解密，无法直接下载）
3. 若字段改名，更新 `scripts/fetch_audio.py` 的 `parse_page()` 与本文档

## 其他平台

- **QQ 音乐**：曲库与汽水互通，但分享页不含直链，需走登录态接口
- **网易云 / 酷狗 / Spotify**：分享页不暴露音频流，考虑 `yt-dlp`（对 Spotify 仅支持元数据）
- **YouTube / Bilibili**：`yt-dlp -x --audio-format wav <url>` 效果最好

## 版权

仅供个人练习、翻唱、非商业用途。分发或商用分离后的伴奏涉及原曲录音著作权，需获得授权。
