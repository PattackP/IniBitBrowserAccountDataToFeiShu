# -*- coding: utf-8 -*-
# feishu_client.py
# 飞书表格客户端：负责鉴权、读取代理列表、更新单元格状态
import time
import requests


# 飞书开放接口基础地址
FEISHU_BASE_URL = "https://open.feishu.cn/open-apis"

# 获取 tenant_access_token
TENANT_TOKEN_URL = f"{FEISHU_BASE_URL}/auth/v3/tenant_access_token/internal"

# 知识库节点信息（把 wiki node_token 解析成真正的 spreadsheet obj_token）
WIKI_GET_NODE_URL = f"{FEISHU_BASE_URL}/wiki/v2/spaces/get_node"

# 读取单个范围
VALUES_GET_URL = f"{FEISHU_BASE_URL}/sheets/v2/spreadsheets/{{spreadsheet_token}}/values/{{range}}"

# 读取多个范围（更稳定，能正确返回表头与稀疏数据）
VALUES_BATCH_GET_URL = f"{FEISHU_BASE_URL}/sheets/v2/spreadsheets/{{spreadsheet_token}}/values_batch_get"

# 向单个范围写入数据
VALUES_PUT_URL = f"{FEISHU_BASE_URL}/sheets/v2/spreadsheets/{{spreadsheet_token}}/values"

# 状态文本（与表格里保持一致）
STATUS_IDLE = "空闲"
STATUS_USED = "已使用"
# 没有写状态时也视为空闲
STATUS_EMPTY_ALIASES = ("", "空闲", "可用", "未使用")


class FeishuClient:
    def __init__(self, app_id, app_secret, spreadsheet_token, sheet_id):
        self.app_id = app_id
        self.app_secret = app_secret
        self.sheet_id = sheet_id
        self._token = None
        self._token_expire_at = 0
        # 入参可能是 wiki node_token，也可能是直接的 spreadsheet_token
        # 这里统一解析成真正的 spreadsheet_token
        self.spreadsheet_token = self._resolve_spreadsheet_token(spreadsheet_token)

    def _resolve_spreadsheet_token(self, raw_token):
        """如果 raw_token 是 wiki node_token，先解析成 spreadsheet 的 obj_token
        知识库 wiki 节点 URL 形如 https://xxx.feishu.cn/wiki/{node_token}，
        需要通过 /wiki/v2/spaces/get_node 拿到 node.obj_token，
        那个 obj_token 才是 spreadsheet API 可用的 token。
        """
        # 先尝试直接当 spreadsheet_token 用一次：如果后续接口报错再回退
        # 这里采用一次性解析：默认当作 wiki node 处理
        token = self._get_tenant_access_token()
        resp = requests.get(
            WIKI_GET_NODE_URL,
            params={"token": raw_token, "obj_type": "wiki"},
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        resp.raise_for_status()
        result = resp.json()
        if result.get("code") != 0:
            # 解析失败时回退成原始 token（可能是直接传入的 spreadsheet_token）
            return raw_token
        node = result.get("data", {}).get("node") or {}
        obj_token = node.get("obj_token")
        if not obj_token:
            return raw_token
        return obj_token

    def _get_tenant_access_token(self):
        """获取 tenant_access_token，带缓存（剩余 60s 内主动刷新）"""
        now = time.time()
        if self._token and now < self._token_expire_at - 60:
            return self._token

        resp = requests.post(
            TENANT_TOKEN_URL,
            json={"app_id": self.app_id, "app_secret": self.app_secret},
            timeout=15,
        )
        resp.raise_for_status()
        result = resp.json()
        if result.get("code") != 0:
            raise RuntimeError(f"获取 tenant_access_token 失败: {result}")

        self._token = result["tenant_access_token"]
        self._token_expire_at = now + int(result.get("expire", 7200))
        return self._token

    def _auth_headers(self):
        token = self._get_tenant_access_token()
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}

    def fetch_proxy_rows(self):
        """读取整个工作表数据，返回 [(row_no, proxy, status), ...]，跳过表头（第 1 行）
        列结构：A=行号 B=sheetId C=spreadsheetToken D=SOCKS5 代理 E=使用情况
        """
        cell_range = f"{self.sheet_id}!A1:E1000"
        url = VALUES_GET_URL.format(spreadsheet_token=self.spreadsheet_token, range=cell_range)
        resp = requests.get(url, headers=self._auth_headers(), timeout=15)
        resp.raise_for_status()
        result = resp.json()

        if result.get("code") != 0:
            raise RuntimeError(f"读取飞书表格失败: {result}")

        # 飞书 v2 接口读取返回结构是 data.valueRange.values
        value_range = result.get("data", {}).get("valueRange", {}) or {}
        values = value_range.get("values", []) or []
        rows = []
        for idx, row in enumerate(values, start=1):
            # 跳过表头（第 1 行）
            if idx == 1:
                continue
            # 不足 5 列时按空字符串填充
            row = (row + ["", "", "", "", ""])[:5]
            proxy = (row[3] or "").strip()
            status = (row[4] or "").strip()
            if not proxy:
                continue
            rows.append((idx, proxy, status))
        return rows

    def update_row_status(self, row_no, new_status):
        """更新指定行 E 列的使用情况"""
        cell_range = f"{self.sheet_id}!E{row_no}:E{row_no}"
        url = VALUES_PUT_URL.format(spreadsheet_token=self.spreadsheet_token)
        payload = {
            "valueRange": {
                "range": cell_range,
                "values": [[new_status]],
            }
        }
        resp = requests.put(url, headers=self._auth_headers(), json=payload, timeout=15)
        resp.raise_for_status()
        result = resp.json()
        if result.get("code") != 0:
            raise RuntimeError(f"更新飞书单元格失败: {result}")
        return True

    def clear_proxy_columns(self, start_row=2, end_row=1000):
        """清空 D:E 列指定范围（默认从第 2 行到第 1000 行，A:C 不动）
        返回实际写入的行数（updatedRows），失败抛出异常
        """
        cell_range = f"{self.sheet_id}!D{start_row}:E{end_row}"
        # 用 batch_put 一次性写入 2 列空值，飞书要求 values 行数与范围一致
        # 这里写入一对空字符串表示清空
        blank_rows = [["", ""] for _ in range(end_row - start_row + 1)]
        url = VALUES_PUT_URL.format(spreadsheet_token=self.spreadsheet_token)
        payload = {
            "valueRange": {
                "range": cell_range,
                "values": blank_rows,
            }
        }
        resp = requests.put(url, headers=self._auth_headers(), json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if result.get("code") != 0:
            raise RuntimeError(f"清空飞书 D:E 列失败: {result}")
        return result.get("data", {}).get("updatedRows", 0)