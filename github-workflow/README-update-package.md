# Debian 软件包自动更新脚本 (使用 gh CLI)

独立版本的软件包更新工具，用于从 Debian 上游自动更新 deepin-community 组织的软件包。

## 功能

- 从 Debian apt 仓库或 URL 下载源码包
- 自动克隆目标 GitHub 仓库
- 智能合并（保留 `debian/deepin` 和 `.github` 目录）
- 自动生成详细的 PR 描述
- 使用 **gh CLI** 自动创建 Pull Request

## 要求

- **gh CLI** 已安装并认证
- 有对应仓库的写入权限

## 快速开始

### 1. 安装 gh CLI

```bash
# macOS
brew install gh

# Debian/Ubuntu
type -p curl >/dev/null || sudo apt install curl -y
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg \
&& sudo chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
&& echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null \
&& sudo apt update \
&& sudo apt install gh -y
```

### 2. 认证 gh CLI

```bash
gh auth login
# 按提示选择：
# - GitHub.com
# - HTTPS
# - 通过浏览器登录（推荐）
```

### 3. 安装依赖

```bash
# Debian/Ubuntu
sudo apt-get install -y \
    dctrl-tools \
    devscripts \
    dpkg-dev \
    git \
    python3-debian \
    python3-requests

# Python 依赖
pip3 install python-debian
```

### 4. 使用方法

#### 方法 1: 使用 Python 脚本

```bash
# 从 apt 更新软件包
python3 update-package.py \
    --repo https://github.com/deepin-community/bash \
    --package bash/unstable

# 从 URL 更新软件包
python3 update-package.py \
    --repo https://github.com/deepin-community/bash \
    --package https://ftp.debian.org/debian/pool/main/b/bash/bash_5.2.21-2.dsc

# 指定分支名和请求者
python3 update-package.py \
    --repo https://github.com/deepin-community/nginx \
    --package nginx/unstable \
    --branch topic-nginx-update \
    --requester @username \
    --no-draft
```

#### 方法 2: 使用 Shell 脚本包装器

```bash
chmod +x update-package.sh

./update-package.sh \
    --repo https://github.com/deepin-community/vim \
    --package vim/unstable \
    --branch topic-vim-update
```

### 5. 命令行参数

| 参数 | 必需 | 说明 |
|------|------|------|
| `--repo` | ✅ | GitHub 仓库地址 |
| `--package` | ✅ | 软件包名（如 `bash/unstable`）或 `.dsc` 文件 URL |
| `--branch` | ❌ | 自定义分支名（默认: `auto-update/<version>`） |
| `--requester` | ❌ | 请求者用户名（用于 PR 描述） |
| `--no-draft` | ❌ | 创建非草稿 PR（默认创建草稿 PR） |

## 软件包名格式

- `packagename` - 自动使用 unstable 分支
- `packagename/sid` - 使用 sid (unstable)
- `packagename/unstable` - 使用 unstable
- `packagename/experimental` - 使用 experimental
- `https://.../package.dsc` - 直接从 URL 下载

## PR 描述内容

脚本会自动生成包含以下信息的 PR 描述：

- 新旧版本对比
- 包格式变化警告（native/quilt）
- Deepin 补丁检查
- 软件包列表变更（潜在过渡）
- 64-bit time_t 过渡检测
- Patch 系列差异

## 注意事项

1. **gh CLI 认证**: 必须运行 `gh auth login` 进行认证
2. **权限**: gh CLI 使用的账号必须有对应仓库的写入权限
3. **apt 缓存**: 首次使用建议先运行 `sudo apt-get update`
4. **临时文件**: 脚本会在 `~/.cache/dcbot/` 创建临时目录，退出时自动清理

## 故障排除

### 错误: 未安装 gh CLI
```bash
# 安装 gh CLI
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
sudo chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update
sudo apt install gh

# 认证
gh auth login
```

### 错误: gh CLI 未认证
```bash
gh auth login
# 或者使用 token
gh auth login --with-token < token.txt
```

### 错误: apt-get indextargets 失败
需要安装 `dctrl-tools` 包：
```bash
sudo apt-get install dctrl-tools
```

### 错误: 无法解析仓库 URL
确保使用标准 GitHub URL 格式：
- `https://github.com/owner/repo`
- `https://github.com/owner/repo.git`

## 与 GitHub App 版本的区别

| 特性 | gh CLI 版本 | GitHub App 版本 |
|------|-------------|-----------------|
| 认证方式 | gh auth login | GitHub App + JWT |
| 配置文件 | 不需要 | config.ini + 私钥 |
| 依赖 | gh CLI | PyJWT + requests |
| Token 管理 | gh CLI 自动处理 | 手动缓存管理 |
| 适用场景 | 个人使用 | 自动化/机器人 |

## 许可证

与主项目相同
