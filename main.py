# -*- coding: utf-8 -*-
#main.py
import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QTextEdit,
    QLineEdit, QLabel, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox
)
from PyQt5.QtGui import QFont, QCursor
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from config import (
    TARGET_WINDOW_COUNT, POLL_INTERVAL, BIT_BROWSER_PORT, API_HOST, API_PORT,
    FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_SPREADSHEET_TOKEN, FEISHU_SHEET_ID,
)
from window_pool_manager import WindowPoolManager
from api_server import run_api
from proxy_queue import ProxyQueue
from proxy_scheduler import ProxyScheduler
from feishu_client import FeishuClient


class PoolManagerThread(QThread):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager

    def run(self):
        self.manager.start()

    def stop(self):
        self.manager.stop()
        self.wait()


class ApiServerThread(QThread):
    def __init__(self, manager, proxy_queue, feishu_client, bit_port):
        super().__init__()
        self.manager = manager
        self.proxy_queue = proxy_queue
        self.feishu_client = feishu_client
        self.bit_port = bit_port

    def run(self):
        run_api(self.manager, proxy_queue=self.proxy_queue, feishu_client=self.feishu_client, bit_port=self.bit_port)


class BitWindowPoolGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.manager = None
        self.manager_thread = None
        self.api_thread = None
        self.status_timer = None
        self.proxy_queue = None
        self.feishu_client = None
        self.proxy_scheduler = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("比特窗口池管理器")
        self.setFixedSize(800, 680)

        self.font_normal = QFont()
        self.font_normal.setPointSize(12)
        self.font_bold = QFont()
        self.font_bold.setPointSize(14)
        self.font_bold.setBold(True)
        self.font_title = QFont()
        self.font_title.setPointSize(18)
        self.font_title.setBold(True)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(60, 40, 60, 40)
        main_layout.setSpacing(20)

        title_label = QLabel("比特窗口池管理器")
        title_label.setFont(self.font_title)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        target_info_label = QLabel(f"目标窗口数量：{TARGET_WINDOW_COUNT}")
        target_info_label.setFont(self.font_normal)
        target_info_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(target_info_label)

        api_info_label = QLabel(f"API 服务地址：http://{API_HOST}:{API_PORT}")
        api_info_label.setFont(self.font_normal)
        api_info_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(api_info_label)

        input_widget = QWidget()
        form_layout = QFormLayout(input_widget)
        form_layout.setSpacing(15)
        form_layout.setLabelAlignment(Qt.AlignRight)

        self.port_input = QLineEdit()
        self.port_input.setFont(self.font_normal)
        self.port_input.setText(str(BIT_BROWSER_PORT))
        port_label = QLabel("比特端口：")
        port_label.setFont(self.font_bold)
        form_layout.addRow(port_label, self.port_input)

        self.group_combo = QComboBox()
        self.group_combo.setFont(self.font_normal)
        self.group_combo.currentTextChanged.connect(self.on_group_changed)
        group_label = QLabel("选择分组：")
        group_label.setFont(self.font_bold)
        form_layout.addRow(group_label, self.group_combo)

        refresh_group_btn = QPushButton("刷新分组列表")
        refresh_group_btn.setFont(self.font_normal)
        refresh_group_btn.setCursor(QCursor(Qt.PointingHandCursor))
        refresh_group_btn.clicked.connect(self.refresh_group_list)
        form_layout.addRow("", refresh_group_btn)

        main_layout.addWidget(input_widget)

        self.status_label = QLabel("当前状态：未启动")
        self.status_label.setFont(self.font_bold)
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)

        self.count_label = QLabel(f"空闲窗口：0 / {TARGET_WINDOW_COUNT}")
        self.count_label.setFont(self.font_bold)
        self.count_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.count_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(30)

        self.start_btn = QPushButton("启动窗口池")
        self.start_btn.setFont(self.font_bold)
        self.start_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.start_btn.clicked.connect(self.on_start_click)

        self.stop_btn = QPushButton("停止窗口池")
        self.stop_btn.setFont(self.font_bold)
        self.stop_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.stop_btn.clicked.connect(self.on_stop_click)
        self.stop_btn.setEnabled(False)

        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.stop_btn)

        main_layout.addLayout(button_layout)

        result_label = QLabel("日志：")
        result_label.setFont(self.font_bold)
        main_layout.addWidget(result_label)

        self.result_text = QTextEdit()
        self.result_text.setFont(self.font_normal)
        self.result_text.setReadOnly(True)
        self.result_text.setFixedHeight(200)
        main_layout.addWidget(self.result_text)

        init_msg = "欢迎使用比特窗口池管理器！\n1. 确认比特端口正确（默认54345）\n2. 点击「刷新分组列表」获取分组\n3. 从下拉框选择要管理的分组\n4. 点击「启动窗口池」启动\n5. API 服务同时启动，可通过 /api/window/take 消费窗口\n6. 窗口被删除后系统自动补充到20个"
        self.result_text.setText(init_msg)

        self.status_timer = QTimer()
        self.status_timer.setInterval(POLL_INTERVAL * 1000)
        self.status_timer.timeout.connect(self.update_status)

        self.refresh_group_list()

    def refresh_group_list(self):
        """从比特浏览器刷新分组列表"""
        bit_port = self.port_input.text().strip()
        if not bit_port:
            self.append_result("\n❌ 错误：请先输入比特端口！")
            return

        try:
            bit_port = int(bit_port)
        except ValueError:
            self.append_result("\n❌ 错误：比特端口必须是数字！")
            return

        import requests
        self.group_combo.clear()
        try:
            url = f"http://127.0.0.1:{bit_port}/group/list"
            response = requests.post(url, json={"page": 0, "pageSize": 100, "all": True}, timeout=30)
            response.raise_for_status()
            result = response.json()
            if result.get("success"):
                groups = result.get("data", {}).get("list", [])
                group_names = [g.get("groupName", "") for g in groups if g.get("groupName")]
                for name in group_names:
                    self.group_combo.addItem(name)
                self.append_result(f"\n✅ 已刷新分组列表，共 {len(group_names)} 个分组")
            else:
                self.append_result(f"\n❌ 获取分组列表失败：{result.get('msg', '未知错误')}")
        except Exception as e:
            self.append_result(f"\n❌ 调用比特接口失败：{str(e)}")

    def on_start_click(self):
        bit_port = self.port_input.text().strip()
        if not bit_port:
            self.append_result("\n❌ 错误：比特端口不能为空！")
            return

        try:
            bit_port = int(bit_port)
        except ValueError:
            self.append_result("\n❌ 错误：比特端口必须是数字！")
            return

        group_name = self.group_combo.currentText().strip()
        if not group_name:
            self.append_result("\n❌ 错误：请先选择分组！")
            return

        self.manager = WindowPoolManager(group_name, TARGET_WINDOW_COUNT, bit_port)
        self.manager_thread = PoolManagerThread(self.manager)
        self.manager_thread.start()

        # 初始化代理队列 / 飞书客户端 / 代理调度器
        self.proxy_queue = ProxyQueue()
        self.feishu_client = FeishuClient(
            FEISHU_APP_ID, FEISHU_APP_SECRET,
            FEISHU_SPREADSHEET_TOKEN, FEISHU_SHEET_ID,
        )
        self.proxy_scheduler = ProxyScheduler(self.feishu_client, self.proxy_queue)
        self.proxy_scheduler.start()

        self.api_thread = ApiServerThread(self.manager, self.proxy_queue, self.feishu_client, bit_port)
        self.api_thread.start()

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.port_input.setEnabled(False)
        # 分组下拉框保持可用，允许运行时切换分组
        self.status_label.setText("当前状态：运行中")
        self.status_timer.start()

        self.append_result("\n✅ 窗口池管理器已启动")
        self.append_result(f"分组：{group_name}")
        self.append_result(f"目标窗口数量：{TARGET_WINDOW_COUNT}")
        self.append_result(f"API 服务：http://{API_HOST}:{API_PORT}")
        self.append_result("  - POST /api/window/take （消费窗口）")
        self.append_result("  - GET  /api/pool/status （查询状态）")

    def on_group_changed(self, new_group_name):
        """分组下拉框变化时，同步更新窗口池的分组"""
        new_group_name = (new_group_name or "").strip()
        if not new_group_name:
            return
        if self.manager is None:
            return
        if new_group_name == self.manager.group_name:
            return
        with self.manager.lock:
            self.manager.group_name = new_group_name
            # 清空旧的 idle_pool，下一次轮询会按新分组重新拉取
            self.manager.idle_pool.clear()
        self.append_result(f"\n🔄 已切换分组到：{new_group_name}")

    def on_stop_click(self):
        if self.proxy_scheduler:
            self.proxy_scheduler.stop()
        if self.manager:
            self.manager.stop()
        if self.manager_thread:
            self.manager_thread.stop()

        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.port_input.setEnabled(True)
        self.group_combo.setEnabled(True)
        self.status_label.setText("当前状态：已停止")
        self.status_timer.stop()
        self.proxy_queue = None
        self.feishu_client = None
        self.proxy_scheduler = None

        self.append_result("\n✅ 窗口池管理器已停止")

    def update_status(self):
        if self.manager:
            status = self.manager.get_status()
            self.count_label.setText(f"空闲窗口：{status['idle_count']} / {status['target_count']}")
            if status['last_error']:
                self.append_result(status['last_error'])

    def append_result(self, msg):
        self.result_text.append(msg)

    def closeEvent(self, event):
        if self.status_timer:
            self.status_timer.stop()
        if self.proxy_scheduler:
            self.proxy_scheduler.stop()
        if self.manager:
            self.manager.stop()
        if self.manager_thread and self.manager_thread.isRunning():
            self.manager_thread.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BitWindowPoolGUI()
    window.show()
    sys.exit(app.exec_())
