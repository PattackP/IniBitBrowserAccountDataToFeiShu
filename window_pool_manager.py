# -*- coding: utf-8 -*-
#window_pool_manager.py
import time
import threading
from bit_utils import get_group_windows, create_bit_window


class WindowPoolManager:
    def __init__(self, group_name, target_count, bit_port):
        self.group_name = group_name
        self.target_count = target_count
        self.bit_port = bit_port
        self.is_running = False
        self.last_error = ""
        # 窗口池：{window_id: window_name}，存储空闲窗口
        self.idle_pool = {}
        self.lock = threading.Lock()

    def start(self):
        """启动窗口池管理器"""
        self.is_running = True
        self.last_error = ""
        while self.is_running:
            try:
                self.check_and_supplement()
            except Exception as e:
                self.last_error = str(e)
            time.sleep(5)

    def stop(self):
        """停止窗口池管理器"""
        self.is_running = False

    def check_and_supplement(self):
        """检查分组窗口数量并补充"""
        windows, err = get_group_windows(self.group_name, self.bit_port)
        if err:
            self.last_error = err
            return

        # 与本地 idle 池对比
        remote_ids = {w.get("id"): w.get("name", "") for w in (windows or [])}

        with self.lock:
            # 移除本地已不存在的窗口（被用户删除的）
            self.idle_pool = {
                wid: wname for wid, wname in self.idle_pool.items()
                if wid in remote_ids
            }

            # 加入新的窗口（创建后未加入本地的）
            for wid, wname in remote_ids.items():
                if wid not in self.idle_pool:
                    self.idle_pool[wid] = wname

            current_count = len(remote_ids)

        # 数量不足时补充
        if current_count < self.target_count:
            need_create = self.target_count - current_count
            self.last_error = f"需要补充 {need_create} 个窗口"
            for i in range(need_create):
                if not self.is_running:
                    break
                window_name = f"窗口{int(time.time() * 1000)}_{i + 1}"
                window_id, err = create_bit_window(window_name, self.group_name, self.bit_port)
                if err:
                    self.last_error = f"创建窗口失败: {err}"
                else:
                    with self.lock:
                        self.idle_pool[window_id] = window_name
                    self.last_error = f"已创建窗口: {window_name} (ID: {window_id})"
                time.sleep(1)
        else:
            self.last_error = ""

    def take_window(self):
        """消费一个空闲窗口，返回 (window_id, window_name) 或 (None, error_msg)"""
        with self.lock:
            if not self.idle_pool:
                return None, "当前没有空闲窗口，请等待补充"
            # 取第一个空闲窗口
            window_id = next(iter(self.idle_pool))
            window_name = self.idle_pool.pop(window_id)
        return (window_id, window_name), None

    def get_status(self):
        """获取当前状态"""
        with self.lock:
            idle_count = len(self.idle_pool)
        return {
            "is_running": self.is_running,
            "target_count": self.target_count,
            "idle_count": idle_count,
            "group_name": self.group_name,
            "last_error": self.last_error
        }
