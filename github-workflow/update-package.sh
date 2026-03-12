#!/bin/bash

# 软件包自动更新脚本 - 使用示例 (使用 gh CLI)

set -e

# 显示帮助信息
show_help() {
    cat << EOF
Debian 软件包自动更新工具 (使用 gh CLI)

用法:
    $0 [选项]

选项:
    --repo URL          GitHub 仓库地址 (必需)
    --package PACKAGE   软件包名或 .dsc URL (必需)
    --branch NAME       自定义分支名
    --requester USER    请求者用户名
    --no-draft          创建非草稿 PR
    -h, --help          显示此帮助

要求:
    - 已安装 gh CLI (https://cli.github.com/)
    - 已运行 gh auth login 进行认证

示例:
    # 从 apt 更新
    $0 --repo https://github.com/deepin-community/nginx --package nginx/unstable
    
    # 从 URL 更新
    $0 --repo https://github.com/deepin-community/bash \\
        --package https://ftp.debian.org/.../bash_5.2.21-2.dsc
    
    # 指定分支名
    $0 --repo https://github.com/deepin-community/vim \\
        --package vim --branch topic-vim-9.1

EOF
}

# 解析参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --repo)
            REPO_URL="$2"
            shift 2
            ;;
        --package)
            PACKAGE="$2"
            shift 2
            ;;
        --branch)
            BRANCH_ARG="--branch $2"
            shift 2
            ;;
        --requester)
            REQUESTER_ARG="--requester $2"
            shift 2
            ;;
        --no-draft)
            NO_DRAFT_ARG="--no-draft"
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo "未知参数: $1"
            show_help
            exit 1
            ;;
    esac
done

# 检查 gh CLI
if ! command -v gh &> /dev/null; then
    echo "❌ 错误: 未安装 gh CLI"
    echo "   请安装: https://cli.github.com/"
    exit 1
fi

if ! gh auth status > /dev/null 2>&1; then
    echo "❌ 错误: gh CLI 未认证"
    echo "   请运行: gh auth login"
    exit 1
fi

echo "✓ gh CLI 已安装并认证"

# 检查必需参数
if [[ -z "$REPO_URL" || -z "$PACKAGE" ]]; then
    echo "错误: 缺少必需参数 --repo 和 --package"
    show_help
    exit 1
fi

# 检查 Python 脚本是否存在
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UPDATE_SCRIPT="$SCRIPT_DIR/update-package.py"

if [[ ! -f "$UPDATE_SCRIPT" ]]; then
    echo "错误: 未找到脚本 $UPDATE_SCRIPT"
    exit 1
fi

# 运行更新脚本
echo "开始更新软件包..."
echo "仓库: $REPO_URL"
echo "软件包: $PACKAGE"
echo ""

python3 "$UPDATE_SCRIPT" \
    --repo "$REPO_URL" \
    --package "$PACKAGE" \
    $BRANCH_ARG \
    $REQUESTER_ARG \
    $NO_DRAFT_ARG

exit_code=$?

if [[ $exit_code -eq 0 ]]; then
    echo ""
    echo "✅ 更新成功!"
else
    echo ""
    echo "❌ 更新失败 (退出码: $exit_code)"
fi

exit $exit_code
