#!/usr/bin/env python3
"""
查询 packages-full-x86_64.txt 中每个包的源码包名，并输出为 xlsx 表格
优化版本：使用缓存和批量查询
"""

import subprocess
import re
import time
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

# 全局缓存
source_cache = {}


def read_package_list(filepath):
    """读取包列表文件，返回 [(包名, 版本), ...]"""
    packages = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            # 格式: "包名\t版本号"
            parts = line.split("\t")
            if len(parts) >= 2:
                pkg_name = parts[0].strip()
                version = parts[1].strip()
                packages.append((pkg_name, version))
    return packages


def get_source_package(pkg_name):
    """使用 apt 查询包的源码包名，带缓存"""
    # 检查缓存
    if pkg_name in source_cache:
        return source_cache[pkg_name]

    try:
        # 执行 apt-cache show 命令（比 apt show 更快）
        result = subprocess.run(
            ["apt-cache", "show", pkg_name], capture_output=True, text=True, timeout=10
        )

        if result.returncode != 0:
            source_cache[pkg_name] = "N/A"
            return "N/A"

        # 从输出中提取 Source 字段
        for line in result.stdout.split("\n"):
            if line.startswith("Source:"):
                source = line.split(":", 1)[1].strip()
                # 如果包含版本号，只返回包名
                if "(" in source:
                    source = source.split("(")[0].strip()
                source_cache[pkg_name] = source
                return source

        # 如果没有 Source 字段，包名本身就是源码包名
        source_cache[pkg_name] = pkg_name
        return pkg_name

    except subprocess.TimeoutExpired:
        source_cache[pkg_name] = "Timeout"
        return "Timeout"
    except Exception as e:
        source_cache[pkg_name] = f"Error"
        return "Error"


def main():
    input_file = "packages-full-x86_64.txt"
    output_file = "package_source_mapping.xlsx"

    print(f"正在读取 {input_file}...")
    packages = read_package_list(input_file)
    total = len(packages)
    print(f"找到 {total} 个包，开始查询源码包名...")

    # 创建工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "包名与源码包名映射"

    # 设置列标题
    headers = ["包名", "版本号", "源码包名"]
    ws.append(headers)

    # 设置标题样式
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    # 查询每个包的源码包名并写入
    start_time = time.time()
    for i, (pkg_name, version) in enumerate(packages, 1):
        source_pkg = get_source_package(pkg_name)
        ws.append([pkg_name, version, source_pkg])

        # 每100个包显示一次进度
        if i % 100 == 0 or i == total:
            elapsed = time.time() - start_time
            avg_time = elapsed / i if i > 0 else 0
            remaining = (total - i) * avg_time
            print(
                f"进度: {i}/{total} ({i / total * 100:.1f}%) - 已用: {elapsed:.1f}s - 预计剩余: {remaining:.1f}s"
            )

    # 自动调整列宽
    print("正在调整列宽...")
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                cell_value = str(cell.value) if cell.value else ""
                if len(cell_value) > max_length:
                    max_length = len(cell_value)
            except:
                pass
        adjusted_width = min(max_length + 2, 60)
        ws.column_dimensions[column_letter].width = adjusted_width

    # 保存文件
    print(f"正在保存到 {output_file}...")
    wb.save(output_file)

    elapsed = time.time() - start_time
    print(f"\n完成！共处理 {total} 个包，耗时 {elapsed:.1f} 秒")
    print(f"结果已保存到 {output_file}")


if __name__ == "__main__":
    main()
