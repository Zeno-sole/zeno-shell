# OBS Workflow 工具集

本目录包含用于 Open Build Service (OBS) 项目管理和包更新的自动化脚本工具。

## 脚本列表

### 1. update_obs_packages.py

OBS 项目包批量更新脚本，支持从 Excel 文件读取包信息并更新。

#### 功能特性
- 解析 OBS 项目 URL
- 从 Excel 文件读取包信息（SourcePkgName, Commit）
- 批量更新 OBS 项目中的包
- 支持超时控制和错误处理

#### 使用方法

```bash
python3 update_obs_packages.py <obs_project_url> <excel_file>
```

#### Excel 文件格式

Excel 文件需要包含以下列：
- `SourcePkgName`: 源码包名称
- `Commit`: 提交哈希或版本信息

#### 环境要求
- Python 3.6+
- pandas
- obs 客户端工具（osc）

#### 安装依赖

```bash
pip3 install pandas
```

---

### 2. create_crp_issues.py

为 CRP (Code Review Platform) 创建 Issue 的辅助脚本。

#### 功能特性
- 自动创建 CRP Issues
- 支持批量处理
- 与 GitHub/OBS 集成

#### 使用方法

```bash
python3 create_crp_issues.py [选项]
```

详细用法请查看脚本内的帮助信息：

```bash
python3 create_crp_issues.py --help
```

## 目录结构

```
obs-workflow/
├── update_obs_packages.py   # OBS 包更新脚本
├── create_crp_issues.py     # CRP Issue 创建脚本
├── obs-workdir/            # OBS 工作目录
└── README.md               # 本文档
```

## 环境配置

### 配置 OBS 客户端

```bash
# 安装 osc
sudo apt-get install osc

# 配置 OBS
osc -A https://api.opensuse.org ls

# 编辑配置文件
vim ~/.oscrc
```

### 配置文件示例 (~/.oscrc)

```ini
[general]
apiurl = https://api.opensuse.org
[https://api.opensuse.org]
user = your_username
pass = your_password
```

## 注意事项

1. 使用前请确保已配置好 OBS 客户端（osc）
2. 确保有目标项目的写入权限
3. Excel 文件格式必须正确，包含必需的列
4. 建议在批量更新前先在测试环境验证

## 常见问题

### Q: 如何获取 OBS 项目 URL？

OBS 项目 URL 格式通常为：
```
https://build.opensuse.org/project/show/<项目名称>
```

### Q: Excel 文件需要包含哪些列？

必需列：
- `SourcePkgName`: 源码包名称
- `Commit`: 版本或提交信息

可选列：
- `Version`: 版本号
- `Status`: 状态信息

### Q: 更新过程中断怎么办？

脚本会输出详细的日志信息，可以根据日志判断哪些包已成功更新，然后：
1. 修复问题
2. 从断点继续更新（手动跳过已更新的包）
3. 或者重新运行脚本（幂等操作）
