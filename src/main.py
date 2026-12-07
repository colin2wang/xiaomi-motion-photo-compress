"""入口脚本：python src/main.py

所有参数（输入目录、压缩选项、输出后缀等）都在项目根目录 config.yml 中配置。
"""
import sys

from xiaomi_motion_photo_compress import main

if __name__ == "__main__":
    sys.exit(main())
