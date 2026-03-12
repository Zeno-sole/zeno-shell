# GitHub Workflow 工具集

本目录包含用于 GitHub 仓库管理和软件包更新的自动化脚本工具。

## 脚本列表

### 1. update-package.py

Debian 软件包自动更新脚本，使用 gh CLI 工具。

#### 功能特性
- 从指定链接或包名下载 Debian 源码包
- 克隆目标 GitHub 仓库
- 合并更新（保留 debian/deepin 目录）
- 使用 gh CLI 自动创建 Pull Request

#### 使用方法

```bash
# 通过包名更新
python3 update-package.py --repo https://github.com/deepin-community/bash --package bash/unstable

# 通过本地 dsc 文件更新
python3 update-package.py --repo https://github.com/deepin-community/bash --package /path/to/package.dsc
```

#### 环境要求
- Python 3.6+
- 已安装并配置 gh CLI (`gh auth login`)
- 对应仓库的写入权限
- Python 依赖包：`python3-debian`

#### 安装依赖

```bash
sudo apt-get install python3-debian
```

---

### 2. update-package.sh

Shell 版本的软件包更新脚本，功能与 Python 版本类似。

#### 使用方法

```bash
./update-package.sh <仓库URL> <包名/版本>
```

---

### 3. config.example.ini

配置文件模板，包含 GitHub 和 OBS 相关的配置示例。

复制此文件为 `config.ini` 并根据实际情况修改配置。

## 目录结构

```
github-workflow/
├── update-package.py        # 主更新脚本（Python）
├── update-package.sh        # 主更新脚本（Shell）
├── config.example.ini       # 配置文件模板
└── README.md               # 本文档
```

## 注意事项

1. 使用前请确保已安装并认证 gh CLI 工具
2. 确保对目标仓库有写入权限
3. 建议在执行前备份重要数据
4. 合并更新时会保留 debian/deepin 目录的内容

## 常见问题

### Q: 如何安装 gh CLI？

```bash
# Debian/Ubuntu
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
sudo chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update
sudo apt install gh

# 登录
gg auth login
```

### Q: 更新失败怎么办？

1. 检查网络连接
2. 确认 gh CLI 已正确认证
3. 检查目标仓库 URL 是否正确
4. 查看脚本输出的错误信息
