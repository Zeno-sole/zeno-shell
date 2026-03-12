#!/usr/bin/env python3
"""
查询 packages-full-x86_64.txt 中每个包的源码包名，并输出为 xlsx 表格
优化版本：使用缓存，并将同一源码包名的包合并到一行
"""

import subprocess
import re
import time
from collections import defaultdict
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
            source_cache[pkg_name] = pkg_name  # 查询失败时假设源码包名就是包名
            return pkg_name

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
        source_cache[pkg_name] = pkg_name
        return pkg_name
    except Exception as e:
        source_cache[pkg_name] = pkg_name
        return pkg_name


def main():
    input_file = "packages-full-x86_64.txt"
    output_file = "package_source_mapping_merged.xlsx"

    print(f"正在读取 {input_file}...")
    packages = read_package_list(input_file)
    total = len(packages)
    print(f"找到 {total} 个包，开始查询源码包名...")

    # 按源码包名分组
    source_groups = defaultdict(list)  # {source_pkg: [(pkg_name, version), ...]}

    start_time = time.time()
    for i, (pkg_name, version) in enumerate(packages, 1):
        source_pkg = get_source_package(pkg_name)
        source_groups[source_pkg].append((pkg_name, version))

        # 每100个包显示一次进度
        if i % 100 == 0 or i == total:
            elapsed = time.time() - start_time
            avg_time = elapsed / i if i > 0 else 0
            remaining = (total - i) * avg_time
            print(
                f"进度: {i}/{total} ({i / total * 100:.1f}%) - 已用: {elapsed:.1f}s - 预计剩余: {remaining:.1f}s"
            )

    print(f"\n查询完成，共发现 {len(source_groups)} 个唯一源码包名")
    print("正在生成合并后的表格...")

    # 创建工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "源码包与二进制包映射"

    # 设置列标题
    headers = ["源码包名", "二进制包数量", "二进制包名列表", "版本号列表"]
    ws.append(headers)

    # 设置标题样式
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    # 按源码包名排序，生成合并后的行
    for source_pkg in sorted(source_groups.keys()):
        pkg_list = source_groups[source_pkg]
        pkg_count = len(pkg_list)

        # 合并包名（用换行符分隔），版本号只保留第一个（假设同一源码包的版本相同）
        pkg_names = "\n".join([p[0] for p in pkg_list])
        # 只保留第一个版本号
        versions = pkg_list[0][1] if pkg_list else ""

        ws.append([source_pkg, pkg_count, pkg_names, versions])

    # 自动调整列宽
    print("正在调整列宽...")
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                cell_value = str(cell.value) if cell.value else ""
                # 对于多行内容，取最长的一行
                lines = cell_value.split("\n")
                for line in lines:
                    if len(line) > max_length:
                        max_length = len(line)
            except:
                pass
        # 限制最大宽度
        adjusted_width = min(max_length + 2, 80)
        ws.column_dimensions[column_letter].width = adjusted_width

    # 设置对齐方式和自动换行
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # 保存文件
    print(f"正在保存到 {output_file}...")
    wb.save(output_file)

    elapsed = time.time() - start_time
    print(f"\n完成！")
    print(f"- 总包数: {total}")
    print(f"- 唯一源码包数: {len(source_groups)}")
    print(f"- 合并后行数: {len(source_groups)}")
    print(f"- 耗时: {elapsed:.1f} 秒")
    print(f"- 结果已保存到: {output_file}")


if __name__ == "__main__":
    main()
