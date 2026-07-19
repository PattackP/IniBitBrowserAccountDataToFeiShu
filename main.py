# -*- coding: utf-8 -*-
#main.py
import sys
import base64
import datetime
from io import BytesIO
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QTextEdit,
    QLineEdit, QLabel, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout
)
from PyQt5.QtGui import QFont, QCursor
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer  # 新增QTimer用于定时任务
from PyQt5.QtCore import QCoreApplication
import pyautogui  # Windows桌面截图
from PIL import Image  # 截图压缩
import requests

# 导入你的核心业务逻辑
from data_sync_service import sync_data
import os
from config import UPLOAD_SCREENSHOT_API  # 从配置文件导入API地址


# 多线程执行核心业务（避免GUI卡死）
class SyncThread(QThread):
    result_signal = pyqtSignal(str)  # 定义信号，用于传递返回结果

    def __init__(self, sheet_id, spreadsheet_token, bit_port):
        super().__init__()
        self.sheet_id = sheet_id
        self.spreadsheet_token = spreadsheet_token
        self.bit_port = bit_port

    def run(self):
        """执行核心同步逻辑"""
        try:
            self.result_signal.emit("正在执行创建比特账号操作...\n")
            self.result_signal.emit("正在验证参数和飞书连接...\n")
            # 调用原有核心业务函数
            success, msg = sync_data(self.sheet_id, self.spreadsheet_token, self.bit_port)
            # 拼接最终结果
            final_result = f"\n操作结果：\n{msg}\n"
            if success:
                final_result = "✅ " + final_result
            else:
                final_result = "❌ " + final_result
            self.result_signal.emit(final_result)
        except Exception as e:
            error_msg = f"\n❌ 操作异常：{str(e)}\n"
            self.result_signal.emit(error_msg)

# ---------------- 新增：截图上传线程（避免阻塞GUI）----------------
class ScreenshotUploadThread(QThread):
    upload_signal = pyqtSignal(str)

    def __init__(self, terminal_id):
        super().__init__()
        self.terminal_id = terminal_id
        self.is_running = True

    def run(self):
        """执行截图+压缩+上传（仅该请求绕过代理，不影响全局代理）"""
        if not self.terminal_id.strip():
            self.upload_signal.emit("❌ 终端标识为空，跳过截图上传")
            return

        try:
            # 1. Windows桌面截图（pyautogui仅支持Windows，符合需求）
            screenshot = pyautogui.screenshot()

            # 2. 压缩截图（JPG格式，低质量仅保留轮廓）
            img_buffer = BytesIO()
            screenshot.save(img_buffer, format='JPEG', quality=10, optimize=True)
            img_buffer.seek(0)

            # 3. Base64编码（方便HTTP传输，无需上传文件）
            screenshot_base64 = base64.b64encode(img_buffer.read()).decode('utf-8')

            # 4. 向项目B上传截图
            payload = {
                "terminal_id": self.terminal_id.strip(),
                "screenshot_base64": screenshot_base64,
                "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # ---------------- 新增：强制该请求绕过所有代理（核心修改）----------------
            # 创建一个不信任系统环境变量的Session，从而忽略任何系统级的代理设置
            with requests.Session() as session:
                session.trust_env = False  # 关键：禁止会话信任环境配置

                # 5. 发送POST请求
                response = session.post(
                    UPLOAD_SCREENSHOT_API,
                    json=payload,
                    timeout=10
                )

            if response.status_code == 200 and response.json().get("success"):
                self.upload_signal.emit(f"✅ {self.terminal_id} 截图上传成功")
            else:
                self.upload_signal.emit(f"❌ {self.terminal_id} 截图上传失败：{response.text}")

        except Exception as e:
            self.upload_signal.emit(f"❌ {self.terminal_id} 截图/上传异常：{str(e)}")

    def stop(self):
        """停止线程"""
        self.is_running = False

# 主GUI窗口类
class BitAccountCreatorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.terminal_id = ""
        self.screenshot_timer = None  # 定时任务器
        self.upload_thread = None     # 截图上传线程
        self.init_ui()
        self.init_screenshot_timer()  # 初始化20秒定时截图

    def init_ui(self):
        """初始化GUI界面"""
        # 1. 窗口基础配置
        self.setWindowTitle("比特账号创建工具（带终端截图上传）")
        self.setFixedSize(1280, 720)  # 固定窗口大小
        QCoreApplication.setApplicationName("比特账号创建工具")

        # 2. 设置柔和渐变背景（去掉外部图片，代码内实现）
        # self.setStyleSheet("""
        #     QMainWindow {
        #         background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
        #                                    stop:0 #E0F7FA, stop:0.5 #E8F5E9, stop:1 #F3E5F5);
        #     }
        # """)

        # 3. 全局字体配置（美观）
        self.font_normal = QFont()
        self.font_normal.setPointSize(12)
        self.font_bold = QFont()
        self.font_bold.setPointSize(14)
        self.font_bold.setBold(True)
        self.font_title = QFont()
        self.font_title.setPointSize(18)
        self.font_title.setBold(True)

        # 4. 构建中心部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(80, 60, 80, 60)
        main_layout.setSpacing(30)

        # 5. 添加标题
        title_label = QLabel("比特账号创建工具")
        title_label.setFont(self.font_title)
        title_label.setAlignment(Qt.AlignCenter)
        # title_label.setStyleSheet("color: #2F4F4F;")
        main_layout.addWidget(title_label)

        # 6. 构建输入区域（使用QFormLayout优化对齐）
        input_widget = QWidget()
        form_layout = QFormLayout(input_widget)
        form_layout.setSpacing(20)
        form_layout.setLabelAlignment(Qt.AlignRight)

        # 创建和配置输入字段的通用样式
        # line_edit_style = """
        #     QLineEdit {
        #         padding: 12px;
        #         border: 2px solid #B0C4DE;
        #         border-radius: 8px;
        #         background-color: #FFFFFF;
        #         color: #2F4F4F;
        #     }
        #     QLineEdit:focus {
        #         border: 2px solid #4169E1;
        #         outline: none;
        #     }
        # """

        # 6.1 终端标识
        self.terminal_input = QLineEdit()
        self.terminal_input.setFont(self.font_normal)
        self.terminal_input.setPlaceholderText("请输入本终端唯一标识（如PC-001、Office-01）")
        # self.terminal_input.setStyleSheet(line_edit_style)
        self.terminal_input.textChanged.connect(self.update_terminal_id)
        terminal_label = QLabel("终端标识：")
        terminal_label.setFont(self.font_bold)
        # terminal_label.setStyleSheet("color: #2F4F4F;")
        form_layout.addRow(terminal_label, self.terminal_input)

        # 6.2 Sheet ID
        self.sheetid_input = QLineEdit()
        self.sheetid_input.setFont(self.font_normal)
        self.sheetid_input.setPlaceholderText("请输入飞书工作表ID（如3eb130）")
        # self.sheetid_input.setStyleSheet(line_edit_style)
        sheetid_label = QLabel("Sheet ID：")
        sheetid_label.setFont(self.font_bold)
        # sheetid_label.setStyleSheet("color: #2F4F4F;")
        form_layout.addRow(sheetid_label, self.sheetid_input)

        # 6.3 表格令牌
        self.token_input = QLineEdit()
        self.token_input.setFont(self.font_normal)
        self.token_input.setPlaceholderText("请输入飞书表格Token（如ZmTWwo0VHiOXakk5M3PcEOKonzb）")
        # self.token_input.setStyleSheet(line_edit_style)
        token_label = QLabel("表格令牌：")
        token_label.setFont(self.font_bold)
        # token_label.setStyleSheet("color: #2F4F4F;")
        form_layout.addRow(token_label, self.token_input)

        # 6.4 比特端口
        self.port_input = QLineEdit()
        self.port_input.setFont(self.font_normal)
        self.port_input.setPlaceholderText("请输入比特浏览器API端口（如54345）")
        self.port_input.setText("54345")
        # self.port_input.setStyleSheet(line_edit_style)
        port_label = QLabel("比特端口：")
        port_label.setFont(self.font_bold)
        # port_label.setStyleSheet("color: #2F4F4F;")
        form_layout.addRow(port_label, self.port_input)

        main_layout.addWidget(input_widget)

        # 7. 添加「创建比特账号」按钮（超链接样式）
        self.create_btn = QPushButton("创建比特账号")
        self.create_btn.setFont(self.font_bold)
        self.create_btn.setCursor(QCursor(Qt.PointingHandCursor))  # 手型光标
        # self.create_btn.setStyleSheet("""
        #     QPushButton {
        #         padding: 15px 30px;
        #         border: none;
        #         border-radius: 10px;
        #         background-color: #4169E1;
        #         color: white;
        #     }
        #     QPushButton:hover {
        #         background-color: #1E90FF;
        #         transform: scale(1.05);
        #     }
        #     QPushButton:pressed {
        #         background-color: #0000CD;
        #         transform: scale(0.98);
        #     }
        # """)
        # 绑定按钮点击事件
        self.create_btn.clicked.connect(self.on_create_click)
        main_layout.addWidget(self.create_btn, alignment=Qt.AlignCenter)

        # 8. 添加结果显示区域（修复重影：不透明背景）
        result_label = QLabel("操作结果：")
        result_label.setFont(self.font_bold)
        # result_label.setStyleSheet("color: #2F4F4F;")
        main_layout.addWidget(result_label)

        self.result_text = QTextEdit()
        self.result_text.setFont(self.font_normal)
        self.result_text.setReadOnly(True)  # 只读，不可编辑
        # self.result_text.setStyleSheet("""
        #     QTextEdit {
        #         padding: 15px;
        #         border: 2px solid #B0C4DE;
        #         border-radius: 8px;
        #         background-color: #FFFFFF;  /* 完全不透明背景，解决重影 */
        #         color: #2F4F4F;
        #         line-height: 1.5;
        #     }
        # """)
        self.result_text.setFixedHeight(200)
        main_layout.addWidget(self.result_text)

        # 9. 初始化结果文本
        init_msg = "欢迎使用比特账号创建工具！\n1. 填写上方终端标识（必填，用于截图上传）\n2. 填写Sheet ID和表格令牌\n3. 点击「创建比特账号」按钮\n4. 下方查看操作结果\n5. 终端将每20秒自动上传桌面截图至项目B服务器"
        self.result_text.setText(init_msg)

    def update_terminal_id(self):
        """更新终端标识"""
        self.terminal_id = self.terminal_input.text()

    def init_screenshot_timer(self):
        """初始化20秒定时截图上传任务"""
        self.screenshot_timer = QTimer()
        self.screenshot_timer.setInterval(20 * 1000)  # 20秒（毫秒）
        self.screenshot_timer.timeout.connect(self.start_screenshot_upload)
        self.screenshot_timer.start()  # 启动定时任务

    def start_screenshot_upload(self):
        """启动截图上传线程"""
        if not self.terminal_id:
            return
        if self.upload_thread and self.upload_thread.isRunning():
            return

        self.upload_thread = ScreenshotUploadThread(self.terminal_id)
        self.upload_thread.upload_signal.connect(self.append_result)
        self.upload_thread.start()

    def on_create_click(self):
        """按钮点击事件：执行创建比特账号逻辑"""
        # 1. 获取输入参数并清洗
        sheet_id = self.sheetid_input.text().strip()
        spreadsheet_token = self.token_input.text().strip()
        bit_port = self.port_input.text().strip()

        # 2. 校验参数
        if not sheet_id:
            self.result_text.append("\n❌ 错误：Sheet ID不能为空！")
            return
        if not spreadsheet_token:
            self.result_text.append("\n❌ 错误：表格令牌不能为空！")
            return
        if not bit_port:
            self.result_text.append("\n❌ 错误：比特端口不能为空！")
            return

        # 3. 清空原有结果
        self.result_text.setText("正在执行操作...\n")

        # 4. 启动多线程执行核心逻辑
        self.sync_thread = SyncThread(sheet_id, spreadsheet_token, bit_port)
        self.sync_thread.result_signal.connect(self.append_result)
        self.sync_thread.start()

    def append_result(self, msg):
        """追加显示结果到文本框"""
        self.result_text.append(msg)

    def closeEvent(self, event):
        """窗口关闭事件：停止定时任务和线程"""
        if self.screenshot_timer:
            self.screenshot_timer.stop()
        if self.upload_thread and self.upload_thread.isRunning():
            self.upload_thread.stop()
            self.upload_thread.wait()
        event.accept()

# 程序入口
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BitAccountCreatorGUI()
    window.show()
    sys.exit(app.exec_())