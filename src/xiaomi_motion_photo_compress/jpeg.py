"""JPEG 段解析与 XMP 视频长度修补。"""
from __future__ import annotations

import io
import re

from PIL import Image

XMP_NS = b"http://ns.adobe.com/xap/1.0/\x00"
# XMP 中的视频长度字段（MicroVideoOffset 或 Item:Length），用于定位尾部视频
LEN_PAT = rb'(?:MicroVideoOffset|Item:Length)(?:="|>)(\d+)'


def parse_segments(jpg: bytes) -> list[tuple[int, int, int]]:
    """扫描 JPEG 头部连续段，返回 (marker, start, end) 列表。"""
    i, segs = 2, []
    while i < len(jpg) and jpg[i] == 0xFF and jpg[i + 1] != 0xDA:
        ln = int.from_bytes(jpg[i + 2:i + 4], "big")
        segs.append((jpg[i + 1], i, i + 2 + ln))
        i += 2 + ln
    return segs


def get_xmp_segment(jpg: bytes) -> tuple[int, int] | None:
    """定位 XMP APP1 段的 (start, end)；没有则返回 None。"""
    for mk, s, e in parse_segments(jpg):
        if mk == 0xE1 and jpg[s + 4:s + 4 + len(XMP_NS)] == XMP_NS:
            return s, e
    return None


def patch_xmp_len(jpg: bytes, old: int, new: int) -> bytes:
    """只替换 XMP 里的视频长度数字，其余字节不动。"""
    loc = get_xmp_segment(jpg)
    if not loc:
        raise ValueError("未找到 XMP")
    s, e = loc
    body = jpg[s + 4 + len(XMP_NS):e]
    pat = re.compile(rb'((?:MicroVideoOffset|Item:Length)(?:="|>))%d(?=["<])' % old)
    body, n = pat.subn(lambda m: m.group(1) + str(new).encode(), body)
    if n == 0:
        raise ValueError("XMP 中没有匹配的视频长度字段")
    payload = XMP_NS + body
    seg = b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload
    return jpg[:s] + seg + jpg[e:]


def recompress_jpeg(jpg: bytes, quality: int) -> bytes:
    """重编码 JPEG，并把原 XMP 段原样搬回新文件。"""
    loc = get_xmp_segment(jpg)
    if not loc:
        raise ValueError("未找到 XMP")
    s, e = loc
    xmp_seg = jpg[s:e]
    img = Image.open(io.BytesIO(jpg))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality, optimize=True,
             exif=img.info.get("exif", b""),
             icc_profile=img.info.get("icc_profile"))
    new = buf.getvalue()
    pos = 2                                  # 插在开头连续的 APP0/APP1 之后
    for mk, _, end in parse_segments(new):
        if mk in (0xE0, 0xE1): pos = end
        else: break
    return new[:pos] + xmp_seg + new[pos:]
