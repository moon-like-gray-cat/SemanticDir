import keyboard
import time

def test_callback():
    print(" 快捷键成功触发了！")

keyboard.add_hotkey('alt+j', test_callback)

print("正在监听 Alt+J... 请按下试试（按 Ctrl+C 退出）")
keyboard.wait()