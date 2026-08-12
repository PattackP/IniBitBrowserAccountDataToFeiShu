# -*- coding: utf-8 -*-
#bit_utils.py
import requests
import time
from config import BIT_CREATE_WINDOW_URL, BROWSER_FINGERPRINT, BIT_BROWSER_PORT


def get_group_id(group_name, bit_port=BIT_BROWSER_PORT):
    """获取指定分组名称的分组ID"""
    try:
        url = f"http://127.0.0.1:{bit_port}/group/list"
        request_body = {"page": 0, "pageSize": 100, "all": True}
        response = requests.post(url, json=request_body, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result.get("success"):
            data = result.get("data", {})
            groups = data.get("list", [])
            for group in groups:
                if group.get("groupName", "").strip() == group_name.strip():
                    return group.get("id"), None
            group_names = [g.get("groupName", "") for g in groups]
            return None, f"未找到分组：{group_name}，当前分组列表：{group_names}"
        else:
            return None, f"比特接口返回错误：{result.get('msg', '未知错误')}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"


def get_group_windows(group_name, bit_port=BIT_BROWSER_PORT):
    """获取指定分组下的所有窗口列表"""
    group_id, err = get_group_id(group_name, bit_port)
    if err:
        return None, err

    if not group_id:
        return [], None

    try:
        url = f"http://127.0.0.1:{bit_port}/browser/list"
        request_body = {"page": 0, "pageSize": 100, "groupId": group_id}
        response = requests.post(url, json=request_body, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result.get("success"):
            return result.get("data", {}).get("list", []), None
        else:
            return None, f"比特接口返回错误：{result.get('msg', '未知错误')}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"


def create_bit_window(name, group_name, bit_port=BIT_BROWSER_PORT):
    """调用比特接口创建窗口，返回窗口ID或错误信息"""
    try:
        url = BIT_CREATE_WINDOW_URL.format(port=bit_port)

        request_body = {
            "id": None,
            "name": name,
            "groupName": group_name,
            "proxyMethod": 2,
            "proxyType": "noproxy",
            "abortImage": False,
            "abortImageMaxSize": 0,
            "browserFingerPrint": BROWSER_FINGERPRINT
        }

        response = requests.post(url, json=request_body, timeout=60)
        response.raise_for_status()
        result = response.json()

        if result.get("success"):
            return result["data"]["id"], None
        else:
            return None, f"比特接口返回错误：{result.get('msg', '未知错误')}"
    except requests.exceptions.HTTPError as e:
        if response.status_code == 429:
            time.sleep(2)
            return create_bit_window(name, bit_port)
        return None, f"调用比特接口失败：{str(e)}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"


def set_window_proxy(window_id, proxy, bit_port=BIT_BROWSER_PORT, remark="已设置完代理"):
    """调用比特 /browser/update/partial 接口，为已存在的窗口设置 SOCKS5 代理，同时写入备注
    代理字符串格式：host:port:user:pass
    返回 (None, None) 表示成功，或 (None, error_msg) 表示失败
    """
    try:
        parts = (proxy or "").strip().split(":")
        if len(parts) < 4:
            return None, f"代理格式错误，应为 host:port:user:pass，实际：{proxy}"
        host, port, proxy_user, proxy_password = parts[0], parts[1], parts[2], parts[3]

        url = f"http://127.0.0.1:{bit_port}/browser/update/partial"
        # 写入"已分配"标记 + 业务备注，方便其他机器通过 /browser/list 识别已被占用的窗口
        full_remark = f"[已分配] {remark}".strip()
        request_body = {
            "ids": [window_id],
            "remark": full_remark,
            "proxyMethod": 2,
            "proxyType": "socks5",
            "host": host,
            "port": int(port),
            "proxyUserName": proxy_user,
            "proxyPassword": proxy_password,
        }
        response = requests.post(url, json=request_body, timeout=30)
        response.raise_for_status()
        result = response.json()
        if result.get("success"):
            return None, None
        return None, f"比特接口返回错误：{result.get('msg', '未知错误')}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"


# 窗口备注里"已分配"标记的前缀，用于跨进程识别已被占用的窗口
WINDOW_ALLOCATED_MARK = "[已分配]"


def mark_window_allocated(window_id, bit_port=BIT_BROWSER_PORT):
    """把窗口备注标为"已分配"（仅标记占用，不改代理）。
    用于 take 出去后立即打标，避免被其他机器重复 take。
    """
    try:
        url = f"http://127.0.0.1:{bit_port}/browser/update/partial"
        request_body = {
            "ids": [window_id],
            "remark": WINDOW_ALLOCATED_MARK,
        }
        response = requests.post(url, json=request_body, timeout=15)
        response.raise_for_status()
        result = response.json()
        if result.get("success"):
            return None, None
        return None, f"比特接口返回错误：{result.get('msg', '未知错误')}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"


def remark_has_allocated(remark):
    """判断窗口备注是否含"已分配"标记"""
    return bool(remark) and WINDOW_ALLOCATED_MARK in remark