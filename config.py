# -*- coding: utf-8 -*-
#config.py

import os

BIT_BROWSER_PORT = 54345

BIT_GROUP_NAME = "mkaccount001-API默认分组"

TARGET_WINDOW_COUNT = 20

POLL_INTERVAL = 5

API_HOST = "127.0.0.1"
API_PORT = 5000

BIT_BASE_URL = "http://127.0.0.1:{port}"

BIT_CREATE_WINDOW_URL = f"{BIT_BASE_URL}/browser/update"
BIT_GET_GROUP_WINDOWS_URL = f"{BIT_BASE_URL}/browser/group/list"

ABORT_IMAGE = True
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
