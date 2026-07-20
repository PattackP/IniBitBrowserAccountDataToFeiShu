# -*- coding: utf-8 -*-
#api_server.py
from flask import Flask, jsonify, request
from config import API_HOST, API_PORT


def create_app(window_pool_manager):
    """创建 Flask 应用，注入窗口池管理器"""
    app = Flask(__name__)

    @app.route("/api/window/take", methods=["POST"])
    def take_window():
        """消费一个空闲窗口"""
        result, err = window_pool_manager.take_window()
        if err:
            return jsonify({"success": False, "msg": err}), 200

        window_id, window_name = result
        with window_pool_manager.lock:
            remaining_idle = len(window_pool_manager.idle_pool)
        return jsonify({
            "success": True,
            "data": {
                "window_id": window_id,
                "window_name": window_name,
                "remaining_idle": remaining_idle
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


def run_api(window_pool_manager):
    """启动 API 服务"""
    app = create_app(window_pool_manager)
    app.run(host=API_HOST, port=API_PORT, debug=False, use_reloader=False)
