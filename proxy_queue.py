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
        # 已被消费出去的代理（只增不减，供查询接口查看）
        self._used = []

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

    def snapshot(self):
        """返回队列当前的浅拷贝 [(row_no, proxy), ...]"""
        with self._lock:
            return list(self._queue)

    def mark_used(self, row_no, proxy):
        """消费后记录已使用的代理（只增不删，供查询接口使用）"""
        with self._lock:
            self._used.append((row_no, proxy))

    def used_snapshot(self):
        """返回已使用代理的浅拷贝 [(row_no, proxy), ...]"""
        with self._lock:
            return list(self._used)

    def clear(self, include_used=False):
        """清空队列
        默认只清空待用队列（_queue + _row_set），
        include_used=True 时连同已使用列表一起清空。
        返回被清空的条目数。
        """
        with self._lock:
            cleared = len(self._queue)
            self._queue.clear()
            self._row_set.clear()
            if include_used:
                cleared += len(self._used)
                self._used.clear()
            return cleared