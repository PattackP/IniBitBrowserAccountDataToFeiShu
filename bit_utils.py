# -*- coding: utf-8 -*-
#bit_utils.py
import requests
import time
from config import BIT_CREATE_WINDOW_URL_TEMPLATE, BROWSER_FINGERPRINT, ABORT_IMAGE, ABORT_IMAGE_MAX_SIZE


def create_bit_window(name, remark, bit_port):
    """调用比特接口创建窗口，返回窗口ID或错误信息"""
    try:
        url = BIT_CREATE_WINDOW_URL_TEMPLATE.format(port=bit_port)

        request_body = {
            "id": None,
            "name": name,
            "remark": remark,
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
            return create_bit_window(name, remark, bit_port)
        return None, f"调用比特接口失败：{str(e)}"
    except Exception as e:
        return None, f"调用比特接口失败：{str(e)}"
