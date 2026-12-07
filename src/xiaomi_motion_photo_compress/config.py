"""配置加载：YAML 文件 + 内置默认值。"""
from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml

CONFIG_FILENAME = "config.yml"


@dataclass(frozen=True)
class AppConfig:
    """压缩参数与批处理行为。"""

    input_dir: str = "."                 # 输入目录（相对路径基于运行目录）
    jpeg_quality: int | None = None      # None = 不重编码 JPEG，只压视频（最稳）
    video_height: int = 720               # 视频缩放目标高度（不超过原高度）
    video_crf: int = 26                  # 视频编码 CRF（越小越清晰、体积越大）
    output_suffix: str = "_compressed"    # 输出文件名后缀：原名+后缀
    input_pattern: str = "*.jpg"         # 输入目录中参与处理的文件匹配模式


def _project_root() -> Path:
    # 源码运行时: src/xiaomi_motion_photo_compress/config.py -> 项目根
    return Path(__file__).resolve().parents[2]


def _check(cfg: AppConfig, path: Path) -> None:
    """YAML 是用户可编辑的输入，在边界做轻量类型校验。"""
    if not isinstance(cfg.input_dir, str) or not cfg.input_dir:
        raise ValueError(f"{path}: input_dir 必须是非空字符串")
    if cfg.jpeg_quality is not None and (
            not isinstance(cfg.jpeg_quality, int) or not 1 <= cfg.jpeg_quality <= 100):
        raise ValueError(f"{path}: jpeg_quality 必须是 1-100 的整数或留空")
    if not isinstance(cfg.video_height, int) or cfg.video_height <= 0:
        raise ValueError(f"{path}: video_height 必须是正整数")
    if not isinstance(cfg.video_crf, int) or not 0 <= cfg.video_crf <= 51:
        raise ValueError(f"{path}: video_crf 必须是 0-51 的整数")
    if not isinstance(cfg.output_suffix, str) or not cfg.output_suffix:
        raise ValueError(f"{path}: output_suffix 必须是非空字符串")
    if not isinstance(cfg.input_pattern, str) or not cfg.input_pattern:
        raise ValueError(f"{path}: input_pattern 必须是非空字符串")


def load_config() -> AppConfig:
    """读取 YAML 配置；未找到文件时回退内置默认值。

    查找顺序：./config.yml > 项目根目录 config.yml > 内置默认值。
    """
    for p in (Path.cwd() / CONFIG_FILENAME, _project_root() / CONFIG_FILENAME):
        if p.is_file():
            with open(p, encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            if not isinstance(data, dict):
                raise ValueError(f"{p}: 顶层必须是键值映射")
            known = {fl.name for fl in fields(AppConfig)}
            unknown = set(data) - known
            if unknown:
                raise ValueError(
                    f"{p}: 未知配置项: {', '.join(sorted(unknown))}"
                    f"（可用: {', '.join(sorted(known))}）")
            cfg = AppConfig(**data)
            _check(cfg, p)
            return cfg

    print(f"提示: 未找到 {CONFIG_FILENAME}，使用内置默认参数（可用 --config 指定）")
    return AppConfig()
