# CRP Workflow 工具集

本目录包含用于 CRP (Code Review Platform) 发布和接口管理的自动化脚本工具。

## 脚本列表

### 1. crp_interfaces.py

CRP 接口探索和调用工具，用于发现和测试 CRP 平台的 API 接口。

#### 功能特性
- 自动探索 CRP 应用结构
- 发现和测试 API 端点
- 记录 API 调用历史
- 支持多种 API 类型（图表、文件、论坛等）

#### 使用方法

```bash
python3 crp_interfaces.py
```

#### 主要功能

脚本会自动探索和测试以下类型的 API：
- 基础 API：`/api/list`, `/api/notice`, `/api/activities`
- 图表数据：`/chart`, `/chart/visit`, `/chart/tags`
- 文件管理：`/file/folder`, `/file`
- 论坛功能：`/forum/category`, `/forum/thread`
- 图片管理：`/img/cat`, `/img`
- 菜单系统：`/menus`
- 地理信息：`/geo/province`, `/geo/310000`

---

### 2. crp_publish_analysis.py

CRP 发布分析工具，用于分析发布结果和生成报告。

#### 功能特性
- 分析 CRP 发布结果
- 生成详细的分析报告
- 支持多种输出格式（Markdown、JSON）
- 自动识别发布问题

#### 使用方法

```bash
python3 crp_publish_analysis.py [输入文件] [选项]
```

#### 输出文件

- `crp_publish_analysis.md`: Markdown 格式的分析报告
- `crp_publish_results.json`: JSON 格式的原始数据

---

### 3. crp_rsa_login.py

CRP RSA 登录工具，支持使用 RSA 密钥进行身份认证。

#### 功能特性
- RSA 密钥认证
- 安全登录流程
- 会话管理
- 自动 Token 刷新

#### 使用方法

```bash
python3 crp_rsa_login.py --key <私钥文件路径> [选项]
```

---

### 4. crp_advanced_login.py

CRP 高级登录工具，支持多种认证方式。

#### 功能特性
- 支持多种认证方式
- 双因素认证
- 代理支持
- 高级错误处理

#### 使用方法

```bash
python3 crp_advanced_login.py [选项]
```

## 目录结构

```
crp-workflow/
├── crp_interfaces.py           # CRP 接口探索工具
├── crp_publish_analysis.py     # 发布分析工具
├── crp_rsa_login.py           # RSA 登录工具
├── crp_advanced_login.py      # 高级登录工具
├── crp_login_attempts.json    # 登录尝试记录
├── crp_publish_analysis.md    # 分析报告示例
├── crp_publish_results.json   # 发布结果示例
└── README.md                  # 本文档
```

## 环境要求

- Python 3.6+
- requests 库
- cryptography 库（用于 RSA 登录）

### 安装依赖

```bash
pip3 install requests cryptography
```

## 配置说明

### RSA 密钥配置

使用 `crp_rsa_login.py` 前需要准备 RSA 密钥对：

```bash
# 生成 RSA 密钥对
openssl genrsa -out crp_private_key.pem 2048
openssl rsa -in crp_private_key.pem -pubout -out crp_public_key.pem
```

## 注意事项

1. CRP 平台地址：`https://crp.uniontech.com`
2. RSA 私钥请妥善保管，不要上传到代码仓库
3. 建议在 `config.ini` 或环境变量中配置敏感信息
4. 使用代理时确保网络连接稳定

## 常见问题

### Q: 如何获取 CRP API 文档？

可以使用 `crp_interfaces.py` 脚本自动探索可用接口：

```bash
python3 crp_interfaces.py
```

### Q: 登录失败怎么办？

1. 检查网络连接和代理设置
2. 确认 RSA 密钥是否正确
3. 查看 `crp_login_attempts.json` 中的错误记录
4. 尝试使用 `crp_advanced_login.py` 获取更多调试信息

### Q: 如何生成发布分析报告？

```bash
# 分析发布结果
python3 crp_publish_analysis.py

# 查看生成的报告
cat crp_publish_analysis.md
```
