# Get Source 工具集

本目录包含用于查询 Debian 软件包源码包名称的自动化脚本工具。

## 脚本列表

### 1. query_source_packages.py

基础的源码包查询脚本，用于查询二进制包对应的源码包名称。

#### 功能特性
- 从文本文件读取包列表
- 使用 apt-cache 查询源码包名
- 带缓存机制，提高查询效率
- 输出为 Excel 表格格式

#### 使用方法

```bash
# 准备包列表文件 packages-full-x86_64.txt
# 格式：包名<制表符>版本号

# 运行查询
python3 query_source_packages.py

# 查看结果
ls -la package_source_mapping.xlsx
```

#### 输入文件格式

`packages-full-x86_64.txt` 格式：
```
package1	1.0-1
package2	2.0-1
package3	3.0-1
...
```

#### 输出文件

`package_source_mapping.xlsx` 包含以下列：
- 包名：二进制包名称
- 版本号：包版本
- 源码包名：对应的源码包名称

---

### 2. query_source_packages_merged.py

增强版的源码包查询脚本，支持合并多个数据源。

#### 功能特性
- 支持合并多个包列表文件
- 智能去重和冲突处理
- 更详细的日志输出
- 支持增量更新

#### 使用方法

```bash
# 运行合并查询
python3 query_source_packages_merged.py

# 查看结果
ls -la package_source_mapping_merged.xlsx
```

## 目录结构

```
get-source/
├── query_source_packages.py            # 基础查询脚本
├── query_source_packages_merged.py     # 合并查询脚本
├── packages-full-x86_64.txt           # 包列表输入文件
├── package_source_mapping_merged.xlsx # 查询结果输出
└── README.md                          # 本文档
```

## 环境要求

- Python 3.6+
- openpyxl（用于 Excel 输出）
- apt 工具（apt-cache）

### 安装依赖

```bash
pip3 install openpyxl
```

## 使用方法详解

### 1. 准备包列表

创建 `packages-full-x86_64.txt` 文件，格式为：

```
apt	2.6.1
bash	5.2.15-2+b2
coreutils	9.1-1
...
```

每行包含：包名 + 制表符 + 版本号

### 2. 运行查询

```bash
# 基础查询
python3 query_source_packages.py

# 或合并查询
python3 query_source_packages_merged.py
```

### 3. 查看结果

查询结果会保存为 Excel 文件，可以使用以下工具打开：
- LibreOffice Calc
- Microsoft Excel
- WPS 表格

```bash
# 安装 LibreOffice（如果需要）
sudo apt-get install libreoffice-calc

# 打开结果
localc package_source_mapping.xlsx
```

## 工作原理

1. **读取包列表**：从文本文件读取包名和版本
2. **查询源码包**：使用 `apt-cache show <包名>` 查询包的 Source 字段
3. **缓存结果**：将查询结果缓存，避免重复查询
4. **生成表格**：使用 openpyxl 生成格式化的 Excel 文件
5. **自动调整**：自动调整列宽以适应内容

## 注意事项

1. 需要系统已配置 apt 源
2. 查询速度取决于包的数量和网络状况
3. 缓存数据存储在内存中，每次运行会重新查询
4. 如果包不存在，会标记为 "N/A"

## 常见问题

### Q: 查询速度很慢怎么办？

- 使用 `query_source_packages_merged.py`，它优化了查询逻辑
- 确保网络连接正常
- 使用本地 apt 缓存镜像

### Q: 某些包查询结果为 "N/A"？

可能原因：
1. 包名拼写错误
2. 该包不在配置的 apt 源中
3. apt 缓存过期，运行 `sudo apt-get update`

### Q: 如何批量查询自定义包列表？

```bash
# 创建自定义列表
cat > my_packages.txt << 'EOF'
vim	2:9.0.1378-2
emacs	1:28.2+1-15
nano	7.2-1
EOF

# 修改脚本中的输入文件名
sed -i 's/packages-full-x86_64.txt/my_packages.txt/' query_source_packages.py

# 运行查询
python3 query_source_packages.py
```

### Q: Excel 文件格式有问题？

确保安装了正确版本的 openpyxl：

```bash
pip3 install --upgrade openpyxl
```

## 性能优化建议

1. **使用缓存**：脚本内置缓存机制，重复查询同一包会很快
2. **分批查询**：如果包数量很大（>10000），建议分批处理
3. **使用本地镜像**：配置本地 apt 镜像加速查询
4. **并行查询**：可以修改脚本使用多线程并行查询
