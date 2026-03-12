# Zeno Shell 工具集

本仓库包含多个用于 Debian 包管理、GitHub/OBS 工作流自动化以及源码查询的脚本工具集。

## 目录结构

```
zeno-shell/
├── github-workflow/     # GitHub 工作流自动化工具
├── obs-workflow/        # OBS (Open Build Service) 工作流工具
├── crp-workflow/        # CRP (Code Review Platform) 发布工具
├── repo-getpkg/         # Debian 仓库包提取和分析工具
├── get-source/          # 源码包查询工具
└── README.md           # 本文档
```

## 子目录说明

### github-workflow

GitHub 仓库管理和软件包更新的自动化脚本。

**主要脚本：**
- `update-package.py` - Debian 软件包自动更新脚本（使用 gh CLI）
- `update-package.sh` - Shell 版本的更新脚本
- `config.example.ini` - 配置文件模板

**快速开始：**
```bash
cd github-workflow
python3 update-package.py --repo https://github.com/deepin-community/bash --package bash/unstable
```

详细说明请查看 [github-workflow/README.md](github-workflow/README.md)

---

### obs-workflow

Open Build Service (OBS) 项目管理和包更新的自动化脚本。

**主要脚本：**
- `update_obs_packages.py` - OBS 项目包批量更新脚本
- `create_crp_issues.py` - CRP Issue 创建辅助脚本

**快速开始：**
```bash
cd obs-workflow
python3 update_obs_packages.py <obs_project_url> <excel_file>
```

详细说明请查看 [obs-workflow/README.md](obs-workflow/README.md)

---

### crp-workflow

CRP (Code Review Platform) 发布和接口管理的自动化脚本。

**主要脚本：**
- `crp_interfaces.py` - CRP 接口探索和调用工具
- `crp_publish_analysis.py` - 发布分析和报告生成工具
- `crp_rsa_login.py` - RSA 密钥登录工具
- `crp_advanced_login.py` - 高级登录工具（支持多种认证方式）

**快速开始：**
```bash
cd crp-workflow
python3 crp_interfaces.py
```

详细说明请查看 [crp-workflow/README.md](crp-workflow/README.md)

---

### repo-getpkg

Debian 仓库包提取和分析工具。

**主要脚本：**
- `extract_packages.py` - 从 Sources 文件提取包信息并按架构分类
- `get-chagelog-cve/extract_cve.py` - 从 changelog 提取 CVE 信息

**快速开始：**
```bash
cd repo-getpkg
python3 extract_packages.py
```

详细说明请查看 [repo-getpkg/README.md](repo-getpkg/README.md)

---

### get-source

查询 Debian 软件包源码包名称的工具。

**主要脚本：**
- `query_source_packages.py` - 基础源码包查询脚本
- `query_source_packages_merged.py` - 增强版合并查询脚本

**快速开始：**
```bash
cd get-source
python3 query_source_packages.py
```

详细说明请查看 [get-source/README.md](get-source/README.md)

## 环境要求

### 基础环境

- Python 3.6+
- Bash
- Git

### Python 依赖

根据不同脚本的需求，可能需要安装以下 Python 包：

```bash
# 通用依赖
pip3 install pandas openpyxl requests

# github-workflow
sudo apt-get install python3-debian

# obs-workflow
pip3 install pandas

# crp-workflow
pip3 install requests cryptography

# repo-getpkg
# 仅使用标准库，无需额外安装

# get-source
pip3 install openpyxl
```

### 外部工具

部分脚本需要以下外部工具：

- **gh CLI** - GitHub 命令行工具（github-workflow）
- **osc** - OBS 客户端工具（obs-workflow）
- **apt-cache** - APT 包管理工具（get-source）

安装方法：

```bash
# 安装 gh CLI
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
sudo chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update
sudo apt install gh

# 安装 osc
sudo apt-get install osc

# apt-cache 通常已预装在 Debian/Ubuntu 系统中
```

## 快速入门

### 1. 克隆仓库

```bash
git clone https://github.com/Zeno-sole/zeno-shell.git
cd zeno-shell
```

### 2. 选择工具

根据需求选择对应的子目录：

- **更新 GitHub 上的 Debian 包** → `github-workflow/`
- **管理 OBS 项目** → `obs-workflow/`
- **使用 CRP 平台** → `crp-workflow/`
- **分析 Debian 仓库** → `repo-getpkg/`
- **查询源码包信息** → `get-source/`

### 3. 阅读文档

每个子目录都有详细的 README.md 文件，包含：
- 功能说明
- 使用方法
- 配置指南
- 常见问题

### 4. 配置环境

根据所选工具的要求，安装必要的依赖和配置。

### 5. 运行脚本

按照各目录 README.md 中的说明运行脚本。

## 使用示例

### 示例 1：更新 GitHub 上的 Debian 包

```bash
cd github-workflow

# 配置 gh CLI（首次使用）
gg auth login

# 更新 bash 包
python3 update-package.py \
  --repo https://github.com/deepin-community/bash \
  --package bash/unstable
```

### 示例 2：批量更新 OBS 项目

```bash
cd obs-workflow

# 准备 Excel 文件（包含 SourcePkgName 和 Commit 列）
# 然后运行
python3 update_obs_packages.py \
  "https://build.opensuse.org/project/show/home:username:project" \
  packages.xlsx
```

### 示例 3：分析 Debian 仓库

```bash
cd repo-getpkg

# 下载 Sources 文件（可选）
wget https://community-packages.deepin.com/beige/dists/beige/main/source/Sources.gz

# 提取包信息
python3 extract_packages.py

# 查看结果
cat packages_by_architecture.csv
```

### 示例 4：查询源码包

```bash
cd get-source

# 准备包列表文件
vim packages-full-x86_64.txt

# 运行查询
python3 query_source_packages.py

# 查看 Excel 结果
libreoffice package_source_mapping.xlsx
```

## 注意事项

1. **权限要求**：部分脚本需要特定权限（如 GitHub 仓库写入权限、OBS 项目权限）
2. **网络连接**：大部分脚本需要网络连接以下载数据或与 API 交互
3. **配置文件**：某些脚本需要配置文件（复制 `config.example.ini` 为 `config.ini`）
4. **敏感信息**：请勿将包含密码或密钥的配置文件提交到代码仓库

## 贡献指南

欢迎提交 Issue 和 Pull Request！

### 提交 Issue

- 描述清楚问题或需求
- 提供复现步骤（如果是 Bug）
- 注明使用的脚本版本和环境

### 提交代码

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 打开 Pull Request

## 许可证

本项目的脚本遵循 MIT 许可证。详见各脚本文件头部的许可证声明。

## 作者

**Zeno-sole** - 维护者

## 致谢

感谢以下项目和工具的支持：
- [Debian](https://www.debian.org/)
- [GitHub CLI](https://cli.github.com/)
- [Open Build Service](https://openbuildservice.org/)
- [Deepin](https://www.deepin.org/)

## 联系方式

如有问题或建议，请通过以下方式联系：

- GitHub Issues: https://github.com/Zeno-sole/zeno-shell/issues
- Email: [您的邮箱]

---

**提示**：建议在使用前先阅读各子目录的 README.md 文件，了解详细的使用方法和注意事项。
