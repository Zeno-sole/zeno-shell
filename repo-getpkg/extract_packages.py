#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys
import os
import urllib.request
import urllib.error
import gzip
import lzma
from collections import defaultdict

# 支持的架构列表
SUPPORTED_ARCHS = ['amd64', 'arm64', 'riscv64', 'loong64', 'sw64', 'mips64el']

# 通用架构标记
ANY_ARCHS = ['any', 'all', 'linux-any']

def parse_arch_field(arch_str):
    """
    解析架构字段，返回该包支持的架构列表
    
    参数:
        arch_str: 架构字符串，如 "any", "i386,amd64,x32" 等
    
    返回:
        支持的架构列表
    """
    # 如果是通用架构标记，返回所有支持的架构
    if arch_str in ANY_ARCHS:
        return SUPPORTED_ARCHS.copy()
    
    # 解析逗号分隔的架构列表
    archs = [a.strip() for a in arch_str.split(',')]
    
    # 过滤出我们支持的架构
    supported = [a for a in archs if a in SUPPORTED_ARCHS]
    
    return supported if supported else []

def download_sources_file(url):
    """
    从指定的 URL 下载 Sources 文件
    
    参数:
        url: Sources 文件的 URL（支持 .gz 和 .xz 压缩格式）
    
    返回:
        下载的文件内容（已解压）
    
    异常:
        抛出异常如果下载失败
    """
    print(f"正在从 URL 下载 Sources 文件: {url}", file=sys.stderr)
    
    try:
        # 创建请求，设置 User-Agent
        req = urllib.request.Request(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (compatible; ExtractPackages/1.0)'
            }
        )
        
        # 下载文件
        with urllib.request.urlopen(req, timeout=30) as response:
            content = response.read()
        
        # 判断是否是压缩文件并解压
        if url.endswith('.gz'):
            print("检测到 gzip 压缩，正在解压...", file=sys.stderr)
            content = gzip.decompress(content)
        elif url.endswith('.xz') or url.endswith('.lzma'):
            print("检测到 xz 压缩，正在解压...", file=sys.stderr)
            content = lzma.decompress(content)
            
        # 尝试解码为 UTF-8
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            return content.decode('latin-1')
            
    except urllib.error.URLError as e:
        raise Exception(f"无法下载文件: {e.reason}")
    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP 错误: {e.code} - {e.reason}")
    except Exception as e:
        raise Exception(f"下载失败: {e}")

def parse_apt_repo_line(repo_line):
    """
    解析 apt 仓库配置行，提取基础 URL、发行版和组件
    
    参数:
        repo_line: apt 仓库行，如 "deb https://url/ distribution components"
    
    返回:
        (base_url, distribution, components) 元组
    """
    # 移除 [trusted=yes] 等选项
    repo_line = re.sub(r'\[.*?\]', '', repo_line)
    
    # 分割行
    parts = repo_line.strip().split()
    
    if len(parts) < 3:
        raise ValueError("无效的仓库格式")
    
    # parts[0] 应该是 "deb" 或 "deb-src"
    # parts[1] 是 URL
    # parts[2] 是发行版
    # parts[3:] 是组件列表
    
    repo_type = parts[0]
    base_url = parts[1].rstrip('/')
    distribution = parts[2]
    components = parts[3:] if len(parts) > 3 else ['main']
    
    return base_url, distribution, components

def find_sources_file_url(base_url, distribution, component):
    """
    尝试找到可用的 Sources 文件 URL
    
    参数:
        base_url: 仓库基础 URL
        distribution: 发行版名称
        component: 组件名称
    
    返回:
        可用的 Sources 文件 URL，如果都不可用则返回 None
    """
    possible_urls = []
    
    # 如果发行版是 "./"，表示仓库根目录
    if distribution == './' or distribution == '.':
        # 尝试在根目录下的不同位置查找 Sources
        print(f"检测到发行版为根目录 './'，尝试多种路径", file=sys.stderr)
        
        # 可能的路径列表
        possible_paths = [
            # 直接在根目录
            f"{base_url}/Sources",
            # 在组件目录下
            f"{base_url}/{component}/Sources",
            # 在 source 组件目录下
            f"{base_url}/source/Sources",
            # 在 dists 下（标准路径）
            f"{base_url}/dists/{distribution}/{component}/source/Sources",
            # flat 仓库格式
            f"{base_url}/dists/main/source/Sources",
        ]
        
        for path in possible_paths:
            possible_urls.extend([
                f"{path}.xz",
                f"{path}.gz",
                f"{path}"
            ])
    else:
        # 标准的 Debian 仓库结构
        base_path = f"{base_url}/dists/{distribution}/{component}/source/Sources"
        print(f"尝试查找 Sources 文件，路径: {base_path}", file=sys.stderr)
        
        possible_urls = [
            f"{base_path}.xz",
            f"{base_path}.gz",
            f"{base_path}"
        ]
    
    # 尝试所有可能的 URL
    for url in possible_urls:
        print(f"  尝试: {url}", file=sys.stderr)
        try:
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'Mozilla/5.0 (compatible; ExtractPackages/1.0)'},
                method='HEAD'
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    print(f"  ✓ 找到: {url}", file=sys.stderr)
                    return url
                elif response.status == 404:
                    print(f"  ✗ 不存在: {url}", file=sys.stderr)
                    continue
                    
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"  ✗ 不存在: {url}", file=sys.stderr)
                continue
            else:
                print(f"  ✗ HTTP 错误 {e.code}", file=sys.stderr)
        except Exception as e:
            print(f"  ✗ {e}", file=sys.stderr)
    
    return None

def parse_sources_file(filename):
    """
    解析Sources文件，提取源码包和对应的二进制包信息
    
    参数:
        filename: 文件路径、URL 或单个 apt 仓库配置行
    
    返回:
        解析的包列表
    """
    packages = []
    content = None
    
    # 判断输入类型
    if filename.startswith('deb '):
        # 是 apt 仓库配置行
        print(f"\n检测到 apt 仓库配置", file=sys.stderr)
        base_url, distribution, components = parse_apt_repo_line(filename)
        print(f"基础 URL: {base_url}", file=sys.stderr)
        print(f"发行版: {distribution}", file=sys.stderr)
        print(f"组件: {', '.join(components)}", file=sys.stderr)
        
        # 尝试为每个组件查找 Sources 文件
        sources_url = None
        for component in components:
            sources_url = find_sources_file_url(base_url, distribution, component)
            if sources_url:
                break
        
        if not sources_url:
            raise Exception(f"无法在仓库中找到 Sources 文件")
        
        # 下载 Sources 文件
        content = download_sources_file(sources_url)
        
    elif filename.startswith('http://') or filename.startswith('https://'):
        # 直接是 URL
        content = download_sources_file(filename)
    else:
        # 是本地文件路径
        if not os.path.isfile(filename):
            raise FileNotFoundError(f"文件不存在: {filename}")
        
        # 读取文件，支持压缩格式
        if filename.endswith('.gz'):
            with gzip.open(filename, 'rt', encoding='utf-8') as f:
                content = f.read()
        elif filename.endswith('.xz') or filename.endswith('.lzma'):
            with lzma.open(filename, 'rt', encoding='utf-8') as f:
                content = f.read()
        else:
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
    
    # 使用正则表达式分割不同的软件包部分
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
        binary_packages_set = set()
        if binary_match:
            binary_line = binary_match.group(1)
            # 分割逗号分隔的包名，去除空格
            binary_packages_set.update([pkg.strip() for pkg in binary_line.split(',')])
        
        # 提取Package-List中的详细包信息和架构
        package_list = []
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
                        package_name = parts[0]
                        
                        # 解析架构信息
                        arch_str = 'any'  # 默认为any
                        for part in parts:
                            if part.startswith('arch='):
                                arch_str = part.replace('arch=', '')
                                break
                        
                        archs = parse_arch_field(arch_str)
                        
                        # 如果有架构支持，则添加到列表
                        if archs:
                            package_list.append({
                                'name': package_name,
                                'archs': archs
                            })
                            # 添加到二进制包集合
                            if re.match(r'^[a-zA-Z0-9][a-zA-Z0-9+\-._]+$', package_name):
                                binary_packages_set.add(package_name)
        
        # 去重并排序
        binary_packages = sorted(list(binary_packages_set))
        
        packages.append({
            'source': source_package,
            'version': version,
            'binaries': binary_packages,
            'package_list': package_list
        })
    
    return packages

def build_architecture_map(packages):
    """
    按架构构建包的映射
    
    返回一个字典，key是架构名，value是该架构支持的包列表
    """
    arch_map = defaultdict(set)
    
    for pkg in packages:
        source_pkg = pkg['source']
        version = pkg['version']
        
        # 处理Package-List中的每个二进制包
        for bin_pkg in pkg['package_list']:
            bin_name = bin_pkg['name']
            bin_archs = bin_pkg['archs']
            
            # 为每个支持的架构添加该包
            for arch in bin_archs:
                arch_map[arch].add((source_pkg, version, bin_name))
    
    # 转换为列表并排序
    for arch in arch_map:
        arch_map[arch] = sorted(arch_map[arch], key=lambda x: (x[0], x[1], x[2]))
    
    return dict(arch_map)

def format_architecture_output(arch_map):
    """
    格式化按架构分组的输出
    """
    output = []
    
    # 按架构排序输出
    for arch in sorted(arch_map.keys()):
        packages = arch_map[arch]
        output.append(f"\n{'='*80}")
        output.append(f"架构: {arch}")
        output.append(f"{'='*80}")
        output.append(f"包数量: {len(packages)}")
        output.append(f"{'-'*80}")
        output.append(f"{'源码包':<40} {'版本':<25} {'二进制包'}")
        output.append(f"{'-'*80}")
        
        for source, version, binary in packages:
            output.append(f"{source:<40} {version:<25} {binary}")
    
    return '\n'.join(output)

def format_architecture_csv(packages):
    """
    将包信息格式化为按架构分组的 CSV 格式
    
    列: 源码包, 版本, amd64, arm64, riscv64, loong64, sw64, mips64el
    
    每个架构列显示该包在该架构下的二进制包列表（多个包用分号分隔）
    """
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 构建 CSV 表头
    headers = ['源码包', '版本']
    headers.extend(SUPPORTED_ARCHS)
    writer.writerow(headers)
    
    # 为每个包收集各架构的二进制包
    for pkg in packages:
        source_pkg = pkg['source']
        version = pkg['version']
        
        # 初始化各架构的二进制包列表
        arch_binaries = {arch: [] for arch in SUPPORTED_ARCHS}
        
        # 遍历 package_list，按架构收集二进制包
        for bin_pkg in pkg['package_list']:
            bin_name = bin_pkg['name']
            bin_archs = bin_pkg['archs']
            
            for arch in bin_archs:
                if arch in SUPPORTED_ARCHS:
                    arch_binaries[arch].append(bin_name)
        
        # 构建数据行
        row = [source_pkg, version]
        for arch in SUPPORTED_ARCHS:
            # 将该架构的二进制包列表用空格连接
            row.append(' '.join(sorted(arch_binaries[arch])) if arch_binaries[arch] else '')
        
        writer.writerow(row)
    
    return output.getvalue()

def parse_multiple_repos(input_str):
    """
    解析多个仓库配置
    
    参数:
        input_str: 输入字符串，可能包含多个仓库配置
    
    返回:
        输入列表
    """
    # 按多个连续空格或换行符分割
    inputs = re.split(r'\s{2,}', input_str.strip())
    
    # 过滤空字符串
    inputs = [inp.strip() for inp in inputs if inp.strip()]
    
    return inputs

def read_repos_from_file(filepath):
    """
    从文件中读取仓库配置
    
    参数:
        filepath: 包含仓库配置的文件路径
    
    返回:
        仓库配置列表
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 按行分割，过滤空行和注释
    repos = []
    for line in content.splitlines():
        line = line.strip()
        # 跳过空行
        if not line:
            continue
        # 跳过注释行（以 # 开头）
        if line.startswith('#'):
            continue
        # 移除行内注释（# 之后的内容）
        if '#' in line:
            line = line.split('#')[0].strip()
            # 如果移除注释后只剩空格，跳过
            if not line:
                continue
        repos.append(line)
    
    return repos

def is_sources_file(filepath):
    """
    判断文件是否是 Sources 文件（而不是仓库列表文件）
    
    参数:
        filepath: 文件路径
    
    返回:
        True 如果是 Sources 文件，False 否则
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        first_line = f.readline().strip()
        # Sources 文件通常以 "Package:" 开头
        return first_line.startswith('Package:')

def main():
    if len(sys.argv) < 2:
        print("用法: python3 extract_packages.py <Sources文件路径|URL|apt仓库配置|仓库列表文件>", file=sys.stderr)
        print("\n示例:", file=sys.stderr)
        print("  本地Sources文件: python3 extract_packages.py Sources", file=sys.stderr)
        print("  远程URL: python3 extract_packages.py https://example.com/dists/stable/main/source/Sources", file=sys.stderr)
        print("  单个 apt仓库: python3 extract_packages.py 'deb https://url/ unstable main'", file=sys.stderr)
        print("  多个 apt仓库(命令行): python3 extract_packages.py 'deb https://repo1/ ./ main    deb [trusted=yes] https://repo2/ unstable main'", file=sys.stderr)
        print("  多个 apt仓库(文件): python3 extract_packages.py list", file=sys.stderr)
        print("\n注意:", file=sys.stderr)
        print("  - 多个仓库之间用多个空格分隔（至少2个空格）", file=sys.stderr)
        print("  - 仓库列表文件每行一个仓库配置", file=sys.stderr)
        sys.exit(1)
    
    input_arg = sys.argv[1]
    inputs = []
    
    # 检查是否是文件
    if os.path.isfile(input_arg) and not input_arg.startswith('http') and not input_arg.startswith('deb '):
        # 是文件路径，需要判断是 Sources 文件还是仓库列表文件
        if is_sources_file(input_arg):
            # 是 Sources 文件
            inputs = [input_arg]
            print(f"检测到 Sources 文件: {input_arg}", file=sys.stderr)
        else:
            # 是仓库列表文件
            print(f"从文件读取仓库配置: {input_arg}", file=sys.stderr)
            try:
                inputs = read_repos_from_file(input_arg)
                print(f"文件中包含 {len(inputs)} 个仓库配置", file=sys.stderr)
            except Exception as e:
                print(f"错误: 无法读取文件 {input_arg}: {e}", file=sys.stderr)
                sys.exit(1)
    else:
        # 是直接输入（可能包含多个仓库）
        print(f"解析命令行输入", file=sys.stderr)
        # 合并所有参数（支持用引号传入多个仓库）
        input_str = ' '.join(sys.argv[1:])
        # 尝试分割多个仓库
        inputs = parse_multiple_repos(input_str)
    
    print(f"检测到 {len(inputs)} 个输入源", file=sys.stderr)
    print("=" * 80, file=sys.stderr)
    
    all_packages = []
    
    try:
        for i, filename in enumerate(inputs, 1):
            print(f"\n[{i}/{len(inputs)}] 处理: {filename[:50]}{'...' if len(filename) > 50 else ''}", file=sys.stderr)
            print("-" * 80, file=sys.stderr)
            
            try:
                packages = parse_sources_file(filename)
                
                if packages:
                    print(f"成功解析 {len(packages)} 个源码包", file=sys.stderr)
                    all_packages.extend(packages)
                else:
                    print("警告: 未找到任何软件包信息", file=sys.stderr)
                    
            except Exception as e:
                print(f"错误: {e}", file=sys.stderr)
                print("跳过此仓库，继续处理下一个...", file=sys.stderr)
                continue
        
        # 合并相同的源码包（保留最新版本）
        print("\n" + "=" * 80, file=sys.stderr)
        print("合并包信息...", file=sys.stderr)
        print("=" * 80, file=sys.stderr)
        
        package_dict = {}
        for pkg in all_packages:
            source = pkg['source']
            # 如果已经存在，保留版本较新的
            if source not in package_dict:
                package_dict[source] = pkg
            else:
                # 简单的版本比较，实际可以使用更复杂的版本比较算法
                existing = package_dict[source]
                if pkg['version'] != existing['version']:
                    print(f"警告: {source} 存在多个版本: {existing['version']}, {pkg['version']}", file=sys.stderr)
                    print(f"  保留版本: {pkg['version']}", file=sys.stderr)
                    package_dict[source] = pkg
        
        all_packages = list(package_dict.values())
        all_packages.sort(key=lambda x: x['source'])
        
        print(f"合并后共 {len(all_packages)} 个源码包", file=sys.stderr)
        
        if not all_packages:
            print("\n未找到任何软件包信息", file=sys.stderr)
            return
        
        # 构建按架构分组的映射
        arch_map = build_architecture_map(all_packages)
        
        # 生成按架构分组的输出
        arch_output = format_architecture_output(arch_map)
        print(arch_output)
        
        # 同时生成 CSV 文件
        csv_output = format_architecture_csv(all_packages)
        
        # 将 CSV 输出到当前目录的文件
        csv_filename = 'packages_by_architecture.csv'
        with open(csv_filename, 'w', encoding='utf-8', newline='') as f:
            f.write(csv_output)
        
        print(f"\nCSV 文件已生成: {csv_filename}", file=sys.stderr)
        
        # 将统计信息输出到标准错误
        print("\n" + "="*80, file=sys.stderr)
        print("统计信息:", file=sys.stderr)
        print("="*80, file=sys.stderr)
        print(f"源码包总数: {len(all_packages)}", file=sys.stderr)
        
        total_binaries = sum(len(pkg['binaries']) for pkg in all_packages)
        print(f"二进制包总数（不区分架构）: {total_binaries}", file=sys.stderr)
        
        print(f"\n按架构统计:", file=sys.stderr)
        print(f"{'-' * 30}", file=sys.stderr)
        for arch in sorted(arch_map.keys()):
            print(f"{arch:<15} : {len(arch_map[arch]):>6} 个包", file=sys.stderr)
        
        print(f"\n支持的架构: {', '.join(SUPPORTED_ARCHS)}", file=sys.stderr)
        
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()