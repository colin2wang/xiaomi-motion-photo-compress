"""小米动态照片压缩工具。

压缩手机动态照片（JPEG+内嵌视频）：ffmpeg 重压视频段、XMP 视频长度同步修补，
可选 JPEG 重编码。配置见项目根目录 config.yml。
"""
from .cli import main
from .config import AppConfig, load_config
from .core import compress_motion_photo, split, verify

__all__ = ["main", "AppConfig", "load_config", "compress_motion_photo", "split", "verify"]
