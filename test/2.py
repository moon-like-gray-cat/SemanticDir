import win32gui
import win32com.client
from urllib.parse import unquote
import os
import time


def get_active_explorer_path():
    try:
        # 1. 获取最前端窗口句柄
        active_hwnd = win32gui.GetForegroundWindow()
        # 获取窗口标题，方便调试看当前识别的是哪个窗口
        window_text = win32gui.GetWindowText(active_hwnd)

        # 2. 连接 Shell 接口
        shell = win32com.client.Dispatch("Shell.Application")

        # 3. 遍历资源管理器窗口
        for window in shell.Windows():
            if int(window.hwnd) == active_hwnd:
                url = window.LocationURL
                if url.startswith("file:///"):
                    # 转换路径格式
                    raw_path = url.replace("file:///", "").replace("/", "\\")
                    final_path = unquote(raw_path)

                    if os.path.exists(final_path):
                        return final_path, window_text

        return None, window_text
    except Exception as e:
        return f"Error: {e}", ""


if __name__ == "__main__":
    print("=== 资源管理器路径识别测试 ===")
    print("程序每秒检测一次。请切换到任意文件夹窗口看效果...")
    print("按下 Ctrl + C 停止测试\n")

    try:
        last_path = ""
        while True:
            path, title = get_active_explorer_path()

            if path and path != last_path:
                print(f"   识别成功！")
                print(f"   窗口标题: {title}")
                print(f"   文件夹路径: {path}")
                print("-" * 30)
                last_path = path
            elif not path:
                # 为了不让控制台刷屏，只在没找到时静默，或者你可以取消下面这行的注释
                # print(f"当前焦点窗口不是文件夹: {title}")
                pass

            time.sleep(1)
    except KeyboardInterrupt:
        print("\n测试已停止。")