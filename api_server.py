# -*- coding: utf-8 -*-
#api_server.py
from flask import Flask, jsonify, request
from config import API_HOST, API_PORT
from bit_utils import set_window_proxy
from feishu_client import STATUS_USED


def create_app(window_pool_manager, proxy_queue=None, feishu_client=None, bit_port=None):
    """创建 Flask 应用，注入窗口池管理器"""
    app = Flask(__name__)

    @app.route("/api/window/take", methods=["POST"])
    def take_window():
        """消费一个空闲窗口，并从代理队列取代理设置到窗口上"""
        result, err = window_pool_manager.take_window()
        if err:
            return jsonify({"success": False, "msg": err}), 200

        window_id, window_name = result
        with window_pool_manager.lock:
            remaining_idle = len(window_pool_manager.idle_pool)

        proxy_info = None
        proxy_msg = ""
        if proxy_queue is not None:
            item = proxy_queue.take()
            if item is None:
                proxy_msg = "代理队列为空，未设置代理"
            else:
                row_no, proxy = item
                # 记录已使用，供查询接口查看
                proxy_queue.mark_used(row_no, proxy)
                set_err = None
                if bit_port is not None:
                    _, set_err = set_window_proxy(window_id, proxy, bit_port)
                # 无论比特是否成功，都把飞书表格对应行标记为已使用
                feishu_err = None
                if feishu_client is not None:
                    try:
                        feishu_client.update_row_status(row_no, STATUS_USED)
                    except Exception as e:
                        feishu_err = str(e)
                if set_err:
                    proxy_msg = f"已取代理 {proxy}，但设置失败：{set_err}"
                else:
                    proxy_msg = f"已设置 SOCKS5 代理：{proxy}"
                    proxy_info = {
                        "row_no": row_no,
                        "proxy": proxy,
                        "feishu_error": feishu_err,
                    }

        return jsonify({
            "success": True,
            "data": {
                "window_id": window_id,
                "window_name": window_name,
                "remaining_idle": remaining_idle,
                "proxy": proxy_info,
                "proxy_msg": proxy_msg,
            }
        })

    @app.route("/api/pool/status", methods=["GET"])
    def pool_status():
        """查询窗口池状态"""
        status = window_pool_manager.get_status()
        return jsonify({
            "success": True,
            "data": {
                "group_name": status["group_name"],
                "target_count": status["target_count"],
                "idle_count": status["idle_count"],
                "last_error": status["last_error"]
            }
        })

    @app.route("/api/proxy/clear", methods=["GET"])
    def proxy_clear():
        """清空所有代理：内存待用队列 + 已使用列表 + 飞书表格 D:E 列
        Query 参数：
          confirm:    true 时才真正执行（默认 false，仅预览）
          include_used: 是否清空已使用列表（默认 true）
        """
        confirm = (request.args.get("confirm") or "").lower() == "true"
        include_used = (request.args.get("include_used") or "true").lower() != "false"

        if proxy_queue is None or feishu_client is None:
            return jsonify({"success": False, "msg": "代理队列或飞书客户端未启用"}), 200

        # 预览：返回将被清空的行数
        queue_count = proxy_queue.size()
        used_count = len(proxy_queue.used_snapshot())
        # 飞书端先读一下当前行数（D 列非空视为有代理）
        feishu_rows = feishu_client.fetch_proxy_rows()
        feishu_proxy_count = len(feishu_rows)

        if not confirm:
            return jsonify({
                "success": True,
                "confirmed": False,
                "preview": {
                    "feishu_proxy_rows": feishu_proxy_count,
                    "memory_queue": queue_count,
                    "memory_used": used_count,
                    "include_used": include_used,
                },
                "msg": "未执行，传 confirm=true 才会清空"
            })

        # 执行清空：先飞书，再内存
        feishu_err = None
        cleared_feishu_rows = 0
        try:
            cleared_feishu_rows = feishu_client.clear_proxy_columns()
        except Exception as e:
            feishu_err = str(e)

        cleared_memory = proxy_queue.clear(include_used=include_used)

        success = feishu_err is None
        return jsonify({
            "success": success,
            "confirmed": True,
            "data": {
                "feishu_cleared_rows": cleared_feishu_rows,
                "feishu_error": feishu_err,
                "memory_cleared": cleared_memory,
                "include_used": include_used,
            },
            "msg": "已清空" if success else f"内存已清空，但飞书清空失败：{feishu_err}"
        })

    return app


def run_api(window_pool_manager, proxy_queue=None, feishu_client=None, bit_port=None):
    """启动 API 服务"""
    app = create_app(window_pool_manager, proxy_queue=proxy_queue, feishu_client=feishu_client, bit_port=bit_port)
    app.run(host=API_HOST, port=API_PORT, debug=False, use_reloader=False)
