# -*- coding: utf-8 -*-
# 生成泰国代理脚本

import random
import string


# 原始泰国代理样例（仅替换 BRY8EcbP 这一段，其他部分保持不变）
PROXY_TEMPLATE = "gate2.ipweb.cc:7778:B_75585_TH___90_{middle}:G401AylSnk"
# 生成数量
GENERATE_COUNT = 100
# 中间段字符长度（与样例 BRY8EcbP 保持一致，长度为 8）
MIDDLE_LENGTH = 8
# 输出记事本文件路径（保存到项目根目录）
OUTPUT_FILE = "th_proxies.txt"


def generate_middle(length: int) -> str:
    """生成中间段随机字符串（字母 + 数字）"""
    chars = string.ascii_letters + string.digits
    return "".join(random.choice(chars) for _ in range(length))


def main():
    lines = []
    for _ in range(GENERATE_COUNT):
        middle = generate_middle(MIDDLE_LENGTH)
        proxy = PROXY_TEMPLATE.format(middle=middle)
        lines.append(proxy)

    # 写入记事本文件，使用 UTF-8 编码，避免中文乱码
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"已生成 {GENERATE_COUNT} 条泰国代理，保存至 {OUTPUT_FILE}")


if __name__ == "__main__":
    main()