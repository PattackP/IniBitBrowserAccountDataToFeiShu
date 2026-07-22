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

    return app


def run_api(window_pool_manager, proxy_queue=None, feishu_client=None, bit_port=None):
    """启动 API 服务"""
    app = create_app(window_pool_manager, proxy_queue=proxy_queue, feishu_client=feishu_client, bit_port=bit_port)
    app.run(host=API_HOST, port=API_PORT, debug=False, use_reloader=False)
