"""ffmpeg 视频探测与压缩。"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile


def _run(cmd: list[str]) -> bytes:
    """运行外部命令，失败时把 stderr 带进异常（否则 ffmpeg 的错误会被吞掉）。"""
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        err = r.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"{cmd[0]} 失败 (exit {r.returncode}): {err[:500]}")
    return r.stdout


def ffprobe(path: str | os.PathLike) -> list[dict]:
    out = _run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", os.fspath(path)])
    return json.loads(out)["streams"]


def compress_video(mp4: bytes, height: int = 720, crf: int = 26) -> bytes:
    """用 ffmpeg 重压视频段，返回新的 mp4 字节。"""
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.mp4"), os.path.join(d, "out.mp4")
        with open(src, "wb") as f:
            f.write(mp4)
        v = next(s for s in ffprobe(src) if s["codec_type"] == "video")
        cmd = ["ffmpeg", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?",
               "-vf", f"scale=-2:'min({height},ih)'",
               "-fps_mode", "passthrough",        # 旧版 ffmpeg 用 -vsync 0
               "-pix_fmt", "yuv420p"]
        if v["codec_name"] == "hevc":
            cmd += ["-c:v", "libx265", "-crf", str(crf), "-tag:v", "hvc1"]
        else:
            cmd += ["-c:v", "libx264", "-profile:v", "high", "-crf", str(crf), "-preset", "slow"]
        cmd += ["-c:a", "copy", "-movflags", "+faststart", dst]
        _run(cmd)
        with open(dst, "rb") as f:
            return f.read()
