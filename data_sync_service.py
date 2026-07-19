# -*- coding: utf-8 -*-
#data_sync_service.py
import time
from feishu_utils import read_feishu_sheet, write_feishu_sheet
from bit_utils import create_bit_window


def _to_str(value):
    """将值转为字符串，处理整数等非字符串类型"""
    if value is None:
        return ""
    return str(value)


def sync_data(sheet_id, spreadsheet_token, bit_port):
    """
    同步飞书表格数据到比特窗口（仅处理窗口ID列（D列）为空的数据）：
    1. 读取飞书表格数据（A2:D列：行号、sheetid、spreadsheetToken、窗口ID）
    2. 过滤窗口ID列（D列，索引3）为空的行
    3. 为符合条件的行创建比特窗口
    4. 将窗口ID回写到D列
    """
    sheet_data, err = read_feishu_sheet(sheet_id, spreadsheet_token)
    if err:
        return False, f"操作失败：读取飞书表格数据失败，原因：{err}"
    if not sheet_data:
        return False, "操作失败：飞书表格中无有效数据（从第2行开始无内容）"

    to_process_rows = []
    for raw_row_idx, row in enumerate(sheet_data):
        window_id_col = _to_str(row[3]).strip() if len(row) > 3 and row[3] else ""
        if not window_id_col:
            to_process_rows.append((raw_row_idx, row))

    if not to_process_rows:
        return True, "操作成功：无需创建新窗口，所有行均已存在有效窗口ID"

    write_back_data = [row.copy() if isinstance(row, list) else list(row) for row in sheet_data]
    error_rows = []

    for raw_row_idx, row in to_process_rows:
        actual_row_num = raw_row_idx + 2
        try:
            if len(row) < 3:
                error_rows.append(f"第{actual_row_num}行（数据列不足，至少需要A列行号、B列sheetid、C列spreadsheetToken）")
                continue

            row_number = _to_str(row[0]).strip() if len(row) > 0 and row[0] else str(actual_row_num)
            sub_sheet_id = _to_str(row[1]).strip() if len(row) > 1 and row[1] else ""
            sub_spreadsheet_token = _to_str(row[2]).strip() if len(row) > 2 and row[2] else ""

            if not sub_sheet_id:
                error_rows.append(f"第{actual_row_num}行（B列sheetid为空，无法创建窗口）")
                continue
            if not sub_spreadsheet_token:
                error_rows.append(f"第{actual_row_num}行（C列spreadsheetToken为空，无法创建窗口）")
                continue

            name = row_number
            remark = f"{sub_sheet_id}-{sub_spreadsheet_token}"

            window_id, err = create_bit_window(name, remark, bit_port)
            if err:
                error_rows.append(f"第{actual_row_num}行（创建比特窗口失败，原因：{err}）")
                continue

            if len(write_back_data[raw_row_idx]) < 4:
                write_back_data[raw_row_idx].extend([""] * (4 - len(write_back_data[raw_row_idx])))
            write_back_data[raw_row_idx][3] = window_id
            print(f"第{actual_row_num}行：创建窗口成功，ID={window_id}")
            time.sleep(1)

        except Exception as e:
            error_rows.append(f"第{actual_row_num}行（数据处理异常，原因：{str(e)}）")

    d_column_data = []
    for row in write_back_data:
        window_id = _to_str(row[3]).strip() if len(row) >= 4 and row[3] else ""
        d_column_data.append([window_id])

    end_row = 1 + len(sheet_data)
    success, err = write_feishu_sheet(sheet_id, spreadsheet_token, end_row, [item[0] for item in d_column_data])
    if err:
        return False, f"操作失败: 窗口ID回写飞书表格失败, 原因: {err}; 已出现错误的行: {'; '.join(error_rows)}"

    if error_rows:
        return True, f"操作部分完成: 已成功为部分空行创建比特窗口并回写窗口ID; 存在 {len(error_rows)} 行未处理成功, 详情: {'; '.join(error_rows)}"
    else:
        return True, f"操作完全成功: 共处理 {len(to_process_rows)} 行数据, 所有待处理的窗口ID空行均已成功创建比特窗口, 并将窗口ID回写到飞书表格D列"
