# PKL文件查看器和编辑器 - 架构设计文档

## 1. 项目概述

PKL Viewer & Editor 是一个基于Python的桌面应用程序，用于查看和编辑Pickle（.pkl）文件中存储的pandas DataFrame数据。该应用程序提供完整的数据库管理功能，包括CRUD操作、分页、搜索过滤、排序、导出、数据可视化和SQL查询接口。

### 1.1 技术栈

| 组件 | 技术选型 | 说明 |
|------|----------|------|
| GUI框架 | PyQt5 | 成熟的跨平台GUI框架，提供丰富的控件和良好的性能 |
| 数据处理 | pandas | Python数据分析的标准库，原生支持DataFrame |
| SQL查询 | pandasql / sqlalchemy | 支持对DataFrame执行SQL查询 |
| 导出Excel | openpyxl | Excel文件读写支持 |
| 数据验证 | pydantic | 数据模型验证 |
| 配置管理 | PyYAML | 配置文件管理 |

---

## 2. 项目目录结构

```
pkl_view/
├── main.py                     # 应用程序入口
├── requirements.txt            # 依赖列表
├── config/
│   ├── __init__.py
│   ├── settings.py             # 全局配置
│   └── default_config.yaml     # 默认配置文件
├── src/
│   ├── __init__.py
│   ├── app.py                  # 应用程序主类
│   ├── core/                   # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── data_manager.py     # 数据管理器
│   │   ├── file_handler.py     # 文件操作处理
│   │   ├── query_engine.py     # SQL查询引擎
│   │   ├── export_manager.py   # 导出管理器
│   │   └── backup_manager.py   # 备份管理器
│   ├── models/                 # 数据模型
│   │   ├── __init__.py
│   │   ├── dataframe_model.py  # DataFrame表格模型
│   │   ├── filter_model.py     # 过滤条件模型
│   │   ├── column_model.py     # 列信息模型
│   │   └── history_model.py    # 操作历史模型
│   ├── operations/             # 数据操作
│   │   ├── __init__.py
│   │   ├── crud_operations.py  # CRUD操作
│   │   ├── batch_operations.py # 批量操作
│   │   ├── sort_operations.py  # 排序操作
│   │   ├── filter_operations.py# 过滤操作
│   │   └── transform_operations.py # 数据转换
│   ├── services/               # 服务层
│   │   ├── __init__.py
│   │   ├── undo_redo_service.py    # 撤销/重做服务
│   │   ├── validation_service.py   # 数据验证服务
│   │   ├── statistics_service.py   # 统计服务
│   │   └── search_service.py       # 搜索服务
│   ├── ui/                     # 用户界面
│   │   ├── __init__.py
│   │   ├── main_window.py      # 主窗口
│   │   ├── widgets/            # 自定义控件
│   │   │   ├── __init__.py
│   │   │   ├── data_grid.py    # 数据网格控件
│   │   │   ├── pagination_bar.py   # 分页控件
│   │   │   ├── filter_panel.py     # 过滤面板
│   │   │   ├── search_bar.py       # 搜索栏
│   │   │   ├── column_header.py    # 列头控件
│   │   │   ├── status_bar.py       # 状态栏
│   │   │   ├── toolbar.py          # 工具栏
│   │   │   └── sql_editor.py       # SQL编辑器
│   │   ├── dialogs/            # 对话框
│   │   │   ├── __init__.py
│   │   │   ├── export_dialog.py    # 导出对话框
│   │   │   ├── add_row_dialog.py   # 添加行对话框
│   │   │   ├── add_column_dialog.py# 添加列对话框
│   │   │   ├── filter_dialog.py    # 过滤条件对话框
│   │   │   ├── find_replace_dialog.py  # 查找替换对话框
│   │   │   ├── statistics_dialog.py    # 统计信息对话框
│   │   │   └── settings_dialog.py      # 设置对话框
│   │   ├── views/              # 视图
│   │   │   ├── __init__.py
│   │   │   ├── table_view.py       # 表格视图
│   │   │   └── statistics_view.py  # 统计视图
│   │   └── styles/             # 样式
│   │       ├── __init__.py
│   │       └── theme.qss       # Qt样式表
│   └── utils/                  # 工具类
│       ├── __init__.py
│       ├── constants.py        # 常量定义
│       ├── helpers.py          # 辅助函数
│       ├── validators.py       # 验证器
│       ├── formatters.py       # 格式化工具
│       └── shortcuts.py        # 快捷键管理
├── tests/                      # 测试
│   ├── __init__.py
│   ├── test_core/
│   ├── test_operations/
│   ├── test_services/
│   └── test_ui/
├── resources/                  # 资源文件
│   ├── icons/                  # 图标
│   └── translations/           # 国际化
└── docs/                       # 文档
    ├── architecture.md         # 架构文档
    └── user_guide.md           # 用户指南
```

---

## 3. 模块划分和职责

### 3.1 核心层 (core/)

| 模块 | 职责 |
|------|------|
| `data_manager.py` | 管理DataFrame的生命周期，协调数据操作，维护数据状态 |
| `file_handler.py` | 处理PKL文件的读取和保存，支持压缩选项 |
| `query_engine.py` | 执行SQL查询，将SQL转换为pandas操作 |
| `export_manager.py` | 处理数据导出到各种格式（CSV、Excel、JSON、SQL、HTML、PKL） |
| `backup_manager.py` | 管理自动备份和手动备份，备份恢复功能 |

### 3.2 模型层 (models/)

| 模块 | 职责 |
|------|------|
| `dataframe_model.py` | Qt表格模型，桥接pandas DataFrame和Qt视图 |
| `filter_model.py` | 过滤条件的数据模型，支持序列化和反序列化 |
| `column_model.py` | 列元数据模型，包含数据类型、宽度、可见性等 |
| `history_model.py` | 操作历史记录模型，支持撤销/重做 |

### 3.3 操作层 (operations/)

| 模块 | 职责 |
|------|------|
| `crud_operations.py` | 实现行/列的增删改查操作 |
| `batch_operations.py` | 批量操作，如查找替换、批量修改 |
| `sort_operations.py` | 单列/多列排序逻辑 |
| `filter_operations.py` | 过滤条件的应用和组合 |
| `transform_operations.py` | 数据类型转换、格式转换 |

### 3.4 服务层 (services/)

| 模块 | 职责 |
|------|------|
| `undo_redo_service.py` | 命令模式实现的撤销/重做功能 |
| `validation_service.py` | 数据验证，类型检查，约束验证 |
| `statistics_service.py` | 计算列统计、内存使用、空值分析 |
| `search_service.py` | 多列搜索、正则表达式匹配 |

### 3.5 UI层 (ui/)

| 模块 | 职责 |
|------|------|
| `main_window.py` | 主窗口，协调各个UI组件 |
| `widgets/` | 可复用的自定义控件 |
| `dialogs/` | 各种功能对话框 |
| `views/` | 数据展示视图 |

---

## 4. 类设计和关系

### 4.1 核心类图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Application Layer                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐                                                        │
│  │   PKLViewerApp  │ ─────────────────────────────────────────────────────┐ │
│  │   [Singleton]   │                                                      │ │
│  └────────┬────────┘                                                      │ │
│           │ creates                                                       │ │
│           ▼                                                               │ │
│  ┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐    │ │
│  │   MainWindow    │───▶│   DataManager    │◀───│  UndoRedoService  │    │ │
│  │                 │    │   [Singleton]    │    │                   │    │ │
│  └────────┬────────┘    └────────┬─────────┘    └───────────────────┘    │ │
│           │                      │                                        │ │
└───────────┼──────────────────────┼────────────────────────────────────────┘ │
            │                      │                                          │
┌───────────┼──────────────────────┼──────────────────────────────────────────┤
│           │    UI Components     │         Core Components                  │
├───────────┼──────────────────────┼──────────────────────────────────────────┤
│           │                      │                                          │
│  ┌────────▼────────┐    ┌────────▼─────────┐                               │
│  │    DataGrid     │    │   FileHandler    │                               │
│  │                 │    │                  │                               │
│  └────────┬────────┘    └──────────────────┘                               │
│           │                      │                                          │
│  ┌────────▼────────┐    ┌────────▼─────────┐    ┌───────────────────┐      │
│  │ DataFrameModel  │───▶│  QueryEngine     │    │  ExportManager    │      │
│  │ [QAbstractTable │    │                  │    │                   │      │
│  │     Model]      │    └──────────────────┘    └───────────────────┘      │
│  └─────────────────┘                                                        │
│                                                                             │
│  ┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐      │
│  │  PaginationBar  │    │  FilterPanel     │    │  SearchBar        │      │
│  │                 │    │                  │    │                   │      │
│  └─────────────────┘    └──────────────────┘    └───────────────────┘      │
│                                                                             │
│  ┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐      │
│  │    Toolbar      │    │   StatusBar      │    │   SQLEditor       │      │
│  │                 │    │                  │    │                   │      │
│  └─────────────────┘    └──────────────────┘    └───────────────────┘      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                              Operations Layer                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐      │
│  │ CRUDOperations  │    │ BatchOperations  │    │  SortOperations   │      │
│  │                 │    │                  │    │                   │      │
│  └─────────────────┘    └──────────────────┘    └───────────────────┘      │
│                                                                             │
│  ┌─────────────────┐    ┌──────────────────┐                               │
│  │FilterOperations │    │TransformOps      │                               │
│  │                 │    │                  │                               │
│  └─────────────────┘    └──────────────────┘                               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                              Services Layer                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐      │
│  │ValidationService│    │StatisticsService │    │  SearchService    │      │
│  │                 │    │                  │    │                   │      │
│  └─────────────────┘    └──────────────────┘    └───────────────────┘      │
│                                                                             │
│  ┌─────────────────┐                                                        │
│  │  BackupManager  │                                                        │
│  │                 │                                                        │
│  └─────────────────┘                                                        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 核心类详细设计

#### 4.2.1 DataManager（数据管理器）

```python
class DataManager:
    """
    核心数据管理器，负责DataFrame的生命周期管理
    采用单例模式，确保全局数据一致性
    """
    
    # 属性
    - _instance: DataManager           # 单例实例
    - _dataframe: pd.DataFrame         # 原始数据
    - _filtered_df: pd.DataFrame       # 过滤后的数据
    - _current_page: int               # 当前页码
    - _page_size: int                  # 每页行数
    - _sort_columns: List[SortColumn]  # 排序列
    - _filters: List[FilterCondition]  # 过滤条件
    - _file_path: str                  # 当前文件路径
    - _is_modified: bool               # 是否已修改
    
    # 信号
    + data_changed: Signal             # 数据变更信号
    + page_changed: Signal             # 页面变更信号
    + filter_changed: Signal           # 过滤变更信号
    + file_loaded: Signal              # 文件加载信号
    
    # 方法
    + load_file(path: str) -> bool
    + save_file(path: str, compress: bool) -> bool
    + get_page_data() -> pd.DataFrame
    + get_total_rows() -> int
    + get_total_pages() -> int
    + apply_filters(filters: List[FilterCondition])
    + apply_sort(columns: List[SortColumn])
    + set_page(page: int)
    + set_page_size(size: int)
```

#### 4.2.2 DataFrameModel（Qt表格模型）

```python
class DataFrameModel(QAbstractTableModel):
    """
    Qt表格模型，桥接pandas DataFrame和QTableView
    实现数据的展示和编辑功能
    """
    
    # 属性
    - _data_manager: DataManager
    - _editable_columns: Set[int]
    - _column_widths: Dict[int, int]
    
    # Qt模型方法
    + rowCount(parent: QModelIndex) -> int
    + columnCount(parent: QModelIndex) -> int
    + data(index: QModelIndex, role: int) -> Any
    + setData(index: QModelIndex, value: Any, role: int) -> bool
    + headerData(section: int, orientation: Qt.Orientation, role: int) -> Any
    + flags(index: QModelIndex) -> Qt.ItemFlags
    
    # 自定义方法
    + get_column_type(column: int) -> str
    + get_cell_value(row: int, column: int) -> Any
    + set_cell_value(row: int, column: int, value: Any) -> bool
```

#### 4.2.3 UndoRedoService（撤销/重做服务）

```python
class UndoRedoService:
    """
    基于命令模式的撤销/重做服务
    记录所有数据操作，支持多级撤销/重做
    """
    
    # 属性
    - _undo_stack: List[Command]       # 撤销栈
    - _redo_stack: List[Command]       # 重做栈
    - _max_history: int                # 最大历史记录数
    
    # 信号
    + can_undo_changed: Signal
    + can_redo_changed: Signal
    
    # 方法
    + execute(command: Command)
    + undo() -> bool
    + redo() -> bool
    + can_undo() -> bool
    + can_redo() -> bool
    + clear_history()
```

#### 4.2.4 Command（命令模式）

```python
class Command(ABC):
    """命令基类"""
    + execute() -> bool
    + undo() -> bool
    + redo() -> bool
    + get_description() -> str

class EditCellCommand(Command):
    """编辑单元格命令"""
    - row: int
    - column: int
    - old_value: Any
    - new_value: Any
    
class AddRowCommand(Command):
    """添加行命令"""
    - row_data: Dict[str, Any]
    - inserted_index: int
    
class DeleteRowsCommand(Command):
    """删除行命令"""
    - indices: List[int]
    - deleted_data: pd.DataFrame
    
class AddColumnCommand(Command):
    """添加列命令"""
    - column_name: str
    - dtype: str
    - default_value: Any
    
class BatchEditCommand(Command):
    """批量编辑命令"""
    - changes: List[CellChange]
```

#### 4.2.5 FilterCondition（过滤条件模型）

```python
class FilterOperator(Enum):
    """过滤操作符"""
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    GREATER_EQUAL = "greater_equal"
    LESS_EQUAL = "less_equal"
    BETWEEN = "between"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    REGEX = "regex"

class FilterLogic(Enum):
    """过滤逻辑"""
    AND = "and"
    OR = "or"

class FilterCondition:
    """单个过滤条件"""
    - column: str
    - operator: FilterOperator
    - value: Any
    - value2: Any  # 用于BETWEEN操作
    
class FilterGroup:
    """过滤条件组"""
    - conditions: List[FilterCondition]
    - logic: FilterLogic
    - groups: List[FilterGroup]  # 支持嵌套
```

---

## 5. 数据流设计

### 5.1 整体数据流

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              Data Flow Diagram                                │
└──────────────────────────────────────────────────────────────────────────────┘

                                    ┌─────────────┐
                                    │  PKL File   │
                                    └──────┬──────┘
                                           │
                                           ▼
                              ┌────────────────────────┐
                              │     FileHandler        │
                              │  - load_pickle         │
                              │  - save_pickle         │
                              └───────────┬────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DataManager                                     │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐         │
│  │ Original Data   │───▶│ Filtered Data   │───▶│  Paged Data     │         │
│  │ [pd.DataFrame]  │    │ [pd.DataFrame]  │    │ [pd.DataFrame]  │         │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘         │
│         ▲                       ▲                      │                    │
│         │                       │                      │                    │
│  ┌──────┴──────┐         ┌──────┴──────┐              │                    │
│  │   CRUD      │         │   Filter    │              │                    │
│  │ Operations  │         │ Operations  │              │                    │
│  └─────────────┘         └─────────────┘              │                    │
└───────────────────────────────────────────────────────┼────────────────────┘
                                                        │
                                                        ▼
                              ┌────────────────────────────────────────┐
                              │          DataFrameModel                 │
                              │  [QAbstractTableModel]                  │
                              │  - Provides data to Qt views            │
                              │  - Handles edit requests                │
                              └───────────────────┬────────────────────┘
                                                  │
                                                  ▼
                              ┌────────────────────────────────────────┐
                              │            DataGrid                     │
                              │  [QTableView]                           │
                              │  - Displays data                        │
                              │  - User interactions                    │
                              └────────────────────────────────────────┘
```

### 5.2 编辑操作数据流

```
User Edit Action
       │
       ▼
┌──────────────────┐
│   DataGrid       │
│ [QTableView]     │
└────────┬─────────┘
         │ setData
         ▼
┌──────────────────┐
│ DataFrameModel   │
│                  │
└────────┬─────────┘
         │ create command
         ▼
┌──────────────────┐     ┌──────────────────┐
│ UndoRedoService  │────▶│  EditCellCommand │
│                  │     │                  │
└────────┬─────────┘     └────────┬─────────┘
         │                        │ execute
         │                        ▼
         │               ┌──────────────────┐
         │               │  DataManager     │
         │               │  - Update cell   │
         │               │  - Emit signal   │
         │               └────────┬─────────┘
         │                        │
         │                        ▼
         │               ┌──────────────────┐
         │               │ ValidationService│
         │               │ - Validate data  │
         │               └────────┬─────────┘
         │                        │
         ▼                        ▼
┌──────────────────┐     ┌──────────────────┐
│  Update UI       │◀────│  data_changed    │
│  - Refresh view  │     │  Signal          │
│  - Update status │     │                  │
└──────────────────┘     └──────────────────┘
```

### 5.3 过滤和搜索数据流

```
User Filter/Search Action
         │
         ▼
┌──────────────────┐
│  FilterPanel /   │
│  SearchBar       │
└────────┬─────────┘
         │ emit filter conditions
         ▼
┌──────────────────┐
│  SearchService   │
│  - Parse regex   │
│  - Build query   │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ FilterOperations │
│ - Apply filters  │
│ - Combine logic  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  DataManager     │
│ - _filtered_df   │
│ - Reset page     │
└────────┬─────────┘
         │ filter_changed signal
         ▼
┌──────────────────┐
│  Update UI       │
│ - Refresh grid   │
│ - Update count   │
│ - Reset page     │
└──────────────────┘
```

### 5.4 导出数据流

```
User Export Action
         │
         ▼
┌──────────────────┐
│  ExportDialog    │
│ - Select format  │
│ - Set options    │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  ExportManager   │
│                  │
└────────┬─────────┘
         │
         ├──────────────┬──────────────┬──────────────┐
         ▼              ▼              ▼              ▼
┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
│ CSV Export │  │Excel Export│  │JSON Export │  │ SQL Export │
│            │  │ [openpyxl] │  │            │  │            │
└────────────┘  └────────────┘  └────────────┘  └────────────┘
         │              │              │              │
         └──────────────┴──────────────┴──────────────┘
                                │
                                ▼
                       ┌────────────────┐
                       │  Output File   │
                       └────────────────┘
```

---

## 6. 关键接口定义

### 6.1 数据管理接口

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import pandas as pd

class IDataManager(ABC):
    """数据管理器接口"""
    
    @abstractmethod
    def load_file(self, path: str) -> bool:
        """加载PKL文件"""
        pass
    
    @abstractmethod
    def save_file(self, path: str, compress: bool = False) -> bool:
        """保存PKL文件"""
        pass
    
    @abstractmethod
    def get_dataframe(self) -> pd.DataFrame:
        """获取完整DataFrame"""
        pass
    
    @abstractmethod
    def get_page_data(self) -> pd.DataFrame:
        """获取当前页数据"""
        pass
    
    @abstractmethod
    def get_row(self, index: int) -> pd.Series:
        """获取指定行"""
        pass
    
    @abstractmethod
    def get_cell(self, row: int, column: int) -> Any:
        """获取指定单元格"""
        pass
    
    @abstractmethod
    def set_cell(self, row: int, column: int, value: Any) -> bool:
        """设置指定单元格"""
        pass
    
    @abstractmethod
    def add_row(self, data: Dict[str, Any]) -> int:
        """添加新行，返回新行索引"""
        pass
    
    @abstractmethod
    def delete_rows(self, indices: List[int]) -> bool:
        """删除指定行"""
        pass
    
    @abstractmethod
    def add_column(self, name: str, dtype: str, default_value: Any = None) -> bool:
        """添加新列"""
        pass
    
    @abstractmethod
    def delete_column(self, name: str) -> bool:
        """删除指定列"""
        pass
```

### 6.2 文件处理接口

```python
class IFileHandler(ABC):
    """文件处理接口"""
    
    @abstractmethod
    def load(self, path: str) -> pd.DataFrame:
        """加载文件"""
        pass
    
    @abstractmethod
    def save(self, df: pd.DataFrame, path: str, compress: bool = False) -> bool:
        """保存文件"""
        pass
    
    @abstractmethod
    def get_file_info(self, path: str) -> Dict[str, Any]:
        """获取文件信息"""
        pass
```

### 6.3 导出管理接口

```python
class IExportManager(ABC):
    """导出管理器接口"""
    
    @abstractmethod
    def export_csv(self, df: pd.DataFrame, path: str, options: Dict) -> bool:
        """导出为CSV"""
        pass
    
    @abstractmethod
    def export_excel(self, df: pd.DataFrame, path: str, options: Dict) -> bool:
        """导出为Excel"""
        pass
    
    @abstractmethod
    def export_json(self, df: pd.DataFrame, path: str, options: Dict) -> bool:
        """导出为JSON"""
        pass
    
    @abstractmethod
    def export_sql(self, df: pd.DataFrame, path: str, table_name: str) -> bool:
        """导出为SQL INSERT语句"""
        pass
    
    @abstractmethod
    def export_html(self, df: pd.DataFrame, path: str, options: Dict) -> bool:
        """导出为HTML表格"""
        pass
    
    @abstractmethod
    def export_pkl(self, df: pd.DataFrame, path: str, compress: bool) -> bool:
        """导出为PKL文件"""
        pass
```

### 6.4 查询引擎接口

```python
class IQueryEngine(ABC):
    """SQL查询引擎接口"""
    
    @abstractmethod
    def execute(self, sql: str, df: pd.DataFrame) -> pd.DataFrame:
        """执行SQL查询"""
        pass
    
    @abstractmethod
    def validate_sql(self, sql: str) -> Tuple[bool, str]:
        """验证SQL语法，返回(是否有效, 错误信息)"""
        pass
    
    @abstractmethod
    def get_table_schema(self, df: pd.DataFrame) -> str:
        """获取DataFrame的表结构描述"""
        pass
```

### 6.5 撤销/重做服务接口

```python
class IUndoRedoService(ABC):
    """撤销/重做服务接口"""
    
    @abstractmethod
    def execute(self, command: 'ICommand') -> bool:
        """执行命令"""
        pass
    
    @abstractmethod
    def undo(self) -> bool:
        """撤销上一个操作"""
        pass
    
    @abstractmethod
    def redo(self) -> bool:
        """重做上一个撤销的操作"""
        pass
    
    @abstractmethod
    def can_undo(self) -> bool:
        """是否可以撤销"""
        pass
    
    @abstractmethod
    def can_redo(self) -> bool:
        """是否可以重做"""
        pass
    
    @abstractmethod
    def clear_history(self) -> None:
        """清空历史记录"""
        pass
    
    @abstractmethod
    def get_undo_description(self) -> Optional[str]:
        """获取撤销操作描述"""
        pass
    
    @abstractmethod
    def get_redo_description(self) -> Optional[str]:
        """获取重做操作描述"""
        pass


class ICommand(ABC):
    """命令接口"""
    
    @abstractmethod
    def execute(self) -> bool:
        """执行命令"""
        pass
    
    @abstractmethod
    def undo(self) -> bool:
        """撤销命令"""
        pass
    
    @abstractmethod
    def redo(self) -> bool:
        """重做命令"""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """获取命令描述"""
        pass
```

### 6.6 验证服务接口

```python
class IValidationService(ABC):
    """数据验证服务接口"""
    
    @abstractmethod
    def validate_cell(self, value: Any, dtype: str) -> Tuple[bool, str]:
        """验证单元格值，返回(是否有效, 错误信息)"""
        pass
    
    @abstractmethod
    def validate_row(self, row: Dict[str, Any], schema: Dict) -> Tuple[bool, List[str]]:
        """验证整行数据"""
        pass
    
    @abstractmethod
    def validate_dataframe(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """验证整个DataFrame"""
        pass
    
    @abstractmethod
    def convert_value(self, value: Any, target_dtype: str) -> Tuple[Any, bool]:
        """尝试转换值到目标类型，返回(转换后的值, 是否成功)"""
        pass
```

### 6.7 统计服务接口

```python
class IStatisticsService(ABC):
    """统计服务接口"""
    
    @abstractmethod
    def get_column_statistics(self, df: pd.DataFrame, column: str) -> Dict[str, Any]:
        """获取列统计信息"""
        pass
    
    @abstractmethod
    def get_dataframe_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """获取DataFrame整体信息"""
        pass
    
    @abstractmethod
    def get_memory_usage(self, df: pd.DataFrame) -> Dict[str, int]:
        """获取内存使用情况"""
        pass
    
    @abstractmethod
    def get_null_counts(self, df: pd.DataFrame) -> Dict[str, int]:
        """获取各列空值计数"""
        pass
    
    @abstractmethod
    def get_dtype_info(self, df: pd.DataFrame) -> Dict[str, str]:
        """获取各列数据类型"""
        pass
```

### 6.8 搜索服务接口

```python
class ISearchService(ABC):
    """搜索服务接口"""
    
    @abstractmethod
    def search(self, df: pd.DataFrame, query: str, columns: List[str] = None) -> pd.DataFrame:
        """在指定列中搜索"""
        pass
    
    @abstractmethod
    def search_regex(self, df: pd.DataFrame, pattern: str, columns: List[str] = None) -> pd.DataFrame:
        """使用正则表达式搜索"""
        pass
    
    @abstractmethod
    def find_and_replace(self, df: pd.DataFrame, find: str, replace: str,
                         columns: List[str] = None, use_regex: bool = False) -> Tuple[pd.DataFrame, int]:
        """查找替换，返回(修改后的DataFrame, 替换次数)"""
        pass
```

---

## 7. 技术选型说明

### 7.1 GUI框架：PyQt5

**选择理由：**
- **成熟稳定**：PyQt5是Qt框架的Python绑定，经过多年发展，非常稳定
- **丰富的控件**：提供QTableView、QTreeView等适合数据展示的控件
- **Model/View架构**：原生支持MVC模式，便于数据和视图分离
- **跨平台**：支持Windows、macOS、Linux
- **性能优秀**：C++底层实现，性能优于纯Python GUI框架
- **文档完善**：有大量文档和社区支持

**替代方案对比：**
| 框架 | 优点 | 缺点 |
|------|------|------|
| Tkinter | 内置、轻量 | 控件简陋、不适合复杂表格 |
| wxPython | 原生外观 | 表格控件功能有限 |
| PySide6 | LGPL许可 | 与PyQt5类似，社区较小 |
| Kivy | 触屏支持好 | 不适合桌面数据应用 |

### 7.2 数据处理：pandas

**选择理由：**
- **DataFrame原生支持**：PKL文件通常存储pandas DataFrame
- **强大的数据操作**：过滤、排序、聚合等操作一行代码完成
- **SQL兼容**：通过pandasql可以执行SQL查询
- **多格式导出**：原生支持CSV、Excel、JSON等格式导出
- **内存效率**：支持分块读取大文件

### 7.3 SQL查询：pandasql

**选择理由：**
- **语法简单**：使用标准SQL语法查询DataFrame
- **无需数据库**：内存中直接执行，无需外部数据库
- **学习成本低**：用户熟悉SQL即可使用

**使用示例：**
```python
from pandasql import sqldf

result = sqldf("SELECT * FROM df WHERE age > 30 ORDER BY name", locals())
```

### 7.4 Excel支持：openpyxl

**选择理由：**
- **xlsx格式支持**：支持现代Excel格式
- **样式支持**：可以设置单元格样式、格式
- **pandas集成**：pandas的to_excel默认使用openpyxl

### 7.5 配置管理：PyYAML

**选择理由：**
- **可读性好**：YAML格式比JSON更易读
- **支持注释**：便于配置文件的维护
- **Python集成**：与Python数据结构直接映射

---

## 8. 设计模式应用

### 8.1 单例模式 (Singleton)

**应用场景：** DataManager、配置管理器

```python
class DataManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
```

### 8.2 命令模式 (Command)

**应用场景：** 撤销/重做功能

```python
class EditCellCommand(ICommand):
    def __init__(self, data_manager, row, col, old_value, new_value):
        self._dm = data_manager
        self._row = row
        self._col = col
        self._old = old_value
        self._new = new_value
    
    def execute(self):
        return self._dm.set_cell(self._row, self._col, self._new)
    
    def undo(self):
        return self._dm.set_cell(self._row, self._col, self._old)
```

### 8.3 观察者模式 (Observer)

**应用场景：** Qt信号槽机制，数据变更通知

```python
class DataManager(QObject):
    data_changed = pyqtSignal(int, int)  # row, column
    
    def set_cell(self, row, col, value):
        # ... 更新数据
        self.data_changed.emit(row, col)
```

### 8.4 策略模式 (Strategy)

**应用场景：** 导出格式、过滤操作

```python
class ExportStrategy(ABC):
    @abstractmethod
    def export(self, df: pd.DataFrame, path: str, options: Dict) -> bool:
        pass

class CSVExportStrategy(ExportStrategy):
    def export(self, df, path, options):
        df.to_csv(path, **options)
        return True

class ExcelExportStrategy(ExportStrategy):
    def export(self, df, path, options):
        df.to_excel(path, **options)
        return True
```

### 8.5 工厂模式 (Factory)

**应用场景：** 创建过滤条件、命令对象

```python
class CommandFactory:
    @staticmethod
    def create_edit_command(dm, row, col, old_val, new_val):
        return EditCellCommand(dm, row, col, old_val, new_val)
    
    @staticmethod
    def create_delete_command(dm, indices, data):
        return DeleteRowsCommand(dm, indices, data)
```

---

## 9. 键盘快捷键设计

| 快捷键 | 功能 |
|--------|------|
| Ctrl+O | 打开文件 |
| Ctrl+S | 保存文件 |
| Ctrl+Shift+S | 另存为 |
| Ctrl+Z | 撤销 |
| Ctrl+Y / Ctrl+Shift+Z | 重做 |
| Ctrl+F | 搜索 |
| Ctrl+H | 查找替换 |
| Ctrl+G | 跳转到行 |
| Delete | 删除选中行 |
| Ctrl+N | 添加新行 |
| Ctrl+D | 复制当前行 |
| F2 | 编辑当前单元格 |
| Escape | 取消编辑 |
| Enter | 确认编辑并移到下一行 |
| Tab | 移到下一列 |
| Ctrl+Home | 跳转到第一页 |
| Ctrl+End | 跳转到最后一页 |
| Page Up | 上一页 |
| Page Down | 下一页 |
| Ctrl+A | 全选 |
| Ctrl+C | 复制 |
| Ctrl+V | 粘贴 |

---

## 10. 错误处理策略

### 10.1 异常层次结构

```python
class PKLViewerError(Exception):
    """基础异常类"""
    pass

class FileError(PKLViewerError):
    """文件操作异常"""
    pass

class FileNotFoundError(FileError):
    """文件不存在"""
    pass

class FileCorruptedError(FileError):
    """文件损坏"""
    pass

class DataError(PKLViewerError):
    """数据操作异常"""
    pass

class ValidationError(DataError):
    """数据验证失败"""
    pass

class TypeConversionError(DataError):
    """类型转换失败"""
    pass

class QueryError(PKLViewerError):
    """查询执行异常"""
    pass

class SQLSyntaxError(QueryError):
    """SQL语法错误"""
    pass
```

### 10.2 错误处理原则

1. **用户友好的错误消息**：将技术错误转换为用户可理解的消息
2. **日志记录**：所有异常都记录到日志文件
3. **优雅降级**：操作失败时保持应用稳定
4. **数据保护**：任何操作失败都不应损坏原始数据

---

## 11. 性能优化策略

### 11.1 大数据集处理

- **虚拟化显示**：只渲染可见行，使用QTableView的虚拟化特性
- **分页加载**：默认分页，避免一次加载全部数据
- **延迟加载**：统计信息等按需计算
- **后台线程**：耗时操作在后台线程执行，避免UI卡顿

### 11.2 内存优化

- **数据类型优化**：使用category类型存储重复字符串
- **按需加载列**：只加载显示所需的列
- **及时释放**：关闭文件时释放DataFrame内存

### 11.3 响应性优化

- **进度指示**：长时间操作显示进度条
- **取消支持**：支持取消长时间操作
- **增量更新**：只更新变化的部分，避免全量刷新

---

## 12. 安全考虑

### 12.1 文件安全

- **备份机制**：保存前自动创建备份
- **原子写入**：先写临时文件，成功后再替换原文件
- **权限检查**：检查文件读写权限

### 12.2 数据安全

- **输入验证**：所有用户输入都经过验证
- **SQL注入防护**：SQL查询使用参数化
- **类型安全**：严格的类型检查和转换

---

## 13. 测试策略

### 13.1 单元测试

- 覆盖所有核心模块
- 使用pytest框架
- Mock外部依赖

### 13.2 集成测试

- 测试模块间交互
- 测试完整的数据流

### 13.3 UI测试

- 使用pytest-qt进行GUI测试
- 测试关键用户交互流程

### 13.4 性能测试

- 大数据集加载测试
- 内存使用测试
- 响应时间测试

---

## 14. 部署方案

### 14.1 打包工具

推荐使用 **PyInstaller** 打包为独立可执行文件：

```bash
pyinstaller --onefile --windowed --icon=icon.ico main.py
```

### 14.2 依赖管理

```
# requirements.txt
PyQt5>=5.15.0
pandas>=1.3.0
openpyxl>=3.0.0
pandasql>=0.7.3
PyYAML>=6.0
pydantic>=1.9.0
```

---

## 15. 未来扩展

### 15.1 可能的功能扩展

- **多文件标签页**：同时打开多个PKL文件
- **数据比较**：比较两个DataFrame的差异
- **图表可视化**：集成matplotlib生成图表
- **插件系统**：支持第三方插件扩展功能
- **云存储支持**：支持从云存储加载/保存文件
- **协作编辑**：多用户同时编辑（需要后端支持）

### 15.2 架构扩展点

- **IExportStrategy**：添加新的导出格式
- **IFilterOperator**：添加新的过滤操作符
- **ICommand**：添加新的可撤销操作
- **主题系统**：支持自定义UI主题

---

## 附录A：Mermaid类图

```mermaid
classDiagram
    class PKLViewerApp {
        -DataManager data_manager
        -MainWindow main_window
        +run()
    }
    
    class DataManager {
        -pd.DataFrame _dataframe
        -pd.DataFrame _filtered_df
        -int _current_page
        -int _page_size
        +load_file(path) bool
        +save_file(path, compress) bool
        +get_page_data() DataFrame
        +apply_filters(filters)
        +apply_sort(columns)
    }
    
    class DataFrameModel {
        -DataManager _data_manager
        +rowCount() int
        +columnCount() int
        +data(index, role) Any
        +setData(index, value, role) bool
    }
    
    class UndoRedoService {
        -List~Command~ _undo_stack
        -List~Command~ _redo_stack
        +execute(command)
        +undo() bool
        +redo() bool
    }
    
    class Command {
        <<abstract>>
        +execute() bool
        +undo() bool
        +get_description() str
    }
    
    class EditCellCommand {
        -int row
        -int column
        -Any old_value
        -Any new_value
    }
    
    class MainWindow {
        -DataGrid data_grid
        -Toolbar toolbar
        -StatusBar status_bar
        -FilterPanel filter_panel
    }
    
    PKLViewerApp --> DataManager
    PKLViewerApp --> MainWindow
    MainWindow --> DataFrameModel
    DataFrameModel --> DataManager
    UndoRedoService --> Command
    EditCellCommand --|> Command
    MainWindow --> UndoRedoService
```

---

## 附录B：状态机图

```mermaid
stateDiagram-v2
    [*] --> Idle: 应用启动
    
    Idle --> FileLoading: 打开文件
    FileLoading --> DataLoaded: 加载成功
    FileLoading --> Idle: 加载失败
    
    DataLoaded --> Editing: 编辑数据
    DataLoaded --> Filtering: 应用过滤
    DataLoaded --> Searching: 搜索
    DataLoaded --> Exporting: 导出
    
    Editing --> DataLoaded: 完成编辑
    Editing --> DataLoaded: 撤销
    
    Filtering --> DataLoaded: 清除过滤
    Searching --> DataLoaded: 清除搜索
    
    Exporting --> DataLoaded: 导出完成
    Exporting --> DataLoaded: 取消导出
    
    DataLoaded --> Saving: 保存文件
    Saving --> DataLoaded: 保存成功
    Saving --> DataLoaded: 保存失败
    
    DataLoaded --> Idle: 关闭文件
```

---

*文档版本：1.0*
*创建日期：2026-01-22*
*作者：Architecture Team*