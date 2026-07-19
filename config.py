# -*- coding: utf-8 -*-
#config.py

# 飞书配置（优先从环境变量读取，否则使用默认值）
import os
FEISHU_APP_ID = os.environ.get("FEISHU_APP_ID", "cli_a9f11298ecb85bd7")
FEISHU_APP_SECRET = os.environ.get("FEISHU_APP_SECRET", "qn7gh7ggMCLcpXEfxzONheu1wHZysMkW")

# 读取范围模板：A2到D列（行号、sheetid、spreadsheetToken、窗口ID）
FEISHU_READ_RANGE_TEMPLATE = "{sheet_id}!A2:D"
# 写入范围模板：D列（窗口id列）
FEISHU_WRITE_RANGE_TEMPLATE = "{sheet_id}!D2:D{end_row}"

# 比特接口配置
BIT_CREATE_WINDOW_URL_TEMPLATE = "http://127.0.0.1:{port}/browser/update"
ABORT_IMAGE = True
ABORT_IMAGE_MAX_SIZE = 0

# 阿里云服务器配置
FLASK_SERVER_URL = "http://112.74.43.109:5000"
UPLOAD_SCREENSHOT_API = f"{FLASK_SERVER_URL}/upload_screenshot"

# 账号加载接口（需要动态传入sheetid和spreadsheetToken）
LOAD_UNAUTHORIZED_ACCOUNTS_URL_TEMPLATE = f"{FLASK_SERVER_URL}/load_unauthorized_accounts_from?sheetid={{sheet_id}}&spreadsheetToken={{spreadsheet_token}}"

# 浏览器指纹固定配置
BROWSER_FINGERPRINT = {
    "coreProduct": "chrome",
    "coreVersion": "148",
    "version": "148",
    "ostype": "Android",
    "os": "Android 15",
    "isIpCreateLanguage": False,
    "languages": "en-US",
    "isIpCreateDisplayLanguage": False,
    "displayLanguages": "en-US",
    "isIpCreateTimeZone": True,
    "timeZone": "",
    "webRTC": "2",
    "position": "2",
    "isIpCreatePosition": False,
    "openWidth": "600",
    "openHeight": "900",
    "resolutionType": "1",
    "resolution": "414 x 718"
}
