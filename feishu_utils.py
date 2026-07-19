# -*- coding: utf-8 -*-
#feishu_utils.py
import requests
import time
import threading
from datetime import datetime, timedelta
from config import FEISHU_APP_ID, FEISHU_APP_SECRET

# 飞书Token接口地址（使用tenant_access_token接口）
FEISHU_TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"

# 全局缓存（存储有效 Token 和过期信息）
TOKEN_CACHE = {
    "app_access_token": None,
    "tenant_access_token": None,
    "expire_time": None,  # Token 过期时间（datetime 类型）
    "expire_seconds": 0   # Token 有效期（秒）
}

# 线程锁，避免并发刷新 Token 导致冲突
token_lock = threading.Lock()


def _fetch_feishu_token():
    """私有方法：直接调用飞书接口获取 Token（不做缓存，仅负责网络请求）"""
    try:
        headers = {"Content-Type": "application/json; charset=utf-8"}
        data = {"app_id": FEISHU_APP_ID, "app_secret": FEISHU_APP_SECRET}
        response = requests.post(FEISHU_TOKEN_URL, json=data, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result.get("code") == 0:
            return {
                "app_access_token": result.get("app_access_token"),
                "tenant_access_token": result.get("tenant_access_token"),
                "expire_seconds": result.get("expire", 7200),
                "fetch_time": datetime.now()
            }
        else:
            print(f"获取 Token 失败：飞书返回错误 - {result.get('msg')}（错误码：{result.get('code')}）")
            return None
    except Exception as e:
        print(f"获取 Token 失败：网络/解析错误 - {str(e)}")
        return None


def refresh_feishu_token(force_refresh=False):
    """公开方法：刷新 Token（支持强制刷新）"""
    global TOKEN_CACHE
    with token_lock:
        if not force_refresh:
            current_time = datetime.now()
            expire_time = TOKEN_CACHE.get("expire_time")
            if expire_time and (expire_time - current_time) > timedelta(minutes=30):
                return True

        token_data = _fetch_feishu_token()
        if not token_data:
            return False

        fetch_time = token_data.get("fetch_time")
        expire_seconds = token_data.get("expire_seconds")
        TOKEN_CACHE.update({
            "app_access_token": token_data.get("app_access_token"),
            "tenant_access_token": token_data.get("tenant_access_token"),
            "expire_time": fetch_time + timedelta(seconds=expire_seconds),
            "expire_seconds": expire_seconds
        })
        print(f"Token 刷新成功！有效期至：{TOKEN_CACHE['expire_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        return True


def get_valid_feishu_token(token_type="tenant_access_token"):
    """公开方法：获取有效 Token（每次请求飞书接口前调用此方法）"""
    if not TOKEN_CACHE.get(token_type):
        if not refresh_feishu_token():
            return None
    refresh_feishu_token(force_refresh=False)
    return TOKEN_CACHE.get(token_type)


def read_feishu_sheet(sheet_id, spreadsheet_token):
    """读取飞书表格指定sheet的数据（从第2行开始），新增spreadsheet_token参数"""
    from config import FEISHU_READ_RANGE_TEMPLATE
    token = get_valid_feishu_token()
    if not token:
        return None, "获取飞书Token失败"

    # 校验参数格式
    sheet_id = sheet_id.strip() if sheet_id else ""
    spreadsheet_token = spreadsheet_token.strip() if spreadsheet_token else ""
    if not sheet_id:
        return None, "sheet_id不能为空"
    if not spreadsheet_token:
        return None, "spreadsheet_token不能为空"

    # 拼接读取范围
    range_str = FEISHU_READ_RANGE_TEMPLATE.format(sheet_id=sheet_id)
    # 使用接口传入的spreadsheet_token
    url = f"https://open.feishu.cn/open-apis/sheets/v2/spreadsheets/{spreadsheet_token}/values/{range_str}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    params = {
        "valueRenderOption": "ToString",
        "dateTimeRenderOption": "FormattedString"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        result = response.json()
        if result.get("code") == 0:
            values = result["data"]["valueRange"].get("values", [])
            return values, None
        else:
            return None, f"飞书接口返回错误：{result.get('msg')}（错误码：{result.get('code')}）"
    except Exception as e:
        return None, f"读取飞书表格失败：{str(e)}"


def write_feishu_sheet(sheet_id, spreadsheet_token, end_row, window_ids):
    """将窗口ID回写到飞书表格的H列，新增spreadsheet_token参数"""
    from config import FEISHU_WRITE_RANGE_TEMPLATE
    token = get_valid_feishu_token()
    if not token:
        return False, "获取飞书Token失败"

    # 校验参数格式
    sheet_id = sheet_id.strip() if sheet_id else ""
    spreadsheet_token = spreadsheet_token.strip() if spreadsheet_token else ""
    if not sheet_id:
        return False, "sheet_id不能为空"
    if not spreadsheet_token:
        return False, "spreadsheet_token不能为空"

    # 拼接写入范围
    range_str = FEISHU_WRITE_RANGE_TEMPLATE.format(sheet_id=sheet_id, end_row=end_row)
    # 使用接口传入的spreadsheet_token
    url = f"https://open.feishu.cn/open-apis/sheets/v2/spreadsheets/{spreadsheet_token}/values"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    data = {
        "valueRange": {
            "range": range_str,
            "values": [[wid] for wid in window_ids]
        }
    }

    try:
        response = requests.put(url, json=data, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()
        if result.get("code") == 0:
            return True, None
        else:
            return False, f"飞书接口返回错误：{result.get('msg')}（错误码：{result.get('code')}）"
    except Exception as e:
        return False, f"写入飞书表格失败：{str(e)}"


def start_token_auto_refresh():
    """启动 Token 自动刷新线程（后台运行）"""
    def _schedule():
        while True:
            time.sleep(110 * 60)  # 1小时50分钟刷新一次
            refresh_feishu_token(force_refresh=False)

    import threading
    refresh_thread = threading.Thread(target=_schedule, daemon=True, name="FeishuTokenRefreshThread")
    refresh_thread.start()
    print("Token 自动刷新线程已启动（每 1 小时 50 分钟刷新一次）")