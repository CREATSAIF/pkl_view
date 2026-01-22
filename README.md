# PKL Viewer & Editor

一个功能强大的 Python Pickle (PKL) 文件查看和编辑工具，基于 PyQt5 构建，专为 pandas DataFrame 数据设计。

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 📋 功能特性

### 文件操作
- ✅ 打开和保存 PKL/Pickle 文件
- ✅ 支持 gzip、bz2、xz 等压缩格式
- ✅ 拖拽文件直接打开
- ✅ 最近文件列表
- ✅ 导出为 CSV、Excel、JSON、HTML 格式

### 数据编辑
- ✅ 双击编辑单元格
- ✅ 添加/删除行
- ✅ 添加/删除列
- ✅ 复制/粘贴/剪切
- ✅ 撤销/重做操作
- ✅ 批量数据转换

### 数据查看
- ✅ 分页显示大数据集
- ✅ 列排序（升序/降序）
- ✅ 数据过滤
- ✅ 搜索和查找替换
- ✅ 隐藏/显示列
- ✅ 调整列宽

### 高级功能
- ✅ SQL 查询支持
- ✅ 数据统计信息
- ✅ 列统计分析
- ✅ 数据类型信息
- ✅ 数据验证

## 🖼️ 截图

<!-- 截图占位符 -->
*截图将在后续添加*

## 🚀 安装

### 环境要求
- Python 3.8+
- PyQt5 5.15+
- pandas 1.3+

### 安装步骤

1. 克隆仓库：
```bash
git clone https://github.com/yourusername/pkl_viewer.git
cd pkl_viewer
```

2. 创建虚拟环境（推荐）：
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

## 📖 使用说明

### 🚀 一键启动

**Windows 用户：**
双击 `run.bat` 文件即可启动应用程序。

**Linux/Mac 用户：**
```bash
chmod +x run.sh
./run.sh
```

**或者使用 Python 脚本：**
```bash
python run.py
```

### 命令行启动
```bash
# 方式1：直接运行启动脚本
python run.py

# 方式2：作为模块运行
python -m pkl_viewer.main

# 方式3：打开指定文件
python run.py path/to/your/file.pkl
```

或者：
```bash
cd pkl_viewer
python main.py
```

### 打开文件
- 使用菜单 `文件 → 打开` 或快捷键 `Ctrl+O`
- 直接拖拽 PKL 文件到窗口

### 编辑数据
- **编辑单元格**：双击单元格或按 `F2`
- **添加行**：`数据 → 添加行` 或 `Ctrl+Shift+N`
- **删除行**：选中行后 `数据 → 删除行` 或 `Ctrl+Shift+D`
- **添加列**：`数据 → 添加列` 或 `Ctrl+Shift+C`

### 保存文件
- 保存：`Ctrl+S`
- 另存为：`Ctrl+Shift+S`

## ⌨️ 快捷键

### 文件操作
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+N` | 新建 |
| `Ctrl+O` | 打开 |
| `Ctrl+S` | 保存 |
| `Ctrl+Shift+S` | 另存为 |
| `Ctrl+W` | 关闭 |
| `Ctrl+Q` | 退出 |

### 编辑操作
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+Z` | 撤销 |
| `Ctrl+Y` | 重做 |
| `Ctrl+Shift+Z` | 重做（备用） |
| `Ctrl+X` | 剪切 |
| `Ctrl+C` | 复制 |
| `Ctrl+V` | 粘贴 |
| `Delete` | 删除 |
| `Ctrl+A` | 全选 |
| `Ctrl+F` | 查找 |
| `Ctrl+H` | 查找替换 |

### 数据操作
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+Shift+N` | 添加行 |
| `Ctrl+Shift+D` | 删除行 |
| `Ctrl+Shift+C` | 添加列 |
| `F5` | 刷新 |
| `Ctrl+Shift+F` | 过滤 |

### 导航
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+G` | 跳转到行 |
| `Ctrl+Home` | 跳转到开头 |
| `Ctrl+End` | 跳转到结尾 |
| `Page Up` | 上一页 |
| `Page Down` | 下一页 |
| `F3` | 下一个匹配 |
| `Shift+F3` | 上一个匹配 |

### 视图
| 快捷键 | 功能 |
|--------|------|
| `F11` | 全屏切换 |
| `Ctrl++` | 放大 |
| `Ctrl+-` | 缩小 |
| `Ctrl+0` | 重置缩放 |

### 工具
| 快捷键 | 功能 |
|--------|------|
| `Ctrl+Shift+Q` | SQL 查询 |
| `Ctrl+Shift+B` | 批量操作 |

### 帮助
| 快捷键 | 功能 |
|--------|------|
| `F1` | 帮助 |
| `Ctrl+/` | 快捷键列表 |

## 🏗️ 项目结构

```
pkl_viewer/
├── __init__.py
├── main.py                 # 应用入口
├── core/                   # 核心功能
│   ├── data_manager.py     # 数据管理
│   ├── file_handler.py     # 文件处理
│   ├── export_manager.py   # 导出管理
│   ├── backup_manager.py   # 备份管理
│   └── query_engine.py     # SQL 查询引擎
├── models/                 # 数据模型
│   ├── dataframe_model.py  # DataFrame 表格模型
│   ├── column_info.py      # 列信息
│   ├── filter_condition.py # 过滤条件
│   └── history_record.py   # 历史记录
├── operations/             # 数据操作
│   ├── crud_operations.py  # CRUD 操作
│   ├── filter_operations.py# 过滤操作
│   ├── sort_operations.py  # 排序操作
│   └── batch_operations.py # 批量操作
├── services/               # 服务层
│   ├── search_service.py   # 搜索服务
│   ├── statistics_service.py # 统计服务
│   ├── undo_redo_service.py # 撤销重做服务
│   └── validation_service.py # 验证服务
├── ui/                     # 用户界面
│   ├── main_window.py      # 主窗口
│   ├── views/              # 视图组件
│   │   └── table_view.py   # 表格视图
│   ├── dialogs/            # 对话框
│   │   ├── about_dialog.py
│   │   ├── add_row_dialog.py
│   │   ├── add_column_dialog.py
│   │   ├── edit_cell_dialog.py
│   │   ├── filter_dialog.py
│   │   ├── sort_dialog.py
│   │   ├── export_dialog.py
│   │   ├── statistics_dialog.py
│   │   ├── sql_query_dialog.py
│   │   ├── find_replace_dialog.py
│   │   ├── batch_transform_dialog.py
│   │   └── help_dialog.py
│   ├── widgets/            # 自定义控件
│   │   ├── toolbar.py
│   │   ├── status_bar.py
│   │   ├── pagination_widget.py
│   │   ├── search_widget.py
│   │   └── column_info_widget.py
│   ├── menus/              # 菜单
│   │   └── context_menus.py
│   └── delegates/          # 委托
│       └── cell_delegate.py
└── utils/                  # 工具模块
    ├── constants.py        # 常量定义
    └── shortcuts.py        # 快捷键管理
```

## 🔧 配置

### 支持的文件格式
- `.pkl` - Python Pickle 文件
- `.pickle` - Python Pickle 文件
- `.pkl.gz` - GZIP 压缩的 Pickle 文件
- `.pkl.bz2` - BZ2 压缩的 Pickle 文件
- `.pkl.xz` - XZ 压缩的 Pickle 文件

### 导出格式
- CSV (逗号分隔值)
- Excel (.xlsx)
- JSON
- HTML

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 提交 [Issue](https://github.com/yourusername/pkl_viewer/issues)
- 发送邮件至 your.email@example.com

## 🙏 致谢

- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - GUI 框架
- [pandas](https://pandas.pydata.org/) - 数据处理库
- [pandasql](https://github.com/yhat/pandasql) - SQL 查询支持

---

**PKL Viewer & Editor** - 让 Pickle 文件编辑变得简单！