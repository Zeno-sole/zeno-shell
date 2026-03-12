# Repo Getpkg 工具集

本目录包含用于 Debian 仓库包提取和分析的自动化脚本工具。

## 脚本列表

### 1. extract_packages.py

Debian 仓库包提取工具，支持从 Sources 文件提取包信息并按架构分类。

#### 功能特性
- 从 Sources 文件下载和解析
- 支持多种压缩格式（.gz、.xz）
- 按架构分类包列表
- 支持 amd64、arm64、riscv64、loong64、sw64、mips64el 等架构

#### 使用方法

```bash
# 基本用法
python3 extract_packages.py

# 查看帮助
python3 extract_packages.py --help
```

#### 支持的架构

- `amd64`: x86-64 架构
- `arm64`: ARM 64位架构
- `riscv64`: RISC-V 64位架构
- `loong64`: 龙芯 64位架构
- `sw64`: 申威架构
- `mips64el`: MIPS 64位小端架构

#### 通用架构标记

以下标记表示支持所有架构：
- `any`: 任何架构
- `all`: 独立于架构
- `linux-any`: 任何 Linux 架构

---

### 2. get-chagelog-cve/extract_cve.py

从 changelog 文件中提取 CVE 信息的工具。

#### 功能特性
- 解析 Debian changelog 格式
- 提取 CVE 编号和描述
- 生成 CVE 报告

#### 使用方法

```bash
cd get-chagelog-cve
python3 extract_cve.py <changelog文件>
```

## 目录结构

```
repo-getpkg/
├── extract_packages.py           # 主提取脚本
├── packages_by_architecture.csv  # 按架构分类的包列表
├── Sources                       # Sources 文件
├── list                          # 包列表
├── 1.csv、2.csv                  # 临时数据文件
├── test.csv                      # 测试数据
├── back/                         # 备份目录
├── get-chagelog-cve/             # CVE 提取工具
│   ├── extract_cve.py           # CVE 提取脚本
│   ├── changelog                # 示例 changelog
│   └── 1、2、3                  # 数据文件
└── README.md                     # 本文档
```

## 数据源

### Sources 文件

Sources 文件包含 Debian 仓库中所有源码包的详细信息，通常可以从以下地址获取：

```
http://<镜像地址>/dists/<发行版>/<组件>/source/Sources.gz
http://<镜像地址>/dists/<发行版>/<组件>/source/Sources.xz
```

示例：
```
http://deb.debian.org/debian/dists/stable/main/source/Sources.gz
```

## 输出文件

### packages_by_architecture.csv

包含按架构分类的包信息，格式如下：

```csv
Package,Version,Architecture,Binary
package1,1.0-1,amd64,binary1 binary2
package2,2.0-1,arm64,binary3
...
```

## 环境要求

- Python 3.6+
- 标准库：urllib.request、gzip、lzma、re、collections

## 使用方法详解

### 1. 下载 Sources 文件

```bash
# 从 Debian 官方镜像下载
wget http://deb.debian.org/debian/dists/stable/main/source/Sources.gz

# 或从 Deepin 镜像下载
wget https://community-packages.deepin.com/beige/dists/beige/main/source/Sources.gz
```

### 2. 运行提取脚本

```bash
python3 extract_packages.py
```

脚本会：
1. 读取 Sources 文件
2. 解析每个包的架构信息
3. 按架构分类
4. 生成 CSV 输出文件

### 3. 查看结果

```bash
cat packages_by_architecture.csv
```

## 注意事项

1. Sources 文件可能很大（数十 MB），下载需要一定时间
2. 确保有足够的磁盘空间
3. 解析过程可能需要几分钟，取决于包的数量
4. 某些包可能支持多种架构

## 常见问题

### Q: 如何更新 Sources 文件？

```bash
# 删除旧文件
rm Sources Sources.gz

# 重新下载
wget http://deb.debian.org/debian/dists/stable/main/source/Sources.gz

# 重新运行提取脚本
python3 extract_packages.py
```

### Q: 如何添加对新架构的支持？

编辑 `extract_packages.py`，修改 `SUPPORTED_ARCHS` 列表：

```python
SUPPORTED_ARCHS = ['amd64', 'arm64', 'riscv64', 'loong64', 'sw64', 'mips64el', '新架构']
```

### Q: 如何提取特定架构的包？

```bash
# 使用 grep 过滤
python3 extract_packages.py
grep "arm64" packages_by_architecture.csv > arm64_packages.csv
```
