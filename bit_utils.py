# -*- coding: utf-8 -*-
#bit_utils.py
import requests
import time
from config import BIT_CREATE_WINDOW_URL, BROWSER_FINGERPRINT, ABORT_IMAGE, ABORT_IMAGE_MAX_SIZE, BIT_BROWSER_PORT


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
            "abortImage": ABORT_IMAGE,
            "abortImageMaxSize": ABORT_IMAGE_MAX_SIZE,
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