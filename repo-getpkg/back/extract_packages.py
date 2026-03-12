#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys

def parse_sources_file(filename):
    """
    解析Sources文件，提取源码包和对应的二进制包信息
    """
    packages = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 使用正则表达式分割不同的软件包部分
    # 每个软件包以"Package:"开头，后面跟着其他信息，直到下一个"Package:"或文件结束
    package_sections = re.split(r'\n(?=Package:)', content.strip())
    
    for section in package_sections:
        if not section.strip():
            continue
            
        # 提取源码包名称
        package_match = re.search(r'^Package:\s*(\S+)', section, re.MULTILINE)
        if not package_match:
            continue
            
        source_package = package_match.group(1)
        
        # 提取版本信息
        version_match = re.search(r'^Version:\s*(\S+)', section, re.MULTILINE)
        version = version_match.group(1) if version_match else "未知"
        
        # 提取Binary字段中的二进制包列表
        binary_match = re.search(r'^Binary:\s*(.+)$', section, re.MULTILINE)
        binary_packages = []
        if binary_match:
            binary_line = binary_match.group(1)
            # 分割逗号分隔的包名，去除空格
            binary_packages = [pkg.strip() for pkg in binary_line.split(',')]
        
        # 提取Package-List中的详细包信息
        package_list_match = re.search(r'Package-List:\s*\n((?:\s+.*\n)+)', section)
        if package_list_match:
            package_list_content = package_list_match.group(1)
            # 解析Package-List中的每一行
            for line in package_list_content.split('\n'):
                line = line.strip()
                if line:
                    # 每行格式：包名 deb 分类 优先级 arch=架构
                    parts = line.split()
                    if len(parts) >= 1:
                        # 确保是有效的包名（不包含特殊字符）
                        package_name = parts[0]
                        if re.match(r'^[a-zA-Z0-9][a-zA-Z0-9+\-._]+$', package_name):
                            binary_packages.append(package_name)
        
        # 去重并排序
        binary_packages = sorted(list(set(binary_packages)))
        
        packages.append({
            'source': source_package,
            'version': version,
            'binaries': binary_packages
        })
    
    return packages

def format_csv(packages):
    """
    将包信息格式化为 CSV 格式
    """
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入 CSV 表头
    writer.writerow(['源码包', '版本', '二进制包'])
    
    # 写入数据行
    for pkg in packages:
        source_pkg = pkg['source']
        version = pkg['version']
        binaries = pkg['binaries']
        
        if binaries:
            # 每个二进制包占一行
            for binary in binaries:
                writer.writerow([source_pkg, version, binary])
        else:
            # 如果没有二进制包
            writer.writerow([source_pkg, version, '(无二进制包)'])
    
    return output.getvalue()

def main():
    if len(sys.argv) != 2:
        print("用法: python3 extract_packages.py Sources")
        sys.exit(1)
    
    filename = sys.argv[1]
    
    try:
        packages = parse_sources_file(filename)
        
        if not packages:
            print("未找到任何软件包信息", file=sys.stderr)
            return
        
        # 生成 CSV 格式输出
        csv_output = format_csv(packages)
        print(csv_output, end='')
        
        # 将统计信息输出到标准错误
        print("\n统计信息:", file=sys.stderr)
        print(f"源码包总数: {len(packages)}", file=sys.stderr)
        total_binaries = sum(len(pkg['binaries']) for pkg in packages)
        print(f"二进制包总数: {total_binaries}", file=sys.stderr)
        
    except FileNotFoundError:
        print(f"错误: 文件 '{filename}' 未找到", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
