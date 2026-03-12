#!/usr/bin/env python3
"""
脚本：提取 changelog 文件中的所有 CVE 编号
使用方法：python3 extract_cve.py <文件名>
"""

import re
import sys


def extract_cves(file_path):
    """
    从文件中提取所有 CVE 编号
    
    参数:
        file_path: 文件路径
        
    返回:
        CVE 编号列表
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式匹配 CVE 编号
        # CVE 格式为 CVE-YYYY-数字（4位年份，至少1位数字）
        cve_pattern = r'CVE-\d{4}-\d{4,}'
        cves = re.findall(cve_pattern, content)
        
        # 去重并保持顺序
        unique_cves = []
        seen = set()
        for cve in cves:
            if cve not in seen:
                seen.add(cve)
                unique_cves.append(cve)
        
        return unique_cves
        
    except FileNotFoundError:
        print(f"错误: 文件 '{file_path}' 不存在")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 读取文件时发生错误: {e}")
        sys.exit(1)


def main():
    # 检查命令行参数
    if len(sys.argv) != 2:
        print("使用方法: python3 extract_cve.py <文件名>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    
    # 提取 CVE 编号
    cves = extract_cves(file_path)
    
    # 输出结果
    for cve in cves:
        print(cve)


if __name__ == "__main__":
    main()