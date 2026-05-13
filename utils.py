"""工具函数模块"""
import platform
import threading
from PIL import Image, ImageDraw


def play_notification_sound() -> None:
    """播放通知声音"""
    system = platform.system()

    try:
        if system == "Windows":
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        elif system == "Darwin":
            import os
            os.system('afplay /System/Library/Sounds/Glass.aiff &')
        else:
            print('\a')
    except Exception:
        print('\a')


def create_tray_icon() -> Image.Image:
    """创建托盘图标"""
    size = 64
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 绘制番茄形状
    draw.ellipse([8, 16, 56, 60], fill=(220, 50, 50, 255))

    # 绘制叶子
    draw.ellipse([26, 4, 38, 20], fill=(50, 150, 50, 255))

    return image


def play_sound_async() -> None:
    """异步播放声音"""
    threading.Thread(target=play_notification_sound, daemon=True).start()
