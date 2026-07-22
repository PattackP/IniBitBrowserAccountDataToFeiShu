# -*- coding: utf-8 -*-
# proxy_scheduler.py
# 代理调度器：每 10 秒从飞书表格拉取"空闲"代理写入内存队列
import threading
import time
from feishu_client import FeishuClient, STATUS_IDLE


class ProxyScheduler:
    POLL_INTERVAL_SECONDS = 10

    def __init__(self, feishu_client: FeishuClient, proxy_queue):
        self.feishu_client = feishu_client
        self.proxy_queue = proxy_queue
        self._stop_event = threading.Event()
        self._thread = None
        self.last_error = ""

    def start(self):
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self):
        while not self._stop_event.is_set():
            try:
                self._refresh_once()
                self.last_error = ""
            except Exception as e:
                self.last_error = f"代理调度异常: {e}"
            self._stop_event.wait(self.POLL_INTERVAL_SECONDS)

    def _refresh_once(self):
        from feishu_client import STATUS_EMPTY_ALIASES
        rows = self.feishu_client.fetch_proxy_rows()
        for row_no, proxy, status in rows:
            if status in STATUS_EMPTY_ALIASES:
                self.proxy_queue.push_if_new(row_no, proxy)