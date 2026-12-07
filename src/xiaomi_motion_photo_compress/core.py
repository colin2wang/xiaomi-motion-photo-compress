"""动态照片拆分、校验与压缩主流程。"""
from __future__ import annotations

import io
import re
import tempfile
from pathlib import Path

from PIL import Image

from .config import AppConfig
from .jpeg import LEN_PAT, patch_xmp_len, recompress_jpeg
from .video import compress_video, ffprobe


def split(data: bytes) -> tuple[bytes, bytes]:
    """按 XMP 视频长度拆成 (JPEG, MP4)；尾部不是 MP4 则报错。"""
    lens = [int(x) for x in re.findall(LEN_PAT, data[:300000])]
    n = max(lens) if lens else 0
    if n and data[-n + 4:-n + 8] == b"ftyp":
        return data[:-n], data[-n:]
    raise ValueError("偏移量处不是 MP4（可能有尾部附加数据），请先人工检查样本")


def verify(path: str | Path) -> None:
    """校验输出文件：尾部视频能被 ffprobe 读出、JPEG 部分可解码。"""
    data = Path(path).read_bytes()
    jpg, mp4 = split(data)
    with tempfile.TemporaryDirectory() as d:     # Windows 上 NamedTemporaryFile 占用文件，ffprobe 读不了
        p = Path(d) / "v.mp4"
        p.write_bytes(mp4)
        ffprobe(p)                              # 读不出来会抛异常
    Image.open(io.BytesIO(jpg)).verify()


def compress_motion_photo(src: str | Path, dst: str | Path, cfg: AppConfig) -> tuple[int, int]:
    """压缩单个动态照片：视频重压 + XMP 长度同步 + 输出校验。

    返回 (原大小, 新大小)；失败抛异常，由调用方决定如何报告。
    """
    data = Path(src).read_bytes()
    jpg, mp4 = split(data)
    new_mp4 = compress_video(mp4, cfg.video_height, cfg.video_crf)
    if len(new_mp4) >= len(mp4):                 # 压完更大就保留原视频
        new_mp4 = mp4
    if cfg.jpeg_quality:
        jpg = recompress_jpeg(jpg, cfg.jpeg_quality)
    jpg = patch_xmp_len(jpg, len(mp4), len(new_mp4))
    out = jpg + new_mp4
    Path(dst).write_bytes(out)
    verify(dst)
    return len(data), len(out)
