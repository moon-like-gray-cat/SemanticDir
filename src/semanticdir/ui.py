import os
from PySide6.QtWidgets import (QMessageBox, QInputDialog,
                               QSystemTrayIcon, QMenu)
from PySide6.QtCore import Qt, Signal, QEvent, QCoreApplication
from PySide6.QtGui import QColor, QAction, QIcon


from PySide6.QtWidgets import (QWidget, QLineEdit, QVBoxLayout, QHBoxLayout, QLabel,
                               QGraphicsDropShadowEffect, QPushButton, QListWidget,
                               QListWidgetItem, QApplication)


class SayOpenUI(QWidget):
    search_triggered = Signal(str)
    save_triggered = Signal(str)
    manage_requested = Signal()
    delete_requested = Signal(str)
    update_requested = Signal(str, str)
    # 【新增】必须定义这个信号，否则托盘退出会报错
    exit_app_requested = Signal()

    def __init__(self):
        super().__init__()
        self.init_ui()
        # 安装事件过滤器，监听焦点失去事件
        self.installEventFilter(self)

        # 初始化托盘图标
        self.setup_tray()

    def setup_tray(self):
        """配置系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setToolTip("言开文件 - SayOpenDir")

        # 1. 获取图标路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(current_dir, "../../logo.png")

        # 2. 设置图标
        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
            self.tray_icon.setIcon(icon)
            self.setWindowIcon(icon)  # 同时设置窗口图标
        else:
            # 保底方案：使用系统自带的计算机图标
            self.tray_icon.setIcon(self.style().standardIcon(QPushButton().style().SP_ComputerIcon))

        # 3. 创建右键菜单
        tray_menu = QMenu()

        show_action = QAction("显示搜索框", self)
        show_action.triggered.connect(self.show_and_focus)  # 改进显示逻辑

        exit_action = QAction("彻底退出程序", self)
        # 这里建议发射信号给 main.py 处理退出，也可以直接调用 quit
        exit_action.triggered.connect(QCoreApplication.quit)

        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(exit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def show_and_focus(self):
        """显示窗口并强制夺取焦点"""
        self.show()
        self.activateWindow()
        self.raise_()
        self.input_field.setFocus()

    def init_ui(self):
        self.setFixedWidth(650)
        self.setFixedHeight(100)

        # 设置窗口属性
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)

        # --- 顶部输入区域 ---
        self.top_container = QWidget()
        self.top_layout = QHBoxLayout(self.top_container)
        self.top_layout.setContentsMargins(0, 0, 0, 0)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("搜索描述... 或输入 '+标签' 记录当前目录")
        self.input_field.setFixedHeight(60)
        self.input_field.setStyleSheet("""
            QLineEdit {
                background-color: rgba(30, 30, 30, 245);
                border: 2px solid #3d3d3d;
                border-radius: 15px;
                color: white;
                font-size: 18px;
                padding-left: 15px;
            }
        """)

        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFixedSize(40, 40)
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #2b2b2b;
                color: #888888;
                border-radius: 20px;
                font-size: 20px;
                border: 1px solid #3d3d3d;
            }
            QPushButton:hover { color: #00f0ff; border-color: #00f0ff; }
        """)
        self.settings_btn.clicked.connect(self.toggle_manage_view)

        self.top_layout.addWidget(self.input_field)
        self.top_layout.addWidget(self.settings_btn)

        # --- 管理列表 ---
        self.list_widget = QListWidget()
        self.list_widget.setHidden(True)
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: rgba(35, 35, 35, 245);
                border: 1px solid #3d3d3d;
                border-radius: 10px;
                color: #cccccc;
                margin-top: 10px;
            }
            QListWidget::item { padding: 0px; border-bottom: 1px solid #2a2a2a; }
            QListWidget::item:selected { background-color: #444; color: #00f0ff; }
        """)
        # self.list_widget.itemDoubleClicked.connect(self.handle_item_edit)

        # 发光效果
        self.glow = QGraphicsDropShadowEffect(self)
        self.glow.setBlurRadius(20)
        self.glow.setColor(QColor(0, 150, 255, 0))
        self.input_field.setGraphicsEffect(self.glow)

        self.main_layout.addWidget(self.top_container)
        self.main_layout.addWidget(self.list_widget)

        self.input_field.returnPressed.connect(self.handle_return)

# 失去焦点的隐藏逻辑
    def eventFilter(self, obj, event):
        if event.type() == QEvent.WindowDeactivate:
            # 只有没有子弹窗时才隐藏
            if not self.findChildren(QMessageBox) and not self.findChildren(QInputDialog):
                self.hide_and_reset()
        return super().eventFilter(obj, event)

    def hide_and_reset(self):
        self.list_widget.setHidden(True)
        self.setFixedHeight(100)
        self.input_field.clear()
        self.hide()

    def handle_return(self):
        text = self.input_field.text().strip()
        if not text: return

        if text.startswith("+"):
            tag_content = text[1:].strip()
            self.save_triggered.emit(tag_content)
            self.input_field.clear()
            self.input_field.setPlaceholderText(f"已尝试记录: {tag_content}")
        else:
            # 仅发射信号，由 main.py 处理成功后的 hide_and_reset()
            self.search_triggered.emit(text)

    def toggle_manage_view(self):
        if self.list_widget.isHidden():
            self.manage_requested.emit()
            self.list_widget.setHidden(False)
            self.setFixedHeight(450)
        else:
            self.list_widget.setHidden(True)
            self.setFixedHeight(100)

    def refresh_list(self, items):
        """重新构造列表，使用自定义 Widget 实现原地编辑"""
        self.list_widget.clear()
        for path, tags in items:
            # 1. 创建 QListWidgetItem
            item = QListWidgetItem(self.list_widget)
            item.setSizeHint(self.get_item_size())  # 设置行高

            # 2. 创建自定义的行容器
            row_widget = QWidget()
            layout = QHBoxLayout(row_widget)
            layout.setContentsMargins(10, 2, 10, 2)

            # 路径显示 (QLabel) - 设为灰色，较小，不可编辑
            path_label = QLabel(f"📂 {os.path.basename(path)}")
            path_label.setToolTip(path)  # 悬停显示完整路径
            path_label.setFixedWidth(120)
            path_label.setStyleSheet("color: #888; font-size: 12px;")

            # 标签输入框 (QLineEdit) - 双击或点击即可修改
            tag_edit = QLineEdit(tags)
            tag_edit.setStyleSheet("""
                QLineEdit {
                    background: transparent;
                    border: 1px solid transparent;
                    color: #00f0ff;
                    padding: 4px;
                }
                QLineEdit:focus {
                    background: #333;
                    border: 1px solid #444;
                    border-radius: 4px;
                }
            """)
            # 当用户修改完按回车时触发更新
            tag_edit.returnPressed.connect(lambda p=path, e=tag_edit: self.update_requested.emit(p, e.text()))

            # 删除按钮 (减号)
            del_btn = QPushButton("—")
            del_btn.setFixedSize(24, 24)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setStyleSheet("""
                QPushButton {
                    background: #442222;
                    color: #ff5555;
                    border-radius: 12px;
                    font-weight: bold;
                }
                QPushButton:hover { background: #aa0000; color: white; }
            """)
            # del_btn.clicked.connect(lambda p=path: self.delete_requested.emit(p))
            # 使用 *args 接收并忽略点击信号传来的任何参数
            del_btn.clicked.connect(lambda *args, p=path: self.delete_requested.emit(p))
            # 组合布局
            layout.addWidget(path_label)
            layout.addWidget(tag_edit)
            layout.addStretch()  # 弹簧挤压
            layout.addWidget(del_btn)

            # 3. 将自定义 Widget 塞进 Item
            self.list_widget.setItemWidget(item, row_widget)

    def get_item_size(self):
        from PySide6.QtCore import QSize
        return QSize(0, 45)  # 每一行的高度

    def handle_item_edit(self, item):
        path = item.data(Qt.UserRole)
        old_tags = item.data(Qt.AccessibleDescriptionRole)

        msg = QMessageBox(self)
        msg.setWindowTitle("管理条目")
        msg.setText(f"路径: {path}")
        edit_btn = msg.addButton("修改标签", QMessageBox.ActionRole)
        del_btn = msg.addButton("删除", QMessageBox.DestructiveRole)
        msg.addButton("取消", QMessageBox.RejectRole)
        msg.exec()

        if msg.clickedButton() == edit_btn:
            new, ok = QInputDialog.getText(self, "更新", "输入新标签:", QLineEdit.Normal, old_tags)
            if ok and new: self.update_requested.emit(path, new)
        elif msg.clickedButton() == del_btn:
            self.delete_requested.emit(path)

    def set_glow(self, color_hex="#00f0ff"):
        self.glow.setColor(QColor(color_hex))
        self.glow.setBlurRadius(40)

    def show_message(self, msg, is_error=False):
        self.input_field.setPlaceholderText(msg)
        if is_error: self.set_glow("#ff4b2b")