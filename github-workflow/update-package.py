#!/usr/bin/env python3
"""
Debian 软件包自动更新脚本 (使用 gh CLI)

功能：
1. 从指定链接或包名下载 Debian 源码包
2. 克隆目标 GitHub 仓库
3. 合并更新（保留 debian/deepin 目录）
4. 使用 gh CLI 自动创建 Pull Request

用法：
    python3 update-package.py --repo https://github.com/deepin-community/bash --package bash/unstable
    python3 update-package.py --repo https://github.com/deepin-community/bash --package /path/to/package.dsc

要求：
    - 已安装并配置 gh CLI (gh auth login)
    - 有对应仓库的写入权限
"""

import argparse
import atexit
import difflib
import glob
import os
import re
import shutil
import subprocess
import sys
from os import chdir, mkdir
from os.path import isdir
from pathlib import Path
from shutil import copytree, rmtree
from tempfile import mkdtemp
from typing import Optional

from debian.changelog import Changelog
from debian.deb822 import Deb822, Sources
from debian.debian_support import Version, version_compare


# ============ GitHub CLI 检查 ============


def check_gh_cli():
    """检查 gh CLI 是否安装和认证"""
    try:
        result = subprocess.run(
            ["gh", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"✓ 已安装 gh CLI: {result.stdout.split()[2]}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ 错误: 未安装 gh CLI")
        print("   请安装: https://cli.github.com/")
        sys.exit(1)

    # 检查认证状态
    try:
        result = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            text=True,
            check=True,
        )
        print("✓ gh CLI 已认证")
    except subprocess.CalledProcessError:
        print("❌ 错误: gh CLI 未认证")
        print("   请运行: gh auth login")
        sys.exit(1)


# ============ 版本处理工具 ============


def mangle_version(version: str) -> str:
    """将 Debian 版本号转换为 Git 分支名"""
    version = version.replace(":", "%").replace("~", "_")
    version = re.sub(r"\.(?=(\.|$|lock$))", ".#", version)
    return version


def get_upstream_version(version: str) -> str:
    """获取上游版本号"""
    upstream = Version(version).upstream_version
    if upstream is None:
        raise ValueError(f"无法从版本 {version} 解析上游版本号")
    return upstream


# ============ Git 操作 ============


def cleanup_dir(directory: str):
    """清理临时目录"""
    if "dcbot" in directory and os.path.exists(directory):
        print(f"清理临时目录: {directory}")
        rmtree(directory)


def set_git_author():
    """设置 Git 提交者信息"""
    subprocess.check_output(
        "git config user.name deepin-community-bot[bot]",
        shell=True,
    )
    subprocess.check_output(
        "git config user.email 156989552+deepin-community-bot[bot]@users.noreply.github.com",
        shell=True,
    )


def fix_chatops_workflow():
    """修复 chatOps 工作流配置"""
    chatops_file = ".github/workflows/call-chatOps.yml"

    # 确保这是一个软件包
    if not os.path.isdir("debian") or not os.path.exists("debian/changelog"):
        print(f"不是软件包项目，跳过修复 {chatops_file}")
        return False

    if not os.path.exists(chatops_file):
        print(f"未找到 {chatops_file}，跳过修复")
        return False

    try:
        diff = """\
diff --git a/.github/workflows/call-chatOps.yml b/.github/workflows/call-chatOps.yml
index ad09472..83ef38c 100644
--- a/.github/workflows/call-chatOps.yml
+++ b/.github/workflows/call-chatOps.yml
@@ -6,5 +6,4 @@ on:
 jobs:
   chatopt:
     uses: deepin-community/.github/.github/workflows/chatOps.yml@master
-    secrets:
-      APP_PRIVATE_KEY: ${{ secrets.APP_PRIVATE_KEY }}
+    secrets: inherit
"""
        subprocess.run(
            [
                "patch",
                "-p1",
                "--fuzz=0",
                "--no-backup-if-mismatch",
                "--reject-file=/dev/null",
                "--forward",
                "--batch",
                "--force",
            ],
            input=diff,
            check=True,
            text=True,
        )

        subprocess.run(f"git add {chatops_file}", check=True, shell=True, text=True)
        subprocess.run(
            ["git", "commit", "-m", "chore: set secrets to inherit in chatOps"],
            text=True,
            check=True,
        )
        subprocess.check_output(["git", "push"])
        print("已修复 chatOps 工作流")
        return True
    except subprocess.SubprocessError as e:
        print(f"修复 chatOps 失败: {e}")
        return False


# ============ PR 描述生成 ============


def generate_pr_body(old_dir: str, new_dir: str) -> str:
    """生成 PR 描述内容"""
    old_control = list(Deb822.iter_paragraphs(open(f"{old_dir}/debian/control")))
    old_changelog = Changelog(open(f"{old_dir}/debian/changelog"))

    new_control = list(Deb822.iter_paragraphs(open(f"{new_dir}/debian/control")))
    new_changelog = Changelog(open(f"{new_dir}/debian/changelog"))

    body = "## 基本信息\n\n"
    body += f"**旧版本:** {old_changelog.full_version}\n\n"
    body += f"**新版本:** {new_changelog.full_version}\n\n"

    # 检查包格式变化
    old_native = "-" not in old_changelog.full_version
    new_native = "-" not in new_changelog.full_version

    if old_native != new_native:
        body += "> **注意:** 上游更改了包格式。"
        body += f"之前: {'原生(native)' if old_native else 'quilt'}"
        body += f", 现在: {'原生(native)' if new_native else 'quilt'}\n\n"

    # 检查 Deepin 补丁
    if "dde" in old_changelog.full_version or "deepin" in old_changelog.full_version:
        body += "> **警告:** 旧版本可能包含 dde/deepin 补丁，请仔细审查。\n\n"

    # 检查软件包列表变化（可能的过渡）
    old_packages = [section["Package"] for section in old_control[1:]]
    new_packages = [section["Package"] for section in new_control[1:]]

    removed_packages = [
        p for p in old_packages if p not in new_packages and p != "template-repository"
    ]

    if removed_packages:
        body += "## 潜在过渡\n\n"
        body += "以下软件包在新版本中不存在:\n"
        for pkg in removed_packages:
            body += f"- **{pkg}**\n"
        body += "\n"

    # 检查 64-bit time_t 过渡
    new_control_text = open(f"{new_dir}/debian/control").read()
    new_rules_text = (
        open(f"{new_dir}/debian/rules").read()
        if os.path.exists(f"{new_dir}/debian/rules")
        else ""
    )

    if (
        "t64:Provides" in new_control_text
        or "t64:Provides" in new_rules_text
        or "dpkg-dev (>= 1.22.5)" in new_control_text
        or "X-Time64-Compat" in new_control_text
    ):
        body += "## 64-bit time_t 过渡\n\n"
        body += "> [!CAUTION]\n"
        body += "> 此软件包假定已完成 **64-bit time_t** 过渡。\n\n"

    # Patch 系列差异
    old_series = []
    new_series = []

    if os.path.exists(f"{old_dir}/debian/patches/series"):
        old_series = open(f"{old_dir}/debian/patches/series").readlines()
    if os.path.exists(f"{new_dir}/debian/patches/series"):
        new_series = open(f"{new_dir}/debian/patches/series").readlines()

    diff = "".join(
        difflib.unified_diff(
            old_series,
            new_series,
            "debian/patches/series",
            "debian/patches/series",
        )
    )

    if diff.strip():
        body += "## Patch 系列变更\n\n"
        body += "```diff\n"
        body += diff
        body += "```\n\n"

    return body


# ============ 核心更新逻辑 ============


def parse_repo_url(repo_url: str) -> tuple[str, str]:
    """解析 GitHub 仓库 URL，返回 (owner, repo_name)"""
    patterns = [
        r"github\.com/([^/]+)/([^/]+?)(?:\.git)?$",
        r"github\.com/([^/]+)/([^/]+?)/?$",
    ]

    for pattern in patterns:
        match = re.search(pattern, repo_url)
        if match:
            return match.group(1), match.group(2)

    raise ValueError(f"无法解析仓库 URL: {repo_url}")


def parse_package_input(package_input: str) -> tuple[str, Optional[str], bool]:
    """解析软件包输入，返回 (package_name_or_path, suite, is_dsc_file)"""
    # 检查是否为本地 .dsc 文件
    if package_input.endswith(".dsc") and os.path.exists(package_input):
        return package_input, None, True

    # 检查是否为 http/https URL
    if package_input.startswith(("http://", "https://")):
        if ".dsc" in package_input:
            return package_input, None, True
        raise ValueError(f"URL 必须指向 .dsc 文件: {package_input}")

    # 检查是否为 包名/分支 格式
    pkg_match = re.search(r"^([a-z0-9][a-z0-9+\-.]+)(?:/([a-z]+))?$", package_input)
    if pkg_match:
        suite = pkg_match.group(2) or "unstable"
        if suite == "sid":
            suite = "unstable"
        elif suite == "rc-buggy":
            suite = "experimental"
        return pkg_match.group(1), suite, False

    raise ValueError(f"无法解析软件包输入: {package_input}")


def download_source_package(
    package_name: str,
    suite: str,
    work_dir: str,
    is_dsc: bool = False,
    dsc_path_or_url: Optional[str] = None,
) -> Sources:
    """下载或复制 Debian 源码包，返回 Sources 对象"""
    import requests

    source_dir = os.path.join(work_dir, "SOURCE")
    mkdir(source_dir)
    chdir(source_dir)

    if is_dsc and dsc_path_or_url:
        if os.path.isfile(dsc_path_or_url):
            # 本地 .dsc 文件
            print(f"使用本地 .dsc 文件: {dsc_path_or_url}")

            # 获取源文件所在目录和文件名
            source_dir_orig = os.path.dirname(dsc_path_or_url)
            dsc_filename = os.path.basename(dsc_path_or_url)
            dsc_path = os.path.join(source_dir, dsc_filename)

            # 解析 .dsc 文件获取包名
            with open(dsc_path_or_url) as f:
                sources = Sources(f.read())
            package_name = sources.get("Source", "")

            # 复制 .dsc 文件
            shutil.copy2(dsc_path_or_url, dsc_path)

            # 从 .dsc 文件名推断基础名称 (移除 .dsc 后缀)
            base_name = (
                dsc_filename[:-4] if dsc_filename.endswith(".dsc") else dsc_filename
            )

            # 复制同目录下所有相关源文件
            source_files_copied = 0
            for filename in os.listdir(source_dir_orig):
                # 复制 orig.tar.*, debian.tar.*, *.tar.gz 等源文件
                if filename.startswith(base_name) or (
                    package_name and filename.startswith(package_name)
                ):
                    src = os.path.join(source_dir_orig, filename)
                    dst = os.path.join(source_dir, filename)
                    if os.path.isfile(src) and not os.path.exists(dst):
                        shutil.copy2(src, dst)
                        source_files_copied += 1

            if source_files_copied > 0:
                print(f"复制了 {source_files_copied} 个源文件")

        elif dsc_path_or_url.startswith(("http://", "https://")):
            # 从 URL 下载
            print(f"从 URL 下载: {dsc_path_or_url}")

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }

            # 下载 .dsc 文件
            r = requests.get(dsc_path_or_url, headers=headers, timeout=30)
            r.raise_for_status()
            sources = Sources(r.text)

            # 保存 .dsc 文件到本地
            dsc_filename = os.path.basename(dsc_path_or_url)
            with open(dsc_filename, "wb") as f:
                f.write(r.content)

            # 使用 dget 下载完整的源码包
            subprocess.check_output(
                [
                    "dget",
                    "--download-only",
                    "--allow-unauthenticated",
                    dsc_filename,
                ]
            )
        else:
            raise ValueError(f"无效的 .dsc 路径: {dsc_path_or_url}")
    else:
        # 从 apt 下载
        print(f"从 apt 下载: {package_name}/{suite}")

        # 获取 Sources 文件路径
        filename = (
            subprocess.check_output(
                f'apt-get indextargets "MetaKey: main/source/Sources" | '
                f"grep-dctrl -XF Suite: {suite} -o -XF Codename: {suite} -ns Filename",
                text=True,
                shell=True,
            )
            .strip()
            .split()
        )

        if len(filename) != 1:
            raise RuntimeError(f"无法找到 {suite} 的 Sources 文件")

        filename = filename[0]

        if not os.path.exists(filename):
            raise FileNotFoundError(f"Sources 文件不存在: {filename}")

        # 读取包信息
        sources_text = subprocess.check_output(
            f"/usr/lib/apt/apt-helper cat-file {filename} | grep-dctrl -XP {package_name}",
            shell=True,
            text=True,
        )

        # 选择最新版本
        sources_list = list(Sources.iter_paragraphs(sources_text))
        if not sources_list:
            raise ValueError(f"在 {suite} 中未找到包: {package_name}")

        sources = sources_list[0]
        for src in sources_list[1:]:
            if version_compare(src["Version"], sources["Version"]) > 0:
                sources = src

        # 下载源码包
        subprocess.check_output(
            [
                "apt",
                "source",
                "--download-only",
                "--only-source",
                f"{package_name}/{suite}",
            ]
        )

    return sources


def clone_github_repo(owner: str, repo: str, work_dir: str) -> str:
    """克隆 GitHub 仓库，返回克隆目录路径"""
    repo_dir = os.path.join(work_dir, "GIT.OLD")

    print(f"克隆仓库: {owner}/{repo}")
    subprocess.check_output(
        ["gh", "repo", "clone", f"{owner}/{repo}", repo_dir],
        cwd=work_dir,
    )

    return repo_dir


def merge_and_commit(
    old_dir: str,
    source_dir: str,
    branch_name: str,
    package_name: str,
) -> str:
    """合并源码包到仓库并提交，返回版本号"""
    # 解压源码包
    dsc_files = glob.glob(os.path.join(source_dir, "*.dsc"))
    if len(dsc_files) != 1:
        raise ValueError(f"期望一个 .dsc 文件，找到 {len(dsc_files)} 个")

    new_dir = os.path.join(os.path.dirname(source_dir), "GIT.NEW")
    subprocess.check_output(
        ["dpkg-source", "--skip-patches", "--extract", dsc_files[0], new_dir]
    )

    chdir(new_dir)

    # 读取版本号
    with open("debian/changelog") as f:
        version = f.readline().split()[1][1:-1]

    # 清理不需要的目录
    for dirname in [".git", ".github", ".pc"]:
        if os.path.exists(dirname):
            subprocess.check_output(["rm", "-rf", dirname])

    # 确保没有 debian/deepin 目录
    if isdir("debian/deepin"):
        raise RuntimeError("新源码包中不应包含 debian/deepin 目录")

    # 复制旧仓库的 .git 目录
    copytree(os.path.join(old_dir, ".git"), os.path.join(new_dir, ".git"))

    # 检出 debian/deepin 和 .github
    try:
        subprocess.check_output(["git", "checkout", "--", "debian/deepin", ".github/"])
    except subprocess.CalledProcessError:
        pass

    # 创建并切换到新分支
    try:
        subprocess.check_output(["git", "branch", "-D", branch_name])
    except subprocess.CalledProcessError:
        pass

    subprocess.check_output(["git", "checkout", "-b", branch_name])

    # 设置提交者
    set_git_author()

    # 提交更改
    subprocess.check_output(["git", "add", "-f", "."])
    commit_message = f"feat: update {package_name} to {version}"
    subprocess.check_output(["git", "commit", "-m", commit_message])

    # 推送到远程
    print(f"推送分支: {branch_name}")
    subprocess.check_output(["git", "push", "-uf", "origin", branch_name])

    return version


def create_pull_request(
    owner: str,
    repo: str,
    branch: str,
    title: str,
    body: str,
    draft: bool = True,
) -> dict:
    """使用 gh CLI 创建 Pull Request，返回 PR 信息字典"""
    print(f"创建 Pull Request: {title}")

    cmd = [
        "gh",
        "pr",
        "create",
        "--repo",
        f"{owner}/{repo}",
        "--base",
        "master",
        "--head",
        branch,
        "--title",
        title,
        "--body",
        body,
    ]

    if draft:
        cmd.append("--draft")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True,
    )

    pr_url = result.stdout.strip()
    pr_number = pr_url.split("/")[-1]

    print(f"\n✅ Pull Request 创建成功!")
    print(f"   URL: {pr_url}")
    print(f"   编号: #{pr_number}")

    return {
        "html_url": pr_url,
        "number": int(pr_number),
    }


# ============ 主函数 ============


def update_package(
    repo_url: str,
    package_input: str,
    branch: Optional[str] = None,
    requester: Optional[str] = None,
    draft: bool = True,
) -> dict:
    """更新软件包的主函数"""
    # 解析仓库信息
    owner, repo_name = parse_repo_url(repo_url)
    print(f"目标仓库: {owner}/{repo_name}")

    # 解析软件包信息
    package_name, suite, is_dsc = parse_package_input(package_input)
    print(f"软件包: {package_name}, 版本分支: {suite or 'DSC文件'}")

    # 创建工作目录
    cache_dir = Path.home() / ".cache" / "dcbot"
    cache_dir.mkdir(parents=True, exist_ok=True)
    work_dir = mkdtemp(prefix="update-package.", dir=cache_dir)
    atexit.register(cleanup_dir, work_dir)

    print(f"工作目录: {work_dir}")
    chdir(work_dir)

    # 克隆仓库
    old_dir = clone_github_repo(owner, repo_name, work_dir)

    # 修复 chatOps（失败不阻塞）
    chdir(old_dir)
    set_git_author()
    try:
        fix_chatops_workflow()
    except Exception as e:
        print(f"⚠️  修复 chatOps 跳过: {e}")

    # 下载或复制源码包
    chdir(work_dir)
    dsc_path = package_input if is_dsc else None
    sources = download_source_package(
        package_name, suite or "unstable", work_dir, is_dsc, dsc_path
    )

    # 获取实际的包名（如果是 .dsc 文件）
    if is_dsc and not package_name:
        package_name = sources.get("Source", "")

    # 确定分支名
    if not branch:
        upstream_ver = get_upstream_version(sources["Version"])
        branch = f"auto-update/{mangle_version(upstream_ver)}"

    # 合并并提交
    chdir(work_dir)
    version = merge_and_commit(
        old_dir, os.path.join(work_dir, "SOURCE"), branch, package_name
    )

    # 生成 PR 描述
    new_dir = os.path.join(work_dir, "GIT.NEW")
    pr_body = generate_pr_body(old_dir, new_dir)

    if requester:
        pr_body = f"此 Pull Request 由 {requester} 请求创建。\n\n" + pr_body

    pr_title = f"feat: update {package_name} to {version}"

    # 创建 PR
    pr_info = create_pull_request(
        owner=owner,
        repo=repo_name,
        branch=branch,
        title=pr_title,
        body=pr_body,
        draft=draft,
    )

    return pr_info


def main():
    parser = argparse.ArgumentParser(
        description="Debian 软件包自动更新工具 (使用 gh CLI)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 从 apt 更新软件包
  python3 update-package.py --repo https://github.com/deepin-community/bash --package bash/unstable

  # 从本地 .dsc 文件更新
  python3 update-package.py --repo https://github.com/deepin-community/bash \\
      --package /path/to/bash_5.2.21-2.dsc

  # 指定分支名并创建非草稿 PR
  python3 update-package.py --repo https://github.com/deepin-community/nginx \\
      --package nginx --branch topic-nginx-update --no-draft

要求:
  - 已安装 gh CLI (https://cli.github.com/)
  - 已运行 gh auth login 进行认证
        """,
    )

    parser.add_argument(
        "--repo",
        required=True,
        help="GitHub 仓库地址 (如: https://github.com/deepin-community/bash)",
    )

    parser.add_argument(
        "--package",
        required=True,
        help="软件包名（如: bash/unstable）或本地 .dsc 文件路径",
    )

    parser.add_argument(
        "--branch",
        help="自定义分支名（默认: auto-update/<version>）",
    )

    parser.add_argument(
        "--requester",
        help="请求者用户名（用于 PR 描述）",
    )

    parser.add_argument(
        "--no-draft",
        action="store_true",
        help="创建非草稿 PR（默认创建草稿 PR）",
    )

    args = parser.parse_args()

    # 检查 gh CLI
    check_gh_cli()

    try:
        pr_info = update_package(
            repo_url=args.repo,
            package_input=args.package,
            branch=args.branch,
            requester=args.requester,
            draft=not args.no_draft,
        )

        # 输出结果供 GitHub Actions 使用
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"pr_url={pr_info['html_url']}\n")
                f.write(f"pr_number={pr_info['number']}\n")

        return 0

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
