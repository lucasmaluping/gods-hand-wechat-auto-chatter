import subprocess
import os

# 校准工具：抓取全屏截图，帮助确认微信各个区域的坐标
# 请在运行前确保微信已在 Desktop 1 全屏

def capture_debug():
    if not os.path.exists("debug"): os.mkdir("debug")
    filename = "debug/full_screen_calibration.png"
    print(f"📸 正在抓取全屏截图进行校准: {filename}")
    # 不带 -R 参数表示全屏
    subprocess.run(["screencapture", filename])
    print("✅ 截图已完成。请查看该图片，确认左侧消息区域和底部输入框的坐标。")

if __name__ == "__main__":
    capture_debug()
