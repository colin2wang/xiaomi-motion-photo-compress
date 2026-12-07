"""命令行入口：读取 config.yml，扫描输入目录，逐个压缩，汇总报告。

所有参数（输入目录、压缩选项、输出后缀等）都在 config.yml 中配置，
本入口不接受任何命令行参数。
"""
from __future__ import annotations

import sys
from pathlib import Path

from .config import load_config
from .core import compress_motion_photo


def main() -> int:
    cfg = load_config()

    src_dir = Path(cfg.input_dir)
    if not src_dir.is_dir():
        print(f"错误: 输入目录不存在: {src_dir}", file=sys.stderr)
        return 2
    files = sorted(p for p in src_dir.glob(cfg.input_pattern) if p.is_file())
    if not files:
        print(f"输入目录中没有匹配 {cfg.input_pattern} 的文件: {src_dir}", file=sys.stderr)
        return 1
    # 已带后缀的文件跳过，避免把上一轮输出再压一遍
    todo = [p for p in files if not p.stem.endswith(cfg.output_suffix)]
    skipped = len(files) - len(todo)
    if skipped:
        print(f"跳过 {skipped} 个已带后缀 {cfg.output_suffix} 的文件")

    ok = failed = 0
    total_in = total_out = 0
    for i, src in enumerate(todo, 1):
        dst = src.with_name(src.stem + cfg.output_suffix + src.suffix)
        print(f"[{i}/{len(todo)}] {src.name}")
        try:
            old_size, new_size = compress_motion_photo(src, dst, cfg)
        except Exception as e:
            failed += 1
            print(f"  失败: {e}")
        else:
            ok += 1
            total_in += old_size
            total_out += new_size
            pct = (1 - new_size / old_size) * 100
            print(f"  {old_size / 1e6:.2f}MB -> {new_size / 1e6:.2f}MB (减小 {pct:.1f}%)")

    print(f"\n完成: 成功 {ok}，失败 {failed}，跳过 {skipped}")
    if total_in:
        pct = (1 - total_out / total_in) * 100
        print(f"总大小: {total_in / 1e6:.2f}MB -> {total_out / 1e6:.2f}MB (压缩率 {pct:.1f}%)")
    return 1 if failed else 0
