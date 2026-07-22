# -*- coding: utf-8 -*-
# test_proxy_queue.py
# 测试 ProxyQueue：FIFO、并发安全、不重复入队
import threading
from proxy_queue import ProxyQueue


def test_basic_fifo():
    """FIFO 基本顺序"""
    q = ProxyQueue()
    assert q.push_if_new(2, "proxy-A") is True
    assert q.push_if_new(3, "proxy-B") is True
    assert q.push_if_new(4, "proxy-C") is True
    assert q.size() == 3

    assert q.take() == (2, "proxy-A")
    assert q.take() == (3, "proxy-B")
    assert q.take() == (4, "proxy-C")
    assert q.take() is None
    print("[OK] FIFO 顺序正确")


def test_no_duplicate_push():
    """同一行号不重复入队"""
    q = ProxyQueue()
    assert q.push_if_new(2, "proxy-A") is True
    assert q.push_if_new(2, "proxy-A") is False
    assert q.push_if_new(2, "proxy-DIFF") is False  # 即使代理值不同，只要行号相同也不入队
    assert q.size() == 1
    print("[OK] 同一行号不重复入队")


def test_concurrent_safety():
    """多线程并发 push + take，最终不会重复或丢失"""
    q = ProxyQueue()
    n_threads = 20
    items_per_thread = 100

    def pusher(tid):
        for i in range(items_per_thread):
            row = tid * items_per_thread + i + 1
            q.push_if_new(row, f"proxy-{row}")

    def taker(stop_event, results):
        while not stop_event.is_set() or q.size() > 0:
            item = q.take()
            if item is not None:
                results.append(item)

    threads = []
    for t in range(n_threads):
        th = threading.Thread(target=pusher, args=(t,))
        th.start()
        threads.append(th)

    results = []
    stop_event = threading.Event()
    taker_thread = threading.Thread(target=taker, args=(stop_event, results))
    taker_thread.start()

    for th in threads:
        th.join()

    # 等消费完
    stop_event.set()
    taker_thread.join()

    expected_total = n_threads * items_per_thread
    assert len(results) == expected_total, f"期望 {expected_total} 条，实际 {len(results)} 条"
    # 验证没有重复
    row_set = {r[0] for r in results}
    assert len(row_set) == expected_total, "存在重复行号"
    # 验证 FIFO（行号严格递增，因为 push 也是按行号递增）
    row_nos = [r[0] for r in results]
    assert row_nos == sorted(row_nos), "结果不是按行号递增"
    assert q.size() == 0
    print(f"[OK] 并发 {n_threads} 线程 × {items_per_thread} 条 全部消费，无重复无丢失")


if __name__ == "__main__":
    test_basic_fifo()
    test_no_duplicate_push()
    test_concurrent_safety()
    print("\n全部通过")