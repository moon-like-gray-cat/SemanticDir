import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QObject, Signal

# 导入核心逻辑与工具类
from semanticdir.core import SpeakOpenCore
from semanticdir.utils import get_active_explorer_path, register_dynamic_hotkey
from semanticdir.ui import SayOpenUI

class HotkeyBridge(QObject):
    triggered = Signal()


class SayOpenApp:
    def __init__(self):
        print("正在唤醒离线语义引擎，请稍候...")
        self.core = SpeakOpenCore()

        # 路径缓存
        self.current_active_path = None
        self.last_window_title = ""

        # 1. 初始化 UI 界面
        self.ui = SayOpenUI()

        # 2. 连接 UI 信号
        self.ui.search_triggered.connect(self.handle_search)
        self.ui.save_triggered.connect(self.handle_save)
        self.ui.manage_requested.connect(self.refresh_manage_list)
        self.ui.delete_requested.connect(self.handle_delete)
        self.ui.update_requested.connect(self.handle_update)

        # 【新增】连接托盘彻底退出信号
        self.ui.exit_app_requested.connect(QApplication.instance().quit)

        # 3. 建立热键桥梁
        self.bridge = HotkeyBridge()
        self.bridge.triggered.connect(self._show_ui_safely)

        # 4. 注册动态热键 (只注册一次)
        register_dynamic_hotkey(self.bridge.triggered.emit)

        print(f"--- 系统就绪 ---")
        current_hk = self.core.config.get('hotkey', 'alt+j')
        print(f"当前热键: {current_hk}")
        print("按下热键即可召唤搜索框。")

    # --- 管理逻辑 ---
    def refresh_manage_list(self):
        data = self.core.get_all_records()
        self.ui.refresh_list(data)

    def handle_delete(self, path):
        # 强制将 path 转为字符串，防止某些特殊情况下传进来的是布尔值
        if not isinstance(path, str):
            return

        if self.core.delete_record(path):
            # 这里的调用要确保 set_glow 内部没有逻辑冲突
            self.ui.set_glow("#ff4444")
            print(f"已从数据库删除: {path}")
            self.refresh_manage_list()

    def handle_update(self, path, new_tags):
        self.core.add_record(path, new_tags)
        self.ui.set_glow("#00ff88")
        # 更新完也刷新一下，或者不刷也行（因为输入框里已经是新词了）
        self.refresh_manage_list()

    # --- 核心交互逻辑 ---
    def _show_ui_safely(self):
        """强制从系统抢夺焦点并记录当前目录"""
        path, title = get_active_explorer_path()

        # 只有确实抓到了新路径才更新缓存，否则保留旧缓存
        if path:
            self.current_active_path = path
            print(f"[锁定路径]: {path}")
        self.last_window_title = title

        # 显示并置顶
        self.ui.show()
        self.ui.activateWindow()
        self.ui.raise_()

        # 强制聚焦输入框
        self.ui.input_field.setFocus(Qt.OtherFocusReason)
        self.ui.input_field.activateWindow()

    def handle_save(self, tags):
        """添加路径逻辑"""
        if not tags.strip():
            self.ui.show_message("请先输入标签", is_error=True)
            return

        if self.current_active_path:
            self.core.add_record(self.current_active_path, tags)
            self.ui.set_glow("#00ff88")
            self.ui.show_message(f"已记住：{tags}")
            # 注意：按照你的要求，保存成功后不执行 hide_and_reset()，方便连续操作
        else:
            self.ui.show_message(f"未匹配到文件夹 (当前窗口: {self.last_window_title})", is_error=True)

    def handle_search(self, query):
        """语义搜索逻辑"""
        if not query.strip():
            return

        target_path = self.core.search(query)

        if target_path and os.path.exists(target_path):
            try:
                os.startfile(target_path)
                # 【关键】：搜索并打开成功后才隐藏
                self.ui.hide_and_reset()
                self.current_active_path = None  # 成功打开后清空路径缓存
            except Exception as e:
                self.ui.show_message(f"打开失败: {e}", is_error=True)
        else:
            self.ui.show_message(f"未找到匹配项", is_error=True)
            self.ui.input_field.clear()


def main():
    app = QApplication(sys.argv)

    # 即使窗口关闭，程序依然在托盘运行
    app.setQuitOnLastWindowClosed(False)

    try:
        logic_manager = SayOpenApp()
    except Exception as e:
        print(f"程序启动失败: {e}")
        return

    sys.exit(app.exec())


if __name__ == "__main__":
    main()