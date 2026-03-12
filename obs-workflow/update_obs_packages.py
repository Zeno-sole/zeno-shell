#!/usr/bin/env python3
import argparse
import pandas as pd
import os
import subprocess
import sys
import re
import shutil
from typing import Tuple, Optional


def parse_obs_project_url(url: str) -> str:
    """解析OBS项目URL，返回项目名称"""
    pattern = r"/project/show/([^/]+)"
    match = re.search(pattern, url)
    if not match:
        raise ValueError(f"无法从URL中解析项目名称: {url}")
    return match.group(1)


def read_excel_data(file_path: str) -> pd.DataFrame:
    """读取Excel文件"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Excel文件不存在: {file_path}")

    df = pd.read_excel(file_path)

    required_columns = ["SourcePkgName", "Commit"]
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Excel文件中缺少必需的列: {col}")

    return df


def run_command(
    cmd: list,
    cwd: Optional[str] = None,
    check: bool = False,
    timeout: Optional[int] = None,
) -> Tuple[bool, str]:
    """执行shell命令"""
    try:
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, check=check, timeout=timeout
        )
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, "命令执行超时"
    except subprocess.CalledProcessError as e:
        return False, str(e)


def update_service_file(filepath: str, commit: str) -> bool:
    """更新_service文件中的revision值"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        new_content = re.sub(
            r'<param name="revision">.*?</param>',
            f'<param name="revision">{commit}</param>',
            content,
        )

        if new_content != content:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_content)
            return True
        return False
    except Exception as e:
        print(f"更新_service文件失败: {e}")
        return False


def update_branch_request_file(filepath: str, commit: str) -> bool:
    """更新_branch_request文件中的sha值"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        new_content = re.sub(r'"sha":\s*"[^"]*"', f'"sha": "{commit}"', content)

        if new_content != content:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_content)
            return True
        return False
    except Exception as e:
        print(f"更新_branch_request文件失败: {e}")
        return False


def process_package(
    project_name: str, pkg_name: str, commit: str, workdir: str
) -> bool:
    """处理单个包，使用单包checkout方式"""
    print(f"\n处理包: {pkg_name}, Commit: {commit}")

    # 单包checkout
    pkg_dir = os.path.join(workdir, f"{project_name}/{pkg_name}")

    print(f"正在checkout包 {project_name}/{pkg_name}...")
    success, output = run_command(
        ["osc", "checkout", f"{project_name}/{pkg_name}"],
        cwd=workdir,
        check=True,
    )
    if not success:
        print(f"  Checkout失败: {output}")
        return False
    print(f"  Checkout完成")

    updated = False
    service_file = os.path.join(pkg_dir, "_service")
    branch_request_file = os.path.join(pkg_dir, "_branch_request")

    # 更新_branch_request文件（优先处理）
    if os.path.exists(branch_request_file):
        print(f"正在更新 {pkg_name} 的 _branch_request 文件...")
        if update_branch_request_file(branch_request_file, commit):
            print(f"  更新 sha 为: {commit}")
            updated = True
    # 更新_service文件（仅当不存在_branch_request文件时）
    elif os.path.exists(service_file):
        print(f"正在更新 {pkg_name} 的 _service 文件...")
        if update_service_file(service_file, commit):
            print(f"  更新 revision 为: {commit}")
            updated = True

    if updated:
        # 使用osc提交更改，最多等待10秒
        print(f"正在提交 {pkg_name} 的更改（最多等待10秒）...")
        success, output = run_command(
            ["osc", "ci", "-m", f"Update revision/sha to {commit}"],
            cwd=pkg_dir,
            check=False,
            timeout=10,
        )
        if success:
            print(f"  提交成功")
        else:
            print(f"  提交状态: {output}")

        # 清理本地目录
        project_dir = os.path.join(workdir, project_name)
        try:
            shutil.rmtree(project_dir)
            print(f"  已清理本地目录")
        except Exception as e:
            print(f"  清理目录失败: {e}")

        # 重新拉取验证更新是否完成
        print(f"正在重新拉取 {project_name}/{pkg_name} 验证...")
        success, output = run_command(
            ["osc", "checkout", f"{project_name}/{pkg_name}"],
            cwd=workdir,
            check=True,
        )
        if not success:
            print(f"  验证拉取失败: {output}")
            return False

        # 验证更新内容
        verified = False
        if os.path.exists(branch_request_file):
            with open(branch_request_file, "r", encoding="utf-8") as f:
                content = f.read()
                if f'"sha": "{commit}"' in content:
                    print(f"  验证成功: _branch_request 已更新为 {commit}")
                    verified = True
                else:
                    print(f"  验证失败: _branch_request 未包含正确的sha")
        elif os.path.exists(service_file):
            with open(service_file, "r", encoding="utf-8") as f:
                content = f.read()
                if f'<param name="revision">{commit}</param>' in content:
                    print(f"  验证成功: _service 已更新为 {commit}")
                    verified = True
                else:
                    print(f"  验证失败: _service 未包含正确的revision")

        # 清理验证目录
        try:
            shutil.rmtree(project_dir)
        except Exception as e:
            pass

        return verified
    else:
        print(f"{pkg_name} 无需更新")
        # 清理本地目录
        project_dir = os.path.join(workdir, project_name)
        try:
            shutil.rmtree(project_dir)
        except Exception as e:
            pass
        return True


def main():
    parser = argparse.ArgumentParser(
        description="更新OBS项目中包的_service或_branch_request文件（使用单包checkout方式）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--excel-file",
        "-e",
        required=True,
        help="Excel文件路径，包含SourcePkgName和Commit列",
    )
    parser.add_argument(
        "--obs-url",
        "-u",
        required=True,
        help="OBS项目URL，例如: https://build.deepin.com/project/show/deepin:CI:TestingIntegration:test-integration-pr-3088",
    )
    parser.add_argument(
        "--workdir",
        "-w",
        default=os.path.join(os.getcwd(), "obs-workdir"),
        help="工作目录，用于存放checkout的项目（默认: ./obs-workdir）",
    )

    args = parser.parse_args()

    try:
        # 解析项目名称
        project_name = parse_obs_project_url(args.obs_url)
        print(f"项目名称: {project_name}")

        # 读取Excel数据
        df = read_excel_data(args.excel_file)
        print(f"读取到 {len(df)} 条包信息")

        # 创建工作目录
        if not os.path.exists(args.workdir):
            os.makedirs(args.workdir)

        # 处理每个包（使用单包checkout方式）
        success_count = 0
        fail_count = 0

        for _, row in df.iterrows():
            pkg_name = str(row["SourcePkgName"])
            commit = str(row["Commit"])

            if process_package(project_name, pkg_name, commit, args.workdir):
                success_count += 1
            else:
                fail_count += 1

        # 打印总结
        print(f"\n处理完成:")
        print(f"  成功: {success_count}")
        print(f"  失败: {fail_count}")

        if fail_count > 0:
            sys.exit(1)

    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
