# -*- coding: utf-8 -*-
#config.py

import os

BIT_BROWSER_PORT = 54345

# 飞书表格配置（用于维护代理队列）
FEISHU_APP_ID = "cli_a9f11298ecb85bd7"
FEISHU_APP_SECRET = "qn7gh7ggMCLcpXEfxzONheu1wHZysMkW"
FEISHU_SPREADSHEET_TOKEN = "ZqHDwTs29iLeZbkegq5cd83Snlc"
FEISHU_SHEET_ID = "ab86d4"

BIT_GROUP_NAME = "mkaccount001-API默认分组"

TARGET_WINDOW_COUNT = 20

POLL_INTERVAL = 5

# 监听所有网卡，便于局域网内其他机器（如影刀虚拟机）访问
API_HOST = "0.0.0.0"
# 选择一个不在常用端口范围内的端口，避免跟其他应用冲突
# 范围 54321 ~ 54400 通常未被占用，且和比特浏览器端口（54345）相邻便于记忆
API_PORT = 54399

BIT_BASE_URL = "http://127.0.0.1:{port}"

BIT_CREATE_WINDOW_URL = f"{BIT_BASE_URL}/browser/update"
BIT_GET_GROUP_WINDOWS_URL = f"{BIT_BASE_URL}/browser/group/list"

# 已不再使用（创建窗口时改为加载图片），保留为兼容旧代码的默认值
ABORT_IMAGE = False
ABORT_IMAGE_MAX_SIZE = 0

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
