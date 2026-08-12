# -*- coding: utf-8 -*-
#window_pool_manager.py
import time
import threading
from bit_utils import get_group_windows, create_bit_window, mark_window_allocated, remark_has_allocated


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

        # total_count 用远端全量（含已分配），用于判断"是否需要补充新窗口"
        all_windows = windows or []
        total_count = len(all_windows)

        # 过滤掉已被标记为"已分配"的窗口（避免被其他机器 take 走）
        available_windows = [
            w for w in all_windows
            if not remark_has_allocated(w.get("remark", ""))
        ]
        # 与本地 idle 池对比（只对未分配的窗口做对比）
        remote_ids = {w.get("id"): w.get("name", "") for w in available_windows}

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

        # 数量不足时补充：用远端全量判断（包含已分配的窗口）
        if total_count < self.target_count:
            need_create = self.target_count - total_count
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
        """消费一个空闲窗口，返回 (window_id, window_name) 或 (None, error_msg)
        取出后会立即在比特浏览器把窗口备注标为"已分配"，
        这样其他机器在下次 check 时就不会再把这个窗口加回空闲池。
        """
        with self.lock:
            if not self.idle_pool:
                return None, "当前没有空闲窗口，请等待补充"
            window_id = next(iter(self.idle_pool))
            window_name = self.idle_pool.pop(window_id)

        # 取出后立即标记"已分配"，避免被其他机器的 check_and_supplement 重新加回池
        # 即使标记失败（比特 API 暂时不可用），其他机器下一次 take 也只会再尝试同一个 id，
        # 此时 set_window_proxy 的覆盖会把"已分配"标记补上
        mark_err = mark_window_allocated(window_id, self.bit_port)
        if mark_err:
            # 标记失败不阻塞 take，但记录到 last_error
            self.last_error = f"take 窗口 {window_id} 后标记已分配失败: {mark_err}"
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
