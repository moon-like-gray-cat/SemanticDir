import os
import json
import keyboard
import win32gui
import win32com.client
import pythoncom
from urllib.parse import unquote

# 获取当前脚本所在目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "../../config.json")


def load_hotkey_from_config():
    """从 config.json 中读取热键配置"""
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("hotkey", "alt+j")  # 默认 alt+j
    except Exception as e:
        print(f"[Util] 加载配置文件失败: {e}")
    return "alt+j"


def get_active_explorer_path():
    """获取最前端资源管理器路径 (已修复 CoInitialize 报错)"""
    try:
        # 在回调线程中必须初始化 COM
        pythoncom.CoInitialize()

        active_hwnd = win32gui.GetForegroundWindow()
        window_title = win32gui.GetWindowText(active_hwnd)
        shell = win32com.client.Dispatch("Shell.Application")

        for window in shell.Windows():
            if int(window.hwnd) == active_hwnd:
                url = window.LocationURL
                if url and url.startswith("file:///"):
                    # 转换路径格式
                    raw_path = url.replace("file:///", "").replace("/", "\\")
                    final_path = unquote(raw_path)
                    if os.path.exists(final_path):
                        return final_path, window_title
        return None, window_title
    except Exception as e:
        print(f"[Util] 获取路径异常: {e}")
        return None, "Error"
    finally:
        pythoncom.CoUninitialize()


def register_dynamic_hotkey(callback):
    """
    从 JSON 加载热键，先移除旧的，再注册新的
    """
    key_combo = load_hotkey_from_config()

    try:
        # 1. 尝试移除已存在的同名热键，防止重复监听报错
        try:
            keyboard.remove_hotkey(key_combo)
        except:
            pass

        # 2. 注册新的热键
        keyboard.add_hotkey(key_combo, callback, suppress=False)
        print(f"[Util] 已从配置加载并注册热键: '{key_combo}'")

    except Exception as e:
        print(f"[Util] 热键注册失败: {e}")
        print("提示：如果报错权限不足，请尝试以管理员身份运行。")


def open_dir(path):
    """
    打开指定的文件夹路径
    :param path: 目标文件夹的绝对路径
    :return: (bool, message) 成功状态和提示信息
    """
    if not path:
        return False, "路径为空"

    if not os.path.exists(path):
        return False, f"路径不存在: {path}"

    try:
        # os.startfile 相当于在资源管理器中双击该文件夹
        os.startfile(os.path.abspath(path))
        return True, "成功打开"
    except Exception as e:
        return False, f"打开文件夹失败: {e}"


# --- 测试逻辑 ---
if __name__ == "__main__":
    print("=== 工具类测试模式 ===")


    # 1. 测试热键与路径抓取
    def on_hotkey_pressed():
        path, title = get_active_explorer_path()
        if path:
            print(f"\n[触发成功] 当前路径: {path}")
            # 2. 测试打开文件夹功能 (这里尝试打开当前捕获路径的父目录作为演示)
            # parent = os.path.dirname(path)
            # open_dir(parent)
        else:
            print(f"\n[触发提醒] 当前窗口不是文件夹 (标题: {title})")


    register_dynamic_hotkey(on_hotkey_pressed)

    print("按下配置中的热键测试路径抓取，按下 ESC 退出。")
    keyboard.wait("esc")