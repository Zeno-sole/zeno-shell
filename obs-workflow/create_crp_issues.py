#!/usr/bin/env python3
import argparse
import pandas as pd
import os
import subprocess
import sys
import re
from typing import Optional
import requests


def read_excel_data(file_path: str) -> pd.DataFrame:
    """读取Excel文件"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Excel文件不存在: {file_path}")

    df = pd.read_excel(file_path)

    required_columns = ["主题ID", "主题名称", "CRP工作流", "测试申请单"]
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Excel文件中缺少必需的列: {col}")

    return df


def parse_deb_repo_url(repo_url: str) -> tuple:
    """从DEB仓库地址中提取base URL、distribution和components"""
    # deb [trusted=yes] https://aptly.uniontech.com/pkg/snipe-2500u1/release-candidate/xxx/ unstable main
    pattern = r"deb\s+\[[^\]]+\]\s+(https?://[^\s]+)\s+(\S+)\s+(\S+)"
    match = re.search(pattern, repo_url)
    if match:
        base_url = match.group(1)
        distribution = match.group(2)
        components = match.group(3)
        return base_url, distribution, components

    # 如果标准格式不匹配，尝试只提取base URL（用于OBS仓库）
    pattern_base = r"deb\s+\[[^\]]+\]\s+(https?://[^\s]+)"
    match_base = re.search(pattern_base, repo_url)
    if match_base:
        base_url = match_base.group(1)
        # 对于OBS仓库，distribution和components可能是"./"或其他特殊值
        # 这里我们只返回base_url，后续会检测是否为OBS仓库
        return base_url, None, None

    return None, None, None


def fetch_package_info_from_deb_repo(repo_url: str) -> list:
    """从DEB仓库中获取软件包信息，返回所有包的信息"""
    base_url, distribution, components = parse_deb_repo_url(repo_url)

    if not base_url:
        return []

    # 尝试访问OBS仓库结构（检查是否有架构目录）
    print(f"检查是否为OBS仓库: {base_url}")
    if is_obs_repo(base_url):
        print("检测到OBS仓库结构")
        packages = fetch_from_obs_repo(base_url)
        if packages:
            return packages
        else:
            # 如果OBS检测失败也尝试标准路径
            print("OBS仓库检测失败，尝试标准仓库路径")

    if not distribution or not components:
        return []

    # 构建Sources URL，格式: base_url + dists/unstable/main/source/Sources
    sources_url = (
        f"{base_url.rstrip('/')}/dists/{distribution}/{components}/source/Sources"
    )

    print(f"正在访问Sources文件: {sources_url}")

    # 所有包的信息
    all_packages = []

    try:
        response = requests.get(sources_url, timeout=10)
        if response.status_code == 200:
            packages = parse_sources_file(response.text)
            all_packages.extend(packages)
            print(f"  从Sources获取到 {len(packages)} 个包")
    except Exception as e:
        print(f"访问Sources文件失败: {e}")

    # 如果Sources失败或没有包，尝试Packages文件
    packages_url = f"{base_url.rstrip('/')}/dists/{distribution}/{components}/binary-amd64/Packages"
    print(f"正在访问Packages文件: {packages_url}")

    try:
        response = requests.get(packages_url, timeout=10)
        if response.status_code == 200:
            packages = parse_packages_file(response.text)
            all_packages.extend(packages)
            print(f"  从Packages获取到 {len(packages)} 个包")
    except Exception as e:
        print(f"访问Packages文件失败: {e}")

    return all_packages


def is_obs_repo(base_url: str) -> bool:
    """检测是否是OBS仓库结构"""
    try:
        # 尝试访问amd64目录（OBS仓库常见结构）
        test_url = f"{base_url.rstrip('/')}/amd64/"
        response = requests.head(test_url, timeout=5)
        return response.status_code == 200
    except:
        return False


def fetch_from_obs_repo(base_url: str) -> list:
    """从OBS仓库获取所有包的信息"""
    packages = []
    try:
        # 优先检查amd64目录
        amd64_url = f"{base_url.rstrip('/')}/amd64/"
        response = requests.get(amd64_url, timeout=10)

        if response.status_code == 200:
            # 从HTML中提取.deb文件名
            import re

            deb_files = re.findall(r'href="([^"]+_amd64\.deb)"', response.text)
            if deb_files:
                for deb_file in deb_files:
                    # 优先选择非debug symbol的包
                    if "-dbgsym_" in deb_file:
                        continue

                    # 从文件名提取包名和版本，格式: packagename_version_arch.deb
                    match = re.match(r"(.+)_([^_]+)_amd64\.deb", deb_file)
                    if match:
                        packages.append(
                            {
                                "name": match.group(1),
                                "version": match.group(2),
                                "is_source": False,
                                "source": None,
                            }
                        )

        # 如果amd64没找到，尝试all目录
        if not packages:
            all_url = f"{base_url.rstrip('/')}/all/"
            response = requests.get(all_url, timeout=10)
            if response.status_code == 200:
                import re

                deb_files = re.findall(r'href="([^"]+\.deb)"', response.text)
                if deb_files:
                    for deb_file in deb_files:
                        if "-dbgsym_" in deb_file:
                            continue

                        match = re.match(
                            r"(.+)_([^_]+)_(all|amd64|arm64)\.deb", deb_file
                        )
                        if match:
                            packages.append(
                                {
                                    "name": match.group(1),
                                    "version": match.group(2),
                                    "is_source": False,
                                    "source": None,
                                }
                            )
    except Exception as e:
        print(f"从OBS仓库获取包信息失败: {e}")

    print(f"从OBS仓库获取到 {len(packages)} 个包")
    return packages

    # 构建Sources URL，格式: base_url + dists/unstable/main/source/Sources
    sources_url = (
        f"{base_url.rstrip('/')}/dists/{distribution}/{components}/source/Sources"
    )

    print(f"正在访问Sources文件: {sources_url}")

    try:
        response = requests.get(sources_url, timeout=10)
        if response.status_code == 200:
            package_name, version = parse_sources_file(response.text)
            if package_name and version:
                return package_name, version, None
    except Exception as e:
        print(f"访问Sources文件失败: {e}")

    # 如果Sources失败，尝试Packages文件
    packages_url = f"{base_url.rstrip('/')}/dists/{distribution}/{components}/binary-amd64/Packages"
    print(f"正在访问Packages文件: {packages_url}")

    try:
        response = requests.get(packages_url, timeout=10)
        if response.status_code == 200:
            package_name, version, source_info = parse_packages_file(response.text)
            if package_name and version:
                return package_name, version, source_info
    except Exception as e:
        print(f"访问Packages文件失败: {e}")

    return None, None, None


def parse_sources_file(content: str) -> list:
    """解析Sources文件，返回所有包的信息"""
    packages = []
    current_pkg = {}

    lines = content.split("\n")
    for line in lines:
        if line.startswith("Package:"):
            if current_pkg and "name" in current_pkg:
                packages.append(current_pkg)
            current_pkg = {"name": line[8:].strip(), "is_source": True}
        elif line.startswith("Version:"):
            if current_pkg:
                current_pkg["version"] = line[8:].strip()
        elif line == "" and current_pkg and "name" in current_pkg:
            packages.append(current_pkg)
            current_pkg = {}

    if current_pkg and "name" in current_pkg:
        packages.append(current_pkg)

    return packages


def parse_packages_file(content: str) -> list:
    """解析Packages文件，返回所有包的信息"""
    packages = []
    current_pkg = {}

    lines = content.split("\n")
    for line in lines:
        if line.startswith("Package:"):
            if current_pkg and "name" in current_pkg:
                packages.append(current_pkg)
            current_pkg = {"name": line[8:].strip(), "is_source": False}
        elif line.startswith("Version:"):
            if current_pkg:
                current_pkg["version"] = line[8:].strip()
        elif line.startswith("Source:"):
            if current_pkg:
                current_pkg["source"] = line[7:].strip()
        elif line == "" and current_pkg and "name" in current_pkg:
            packages.append(current_pkg)
            current_pkg = {}

    if current_pkg and "name" in current_pkg:
        packages.append(current_pkg)

    return packages


def create_issue_content(row: pd.Series, repo_url: Optional[str] = None) -> tuple:
    """创建GitHub issue的内容（标题和正文）"""
    topic_id = str(row["主题ID"])
    topic_name = str(row["主题名称"])
    crp_workflow = str(row["CRP工作流"])
    test_application = str(row["测试申请单"])

    # 确定仓库地址（用于显示在issue中，优先使用传入参数）
    if repo_url:
        repository_address = repo_url
    elif "DEB仓库地址" in row and not pd.isna(row["DEB仓库地址"]):
        repository_address = str(row["DEB仓库地址"])
    else:
        repository_address = "N/A"

    # 获取软件包信息的仓库地址（始终使用表格中的DEB仓库地址）
    query_repository_address = "N/A"
    if "DEB仓库地址" in row and not pd.isna(row["DEB仓库地址"]):
        query_repository_address = str(row["DEB仓库地址"])

    # 处理多个DEB仓库地址（按换行符分割）
    repo_addresses = []
    if query_repository_address != "N/A":
        # 按换行符分割，过滤空行
        repo_addresses = [
            addr.strip()
            for addr in query_repository_address.split("\n")
            if addr.strip()
        ]

    # 从DEB仓库中获取软件包信息
    packages_info = []

    if repo_addresses:
        print(f"正在从DEB仓库获取软件包信息（共{len(repo_addresses)}个仓库）...")

        for i, repo_addr in enumerate(repo_addresses, 1):
            print(f"处理第{i}个仓库...")
            repo_packages = fetch_package_info_from_deb_repo(repo_addr)

            for pkg in repo_packages:
                print(f"  成功获取: {pkg['name']} {pkg.get('version', 'N/A')}")

                # 过滤掉debug symbol包
                if "-dbgsym" in pkg["name"]:
                    continue

                source_info = None
                if pkg.get("is_source"):
                    source_info = "source package"
                elif pkg.get("source"):
                    source_info = pkg["source"]
                else:
                    source_info = "binary package"

                packages_info.append(
                    {
                        "name": pkg["name"],
                        "version": pkg.get("version", "N/A"),
                        "source_info": source_info,
                    }
                )
    else:
        print("没有可用的仓库地址")

    # 去重：只保留每个包名的第一个版本，优先选择源码包
    seen_packages = {}
    unique_packages = []
    for pkg in packages_info:
        pkg_name = pkg["name"]
        if pkg_name not in seen_packages:
            seen_packages[pkg_name] = pkg
            unique_packages.append(pkg)
        elif (
            pkg.get("source_info") == "source package"
            and seen_packages[pkg_name].get("source_info") != "source package"
        ):
            # 如果当前是源码包而之前已存储的不是，替换
            seen_packages[pkg_name] = pkg
            unique_packages = [p for p in unique_packages if p["name"] != pkg_name]
            unique_packages.append(pkg)

    packages_info = unique_packages

    # 构建标题
    title = f"{topic_name}_CRP_{topic_id}"

    # 构建正文
    body_parts = []

    # changelog部分
    body_parts.append("### changelog | 更新信息\n")

    if topic_name and not pd.isna(row.get("主题描述")):
        body_parts.append(f"chore: {row['主题描述']}\n\n")

    # package information部分
    if packages_info:
        body_parts.append("### package information | 软件包信息\n")

        if len(packages_info) == 1:
            # 单个包的情况
            pkg = packages_info[0]
            if pkg["source_info"]:
                body_parts.append(
                    f"{pkg['name']}|{pkg['version']} (source: {pkg['source_info']})\n\n"
                )
            else:
                body_parts.append(f"{pkg['name']}|{pkg['version']}\n\n")
        else:
            # 多个包的情况
            body_parts.append("| Package | Version | Source |\n")
            body_parts.append("|---------|---------|--------|\n")
            for pkg in packages_info:
                source_col = pkg["source_info"] if pkg["source_info"] else "binary"
                body_parts.append(
                    f"| {pkg['name']} | {pkg['version']} | {source_col} |\n"
                )
            body_parts.append("\n")

    # Package repository address部分
    display_repos = []
    if repo_url and repo_url != "N/A":
        display_repos = [repo_url]
    elif repo_addresses:
        display_repos = repo_addresses

    if display_repos:
        body_parts.append("### Package repository address | 软件包仓库地址\n")
        for addr in display_repos:
            body_parts.append(f"{addr}\n")
        body_parts.append("\n")

    # test suggestion部分（从CRP详情或其他字段获取）
    if "主题描述" in row and not pd.isna(row["主题描述"]):
        body_parts.append("### test suggestion | 测试建议\n")
        body_parts.append(f"{row['主题描述']}\n\n")

    # Sphere of influence部分
    body_parts.append("### Sphere of influence | 影响范围\n")
    body_parts.append(f"{crp_workflow}\n\n")

    # ADDITIONAL INFORMATION部分
    body_parts.append("### ADDITIONAL INFORMATION | 额外补充\n")
    if test_application and test_application != "nan":
        body_parts.append(f"- 测试申请单: {test_application}\n")
    body_parts.append("\n")

    body = "".join(body_parts)

    return title, body


def run_command(cmd: list, check: bool = False) -> tuple:
    """执行shell命令"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=check)
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout + e.stderr


def create_github_issue(
    title: str,
    body: str,
    assignee: str = "xuqi27837288",
    label: str = "Project:integrated",
    project_url: str = "https://github.com/orgs/linuxdeepin/projects/21",
    milestone: str = "v25-Release",
) -> bool:
    """使用gh命令创建GitHub issue"""
    # 创建issue
    cmd = [
        "gh",
        "issue",
        "create",
        "--repo",
        "linuxdeepin/developer-center",
        "--title",
        title,
        "--body",
        body,
    ]

    # 添加labels
    if label:
        cmd.extend(["--label", label])

    # 添加assignee
    if assignee:
        cmd.extend(["--assignee", assignee])

    # 添加milestone
    if milestone:
        cmd.extend(["--milestone", milestone])

    success, output = run_command(cmd, check=False)

    if not success:
        print(f"创建issue失败: {output}")
        return False

    # 从输出中获取issue URL
    issue_url = output.strip()
    print(f"Issue创建成功: {issue_url}")

    # 关联project
    if project_url:
        project_num_match = re.search(r"/projects/(\d+)", project_url)
        if project_num_match:
            project_num = project_num_match.group(1)
            print(f"\n正在关联Project: {project_url}")

            issue_num = issue_url.split("/")[-1]

            # 第一步：获取Project ID
            print("获取Project ID...")
            cmd_get_project = [
                "gh",
                "api",
                "graphql",
                "-f",
                f'query={{organization(login: "linuxdeepin"){{projectV2(number: {project_num}){{id}}}}}}',
            ]
            success, output = run_command(cmd_get_project, check=False)

            if not success:
                print(f"获取Project ID失败: {output}")
                print(f"请手动关联Project: {project_url}")
                return True

            project_id = re.search(r'"id":"([^"]+)"', output)
            if not project_id:
                print(f"无法解析Project ID")
                print(f"请手动关联Project: {project_url}")
                return True
            project_id = project_id.group(1)
            print(f"Project ID: {project_id}")

            # 第二步：获取Issue的node ID
            print("获取Issue node ID...")
            cmd_get_issue = [
                "gh",
                "api",
                f"repos/linuxdeepin/developer-center/issues/{issue_num}",
            ]
            success, output = run_command(cmd_get_issue, check=False)

            if not success:
                print(f"获取Issue node ID失败: {output}")
                print(f"请手动关联Project: {project_url}")
                return True

            issue_node_id = re.search(r'"node_id":"([^"]+)"', output)
            if not issue_node_id:
                print(f"无法解析Issue node ID")
                print(f"请手动关联Project: {project_url}")
                return True
            issue_node_id = issue_node_id.group(1)
            print(f"Issue node ID: {issue_node_id}")

            # 第三步：使用GraphQL API将issue添加到project
            print("将Issue添加到Project...")
            mutation_query = """mutation($project:ID!, $issue:ID!) {
                addProjectV2ItemById(input: {projectId: $project, contentId: $issue}) {
                    item {
                        id
                    }
                }
            }"""
            cmd_add_item = [
                "gh",
                "api",
                "graphql",
                "-f",
                f"query={mutation_query}",
                "-f",
                f"project={project_id}",
                "-f",
                f"issue={issue_node_id}",
            ]
            success, output = run_command(cmd_add_item, check=False)

            if success:
                print(f"已成功关联Project")
            else:
                print(f"关联Project失败: {output}")
                print(f"请手动关联Project: {project_url}")

    return True


def main():
    parser = argparse.ArgumentParser(
        description="根据CRP提测信息创建GitHub issue",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--excel-file", "-e", required=True, help="CRP提测信息Excel文件路径"
    )
    parser.add_argument(
        "--repo-url",
        "-r",
        help="DEB仓库地址（可选，若未提供则使用表格中的DEB仓库地址）",
    )
    parser.add_argument(
        "--preview",
        "-p",
        action="store_true",
        help="预览将要创建的issue内容，不实际创建",
    )

    args = parser.parse_args()

    try:
        # 读取Excel数据
        df = read_excel_data(args.excel_file)
        print(f"读取到 {len(df)} 条CRP提测信息")

        # 处理每一行数据
        success_count = 0
        fail_count = 0

        for _, row in df.iterrows():
            topic_id = str(row["主题ID"])
            topic_name = str(row["主题名称"])

            print(f"\n正在处理: {topic_name} (ID: {topic_id})")

            # 创建issue内容
            title, body = create_issue_content(row, args.repo_url)

            print(f"创建issue: {title}")

            # 如果是预览模式，只输出内容不创建
            if args.preview:
                print("\n" + "=" * 60)
                print("ISSUE 内容预览:")
                print("=" * 60)
                print(f"\n标题: {title}\n")
                print("正文:")
                print(body)
                print("=" * 60)
                success_count += 1
                continue

            # 创建GitHub issue
            if create_github_issue(title, body):
                success_count += 1
            else:
                fail_count += 1

        # 打印总结
        print(f"\n处理完成:")
        if args.preview:
            print(f"  预览: {success_count}")
        else:
            print(f"  成功: {success_count}")
            print(f"  失败: {fail_count}")

        if not args.preview and fail_count > 0:
            sys.exit(1)

    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
