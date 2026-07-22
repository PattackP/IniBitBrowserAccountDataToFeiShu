# -*- coding: utf-8 -*-
# proxy_queue.py
# 代理内存队列：FIFO，线程安全，仅在内存中维护，不持久化
import threading
from collections import deque


class ProxyQueue:
    def __init__(self):
        self._queue = deque()
        # 记录已入队代理对应的飞书行号，避免重复入队
        self._row_set = set()
        self._lock = threading.Lock()

    def push_if_new(self, row_no, proxy):
        """加入新代理（行号 + 代理字符串均未入队时），保持按行号 FIFO 顺序"""
        with self._lock:
            if row_no in self._row_set:
                return False
            self._queue.append((row_no, proxy))
            self._row_set.add(row_no)
            return True

    def take(self):
        """取出队首代理，返回 (row_no, proxy) 或 None"""
        with self._lock:
            if not self._queue:
                return None
            return self._queue.popleft()

    def size(self):
        """当前队列长度"""
        with self._lock:
            return len(self._queue)