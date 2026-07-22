# -*- coding: utf-8 -*-
# test_feishu_io.py
# 沙箱里测试飞书表格的读写
import requests
from config import FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_SPREADSHEET_TOKEN, FEISHU_SHEET_ID
from feishu_client import FeishuClient, STATUS_IDLE, STATUS_USED

# 测试数据
TEST_PROXY = "127.0.0.1:1234:test_user:test_pass_SANDBOX"
TEST_ROW_NO = 998


def main():
    client = FeishuClient(FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_SPREADSHEET_TOKEN, FEISHU_SHEET_ID)
    print(f"  解析后 spreadsheet_token: {client.spreadsheet_token}")
    print(f"  原 token:                 {FEISHU_SPREADSHEET_TOKEN}")

    # 1. 读取
    print("\n【步骤 1】fetch_proxy_rows()")
    rows = client.fetch_proxy_rows()
    print(f"  返回 {len(rows)} 行")
    for r in rows[:3]:
        print(f"    {r}")

    # 2. 写入
    print(f"\n【步骤 2】update_row_status + 直接 PUT 写入 D998 代理")
    cell_range = f"{FEISHU_SHEET_ID}!D{TEST_ROW_NO}:E{TEST_ROW_NO}"
    token = client._get_tenant_access_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}
    put_url = f"https://open.feishu.cn/open-apis/sheets/v2/spreadsheets/{client.spreadsheet_token}/values"
    payload = {"valueRange": {"range": cell_range, "values": [[TEST_PROXY, STATUS_IDLE]]}}
    r = requests.put(put_url, headers=headers, json=payload, timeout=15)
    print(f"  PUT 响应: {r.json()}")

    # 3. 再读
    print("\n【步骤 3】fetch_proxy_rows() 应包含 998 行")
    rows2 = client.fetch_proxy_rows()
    print(f"  返回 {len(rows2)} 行")
    target = [r for r in rows2 if r[0] == TEST_ROW_NO]
    print(f"  匹配 row={TEST_ROW_NO}: {target}")
    assert target, "未找到 998 行"
    assert target[0][1] == TEST_PROXY
    assert target[0][2] == STATUS_IDLE

    # 4. update_row_status
    print(f"\n【步骤 4】update_row_status({TEST_ROW_NO}, 已使用)")
    client.update_row_status(TEST_ROW_NO, STATUS_USED)
    rows3 = client.fetch_proxy_rows()
    target3 = [r for r in rows3 if r[0] == TEST_ROW_NO][0]
    print(f"  修改后状态: '{target3[2]}'")
    assert target3[2] == STATUS_USED

    # 5. 清理
    print(f"\n【步骤 5】清理 row={TEST_ROW_NO}")
    payload_clear = {"valueRange": {"range": cell_range, "values": [["", ""]]}}
    r = requests.put(put_url, headers=headers, json=payload_clear, timeout=15)
    print(f"  清理响应: {r.json()}")

    print("\n" + "=" * 60)
    print("全部通过")


if __name__ == "__main__":
    main()