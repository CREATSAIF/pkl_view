"""
Batch Transform Dialog module - Dialog for batch data transformations.

This module provides the BatchTransformDialog class that allows users to
perform batch transformations on DataFrame columns.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any, Callable, TYPE_CHECKING

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QGroupBox,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QStackedWidget,
    QFrame,
    QMessageBox,
    QSpinBox,
    QDoubleSpinBox,
    QTextEdit,
    QAbstractItemView,
    QSplitter,
    QHeaderView,
    QScrollArea,
)

import pandas as pd
import numpy as np

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager
    from pkl_viewer.operations.batch_operations import BatchOperations


class BatchTransformDialog(QDialog):
    """
    Dialog for batch data transformations.
    
    Features:
    - Select target columns
    - Multiple transformation types
    - Preview transformations
    - Apply to selected or all rows
    
    Signals:
        transform_applied: Emitted when transformation is applied
    """
    
    transform_applied = pyqtSignal()
    
    # Transformation categories
    TRANSFORM_CATEGORIES = {
        "数据类型转换": [
            ("转换为字符串", "to_string"),
            ("转换为整数", "to_int"),
            ("转换为浮点数", "to_float"),
            ("转换为布尔值", "to_bool"),
            ("转换为日期时间", "to_datetime"),
        ],
        "字符串操作": [
            ("转大写", "str_upper"),
            ("转小写", "str_lower"),
            ("首字母大写", "str_title"),
            ("去除两端空白", "str_strip"),
            ("去除左侧空白", "str_lstrip"),
            ("去除右侧空白", "str_rstrip"),
            ("添加前缀", "str_prefix"),
            ("添加后缀", "str_suffix"),
            ("截取子串", "str_slice"),
            ("替换文本", "str_replace"),
        ],
        "数值操作": [
            ("四舍五入", "num_round"),
            ("向上取整", "num_ceil"),
            ("向下取整", "num_floor"),
            ("取绝对值", "num_abs"),
            ("加法运算", "num_add"),
            ("减法运算", "num_subtract"),
            ("乘法运算", "num_multiply"),
            ("除法运算", "num_divide"),
            ("取模运算", "num_mod"),
        ],
        "日期操作": [
            ("格式化日期", "date_format"),
            ("提取年份", "date_year"),
            ("提取月份", "date_month"),
            ("提取日期", "date_day"),
            ("提取小时", "date_hour"),
            ("提取分钟", "date_minute"),
            ("提取秒", "date_second"),
            ("日期加减", "date_offset"),
        ],
        "空值处理": [
            ("填充为指定值", "null_fill_value"),
            ("填充为前一个值", "null_fill_forward"),
            ("填充为后一个值", "null_fill_backward"),
            ("填充为平均值", "null_fill_mean"),
            ("填充为中位数", "null_fill_median"),
            ("填充为众数", "null_fill_mode"),
            ("删除空值行", "null_drop"),
        ],
        "自定义表达式": [
            ("Python表达式", "custom_expression"),
        ],
    }
    
    def __init__(
        self,
        data_manager: "DataManager",
        batch_operations: Optional["BatchOperations"] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the batch transform dialog.
        
        Args:
            data_manager: The data manager instance.
            batch_operations: Optional batch operations instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._batch_operations = batch_operations
        self._preview_df: Optional[pd.DataFrame] = None
        
        self._setup_ui()
        self._connect_signals()
        self._load_columns()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("批量转换")
        self.setMinimumSize(900, 700)
        self.resize(1000, 750)
        
        layout = QVBoxLayout(self)
        
        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Column selection and transform type
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Parameters and preview
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([300, 600])
        
        layout.addWidget(splitter)
        
        # Bottom buttons
        button_layout = QHBoxLayout()
        
        self._btn_preview = QPushButton("预览")
        self._btn_preview.clicked.connect(self._on_preview)
        button_layout.addWidget(self._btn_preview)
        
        button_layout.addStretch()
        
        self._btn_apply = QPushButton("应用转换")
        self._btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self._btn_apply.clicked.connect(self._on_apply)
        button_layout.addWidget(self._btn_apply)
        
        self._btn_close = QPushButton("关闭")
        self._btn_close.clicked.connect(self.reject)
        button_layout.addWidget(self._btn_close)
        
        layout.addLayout(button_layout)
    
    def _create_left_panel(self) -> QWidget:
        """Create the left panel with column and transform selection."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Column selection
        col_group = QGroupBox("选择列")
        col_layout = QVBoxLayout(col_group)
        
        self._column_list = QListWidget()
        self._column_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self._column_list.itemSelectionChanged.connect(self._on_column_selection_changed)
        col_layout.addWidget(self._column_list)
        
        # Select all/none buttons
        btn_layout = QHBoxLayout()
        btn_select_all = QPushButton("全选")
        btn_select_all.clicked.connect(self._select_all_columns)
        btn_layout.addWidget(btn_select_all)
        
        btn_select_none = QPushButton("取消全选")
        btn_select_none.clicked.connect(self._select_no_columns)
        btn_layout.addWidget(btn_select_none)
        col_layout.addLayout(btn_layout)
        
        layout.addWidget(col_group)
        
        # Transform type selection
        transform_group = QGroupBox("转换类型")
        transform_layout = QVBoxLayout(transform_group)
        
        # Category combo
        self._category_combo = QComboBox()
        for category in self.TRANSFORM_CATEGORIES.keys():
            self._category_combo.addItem(category)
        self._category_combo.currentTextChanged.connect(self._on_category_changed)
        transform_layout.addWidget(self._category_combo)
        
        # Transform list
        self._transform_list = QListWidget()
        self._transform_list.currentItemChanged.connect(self._on_transform_changed)
        transform_layout.addWidget(self._transform_list)
        
        layout.addWidget(transform_group)
        
        # Scope selection
        scope_group = QGroupBox("应用范围")
        scope_layout = QVBoxLayout(scope_group)
        
        self._scope_all = QRadioButton("所有行")
        self._scope_all.setChecked(True)
        scope_layout.addWidget(self._scope_all)
        
        self._scope_selected = QRadioButton("仅选中行")
        scope_layout.addWidget(self._scope_selected)
        
        layout.addWidget(scope_group)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create the right panel with parameters and preview."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Parameters area
        params_group = QGroupBox("转换参数")
        params_layout = QVBoxLayout(params_group)
        
        # Stacked widget for different parameter sets
        self._params_stack = QStackedWidget()
        
        # Add parameter pages
        self._create_parameter_pages()
        
        params_layout.addWidget(self._params_stack)
        layout.addWidget(params_group)
        
        # Preview area
        preview_group = QGroupBox("预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self._preview_table = QTableWidget()
        self._preview_table.setAlternatingRowColors(True)
        self._preview_table.horizontalHeader().setStretchLastSection(True)
        preview_layout.addWidget(self._preview_table)
        
        # Preview info
        self._preview_info = QLabel("")
        self._preview_info.setStyleSheet("color: gray;")
        preview_layout.addWidget(self._preview_info)
        
        layout.addWidget(preview_group)
        
        return panel
    
    def _create_parameter_pages(self) -> None:
        """Create parameter pages for different transforms."""
        # Empty page (default)
        empty_page = QWidget()
        empty_layout = QVBoxLayout(empty_page)
        empty_layout.addWidget(QLabel("选择转换类型以查看参数"))
        empty_layout.addStretch()
        self._params_stack.addWidget(empty_page)
        
        # String prefix/suffix page
        str_affix_page = QWidget()
        str_affix_layout = QGridLayout(str_affix_page)
        str_affix_layout.addWidget(QLabel("文本:"), 0, 0)
        self._str_affix_input = QLineEdit()
        str_affix_layout.addWidget(self._str_affix_input, 0, 1)
        str_affix_layout.setRowStretch(1, 1)
        self._params_stack.addWidget(str_affix_page)
        
        # String slice page
        str_slice_page = QWidget()
        str_slice_layout = QGridLayout(str_slice_page)
        str_slice_layout.addWidget(QLabel("起始位置:"), 0, 0)
        self._slice_start = QSpinBox()
        self._slice_start.setRange(-1000, 1000)
        str_slice_layout.addWidget(self._slice_start, 0, 1)
        str_slice_layout.addWidget(QLabel("结束位置:"), 1, 0)
        self._slice_end = QSpinBox()
        self._slice_end.setRange(-1000, 1000)
        self._slice_end.setValue(10)
        str_slice_layout.addWidget(self._slice_end, 1, 1)
        str_slice_layout.setRowStretch(2, 1)
        self._params_stack.addWidget(str_slice_page)
        
        # String replace page
        str_replace_page = QWidget()
        str_replace_layout = QGridLayout(str_replace_page)
        str_replace_layout.addWidget(QLabel("查找:"), 0, 0)
        self._replace_find = QLineEdit()
        str_replace_layout.addWidget(self._replace_find, 0, 1)
        str_replace_layout.addWidget(QLabel("替换为:"), 1, 0)
        self._replace_with = QLineEdit()
        str_replace_layout.addWidget(self._replace_with, 1, 1)
        self._replace_regex = QCheckBox("使用正则表达式")
        str_replace_layout.addWidget(self._replace_regex, 2, 0, 1, 2)
        str_replace_layout.setRowStretch(3, 1)
        self._params_stack.addWidget(str_replace_page)
        
        # Numeric round page
        num_round_page = QWidget()
        num_round_layout = QGridLayout(num_round_page)
        num_round_layout.addWidget(QLabel("小数位数:"), 0, 0)
        self._round_decimals = QSpinBox()
        self._round_decimals.setRange(0, 10)
        self._round_decimals.setValue(2)
        num_round_layout.addWidget(self._round_decimals, 0, 1)
        num_round_layout.setRowStretch(1, 1)
        self._params_stack.addWidget(num_round_page)
        
        # Numeric operation page
        num_op_page = QWidget()
        num_op_layout = QGridLayout(num_op_page)
        num_op_layout.addWidget(QLabel("数值:"), 0, 0)
        self._num_op_value = QDoubleSpinBox()
        self._num_op_value.setRange(-1e10, 1e10)
        self._num_op_value.setDecimals(4)
        num_op_layout.addWidget(self._num_op_value, 0, 1)
        num_op_layout.setRowStretch(1, 1)
        self._params_stack.addWidget(num_op_page)
        
        # Date format page
        date_format_page = QWidget()
        date_format_layout = QGridLayout(date_format_page)
        date_format_layout.addWidget(QLabel("格式:"), 0, 0)
        self._date_format_input = QComboBox()
        self._date_format_input.setEditable(True)
        self._date_format_input.addItems([
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d-%m-%Y",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S",
            "%Y年%m月%d日",
        ])
        date_format_layout.addWidget(self._date_format_input, 0, 1)
        date_format_layout.addWidget(QLabel("常用格式: %Y=年, %m=月, %d=日, %H=时, %M=分, %S=秒"), 1, 0, 1, 2)
        date_format_layout.setRowStretch(2, 1)
        self._params_stack.addWidget(date_format_page)
        
        # Date offset page
        date_offset_page = QWidget()
        date_offset_layout = QGridLayout(date_offset_page)
        date_offset_layout.addWidget(QLabel("偏移量:"), 0, 0)
        self._date_offset_value = QSpinBox()
        self._date_offset_value.setRange(-10000, 10000)
        date_offset_layout.addWidget(self._date_offset_value, 0, 1)
        date_offset_layout.addWidget(QLabel("单位:"), 1, 0)
        self._date_offset_unit = QComboBox()
        self._date_offset_unit.addItems(["天", "小时", "分钟", "秒", "周", "月", "年"])
        date_offset_layout.addWidget(self._date_offset_unit, 1, 1)
        date_offset_layout.setRowStretch(2, 1)
        self._params_stack.addWidget(date_offset_page)
        
        # Null fill value page
        null_fill_page = QWidget()
        null_fill_layout = QGridLayout(null_fill_page)
        null_fill_layout.addWidget(QLabel("填充值:"), 0, 0)
        self._null_fill_value = QLineEdit()
        null_fill_layout.addWidget(self._null_fill_value, 0, 1)
        null_fill_layout.setRowStretch(1, 1)
        self._params_stack.addWidget(null_fill_page)
        
        # Custom expression page
        custom_page = QWidget()
        custom_layout = QVBoxLayout(custom_page)
        custom_layout.addWidget(QLabel("Python表达式 (使用 'x' 代表当前值):"))
        self._custom_expression = QTextEdit()
        self._custom_expression.setPlaceholderText(
            "示例:\n"
            "x * 2  # 乘以2\n"
            "x.upper() if isinstance(x, str) else x  # 字符串转大写\n"
            "str(x).zfill(5)  # 补零到5位\n"
            "x if pd.notna(x) else 'N/A'  # 空值替换"
        )
        custom_layout.addWidget(self._custom_expression)
        self._params_stack.addWidget(custom_page)
        
        # Datetime conversion page
        datetime_page = QWidget()
        datetime_layout = QGridLayout(datetime_page)
        datetime_layout.addWidget(QLabel("输入格式 (可选):"), 0, 0)
        self._datetime_format = QComboBox()
        self._datetime_format.setEditable(True)
        self._datetime_format.addItems([
            "",  # Auto detect
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d-%m-%Y",
            "%Y-%m-%d %H:%M:%S",
        ])
        datetime_layout.addWidget(self._datetime_format, 0, 1)
        datetime_layout.addWidget(QLabel("留空则自动检测格式"), 1, 0, 1, 2)
        datetime_layout.setRowStretch(2, 1)
        self._params_stack.addWidget(datetime_page)
        
        # Map transform types to parameter pages
        self._param_page_map = {
            "str_prefix": 1,
            "str_suffix": 1,
            "str_slice": 2,
            "str_replace": 3,
            "num_round": 4,
            "num_add": 5,
            "num_subtract": 5,
            "num_multiply": 5,
            "num_divide": 5,
            "num_mod": 5,
            "date_format": 6,
            "date_offset": 7,
            "null_fill_value": 8,
            "custom_expression": 9,
            "to_datetime": 10,
        }
    
    def _connect_signals(self) -> None:
        """Connect signals."""
        pass
    
    def _load_columns(self) -> None:
        """Load columns into the list."""
        self._column_list.clear()
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        for col in df.columns:
            dtype = str(df[col].dtype)
            item = QListWidgetItem(f"{col} ({dtype})")
            item.setData(Qt.UserRole, col)
            self._column_list.addItem(item)
        
        # Load initial transforms
        self._on_category_changed(self._category_combo.currentText())
    
    def _select_all_columns(self) -> None:
        """Select all columns."""
        for i in range(self._column_list.count()):
            self._column_list.item(i).setSelected(True)
    
    def _select_no_columns(self) -> None:
        """Deselect all columns."""
        self._column_list.clearSelection()
    
    def _on_column_selection_changed(self) -> None:
        """Handle column selection change."""
        pass
    
    def _on_category_changed(self, category: str) -> None:
        """Handle category change."""
        self._transform_list.clear()
        
        transforms = self.TRANSFORM_CATEGORIES.get(category, [])
        for name, key in transforms:
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, key)
            self._transform_list.addItem(item)
        
        if self._transform_list.count() > 0:
            self._transform_list.setCurrentRow(0)
    
    def _on_transform_changed(self, current: QListWidgetItem, previous: QListWidgetItem) -> None:
        """Handle transform selection change."""
        if current is None:
            self._params_stack.setCurrentIndex(0)
            return
        
        transform_key = current.data(Qt.UserRole)
        page_index = self._param_page_map.get(transform_key, 0)
        self._params_stack.setCurrentIndex(page_index)
    
    def _get_selected_columns(self) -> List[str]:
        """Get list of selected column names."""
        columns = []
        for item in self._column_list.selectedItems():
            col = item.data(Qt.UserRole)
            if col:
                columns.append(col)
        return columns
    
    def _get_current_transform(self) -> Optional[str]:
        """Get the current transform key."""
        current = self._transform_list.currentItem()
        if current:
            return current.data(Qt.UserRole)
        return None
    
    def _get_transform_params(self, transform_key: str) -> Dict[str, Any]:
        """Get parameters for the current transform."""
        params = {}
        
        if transform_key in ("str_prefix", "str_suffix"):
            params["text"] = self._str_affix_input.text()
        
        elif transform_key == "str_slice":
            params["start"] = self._slice_start.value()
            params["end"] = self._slice_end.value()
        
        elif transform_key == "str_replace":
            params["find"] = self._replace_find.text()
            params["replace"] = self._replace_with.text()
            params["regex"] = self._replace_regex.isChecked()
        
        elif transform_key == "num_round":
            params["decimals"] = self._round_decimals.value()
        
        elif transform_key in ("num_add", "num_subtract", "num_multiply", "num_divide", "num_mod"):
            params["value"] = self._num_op_value.value()
        
        elif transform_key == "date_format":
            params["format"] = self._date_format_input.currentText()
        
        elif transform_key == "date_offset":
            params["value"] = self._date_offset_value.value()
            params["unit"] = self._date_offset_unit.currentText()
        
        elif transform_key == "null_fill_value":
            params["value"] = self._null_fill_value.text()
        
        elif transform_key == "custom_expression":
            params["expression"] = self._custom_expression.toPlainText()
        
        elif transform_key == "to_datetime":
            params["format"] = self._datetime_format.currentText()
        
        return params
    
    def _apply_transform(
        self,
        df: pd.DataFrame,
        column: str,
        transform_key: str,
        params: Dict[str, Any],
    ) -> pd.Series:
        """
        Apply a transform to a column.
        
        Args:
            df: The DataFrame.
            column: The column name.
            transform_key: The transform key.
            params: Transform parameters.
            
        Returns:
            Transformed Series.
        """
        series = df[column].copy()
        
        # Data type conversions
        if transform_key == "to_string":
            return series.astype(str)
        
        elif transform_key == "to_int":
            return pd.to_numeric(series, errors='coerce').astype('Int64')
        
        elif transform_key == "to_float":
            return pd.to_numeric(series, errors='coerce')
        
        elif transform_key == "to_bool":
            return series.astype(bool)
        
        elif transform_key == "to_datetime":
            fmt = params.get("format", "")
            if fmt:
                return pd.to_datetime(series, format=fmt, errors='coerce')
            return pd.to_datetime(series, errors='coerce')
        
        # String operations
        elif transform_key == "str_upper":
            return series.astype(str).str.upper()
        
        elif transform_key == "str_lower":
            return series.astype(str).str.lower()
        
        elif transform_key == "str_title":
            return series.astype(str).str.title()
        
        elif transform_key == "str_strip":
            return series.astype(str).str.strip()
        
        elif transform_key == "str_lstrip":
            return series.astype(str).str.lstrip()
        
        elif transform_key == "str_rstrip":
            return series.astype(str).str.rstrip()
        
        elif transform_key == "str_prefix":
            text = params.get("text", "")
            return text + series.astype(str)
        
        elif transform_key == "str_suffix":
            text = params.get("text", "")
            return series.astype(str) + text
        
        elif transform_key == "str_slice":
            start = params.get("start", 0)
            end = params.get("end", None)
            return series.astype(str).str.slice(start, end)
        
        elif transform_key == "str_replace":
            find = params.get("find", "")
            replace = params.get("replace", "")
            regex = params.get("regex", False)
            return series.astype(str).str.replace(find, replace, regex=regex)
        
        # Numeric operations
        elif transform_key == "num_round":
            decimals = params.get("decimals", 2)
            return pd.to_numeric(series, errors='coerce').round(decimals)
        
        elif transform_key == "num_ceil":
            return np.ceil(pd.to_numeric(series, errors='coerce'))
        
        elif transform_key == "num_floor":
            return np.floor(pd.to_numeric(series, errors='coerce'))
        
        elif transform_key == "num_abs":
            return pd.to_numeric(series, errors='coerce').abs()
        
        elif transform_key == "num_add":
            value = params.get("value", 0)
            return pd.to_numeric(series, errors='coerce') + value
        
        elif transform_key == "num_subtract":
            value = params.get("value", 0)
            return pd.to_numeric(series, errors='coerce') - value
        
        elif transform_key == "num_multiply":
            value = params.get("value", 1)
            return pd.to_numeric(series, errors='coerce') * value
        
        elif transform_key == "num_divide":
            value = params.get("value", 1)
            if value == 0:
                return series
            return pd.to_numeric(series, errors='coerce') / value
        
        elif transform_key == "num_mod":
            value = params.get("value", 1)
            if value == 0:
                return series
            return pd.to_numeric(series, errors='coerce') % value
        
        # Date operations
        elif transform_key == "date_format":
            fmt = params.get("format", "%Y-%m-%d")
            dt_series = pd.to_datetime(series, errors='coerce')
            return dt_series.dt.strftime(fmt)
        
        elif transform_key == "date_year":
            return pd.to_datetime(series, errors='coerce').dt.year
        
        elif transform_key == "date_month":
            return pd.to_datetime(series, errors='coerce').dt.month
        
        elif transform_key == "date_day":
            return pd.to_datetime(series, errors='coerce').dt.day
        
        elif transform_key == "date_hour":
            return pd.to_datetime(series, errors='coerce').dt.hour
        
        elif transform_key == "date_minute":
            return pd.to_datetime(series, errors='coerce').dt.minute
        
        elif transform_key == "date_second":
            return pd.to_datetime(series, errors='coerce').dt.second
        
        elif transform_key == "date_offset":
            value = params.get("value", 0)
            unit = params.get("unit", "天")
            dt_series = pd.to_datetime(series, errors='coerce')
            
            unit_map = {
                "天": pd.Timedelta(days=value),
                "小时": pd.Timedelta(hours=value),
                "分钟": pd.Timedelta(minutes=value),
                "秒": pd.Timedelta(seconds=value),
                "周": pd.Timedelta(weeks=value),
            }
            
            if unit in unit_map:
                return dt_series + unit_map[unit]
            elif unit == "月":
                return dt_series + pd.DateOffset(months=value)
            elif unit == "年":
                return dt_series + pd.DateOffset(years=value)
            return dt_series
        
        # Null handling
        elif transform_key == "null_fill_value":
            value = params.get("value", "")
            return series.fillna(value)
        
        elif transform_key == "null_fill_forward":
            return series.ffill()
        
        elif transform_key == "null_fill_backward":
            return series.bfill()
        
        elif transform_key == "null_fill_mean":
            numeric = pd.to_numeric(series, errors='coerce')
            return numeric.fillna(numeric.mean())
        
        elif transform_key == "null_fill_median":
            numeric = pd.to_numeric(series, errors='coerce')
            return numeric.fillna(numeric.median())
        
        elif transform_key == "null_fill_mode":
            mode_val = series.mode()
            if len(mode_val) > 0:
                return series.fillna(mode_val.iloc[0])
            return series
        
        elif transform_key == "null_drop":
            # This is handled differently - returns mask
            return series
        
        # Custom expression
        elif transform_key == "custom_expression":
            expression = params.get("expression", "x")
            try:
                return series.apply(lambda x: eval(expression, {"x": x, "pd": pd, "np": np}))
            except Exception as e:
                raise ValueError(f"表达式错误: {e}")
        
        return series
    
    def _on_preview(self) -> None:
        """Generate preview of transformation."""
        columns = self._get_selected_columns()
        if not columns:
            QMessageBox.warning(self, "警告", "请选择至少一列")
            return
        
        transform_key = self._get_current_transform()
        if not transform_key:
            QMessageBox.warning(self, "警告", "请选择转换类型")
            return
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        params = self._get_transform_params(transform_key)
        
        try:
            # Create preview DataFrame
            preview_df = df.head(20).copy()
            
            for col in columns:
                if col in preview_df.columns:
                    preview_df[f"{col}_转换后"] = self._apply_transform(
                        preview_df, col, transform_key, params
                    )
            
            self._display_preview(preview_df, columns)
            self._preview_info.setText(f"预览前20行数据，共选择 {len(columns)} 列")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"预览失败:\n{str(e)}")
    
    def _display_preview(self, df: pd.DataFrame, transformed_columns: List[str]) -> None:
        """Display preview DataFrame."""
        self._preview_table.clear()
        self._preview_table.setRowCount(len(df))
        self._preview_table.setColumnCount(len(df.columns))
        self._preview_table.setHorizontalHeaderLabels([str(c) for c in df.columns])
        
        for row_idx in range(len(df)):
            for col_idx, col in enumerate(df.columns):
                value = df.iloc[row_idx, col_idx]
                item = QTableWidgetItem(str(value) if pd.notna(value) else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                
                # Highlight transformed columns
                if "_转换后" in str(col):
                    item.setBackground(Qt.yellow)
                
                self._preview_table.setItem(row_idx, col_idx, item)
        
        self._preview_table.resizeColumnsToContents()
    
    def _on_apply(self) -> None:
        """Apply the transformation."""
        columns = self._get_selected_columns()
        if not columns:
            QMessageBox.warning(self, "警告", "请选择至少一列")
            return
        
        transform_key = self._get_current_transform()
        if not transform_key:
            QMessageBox.warning(self, "警告", "请选择转换类型")
            return
        
        # Special handling for null_drop
        if transform_key == "null_drop":
            self._apply_null_drop(columns)
            return
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        params = self._get_transform_params(transform_key)
        
        # Confirm
        transform_name = self._transform_list.currentItem().text()
        reply = QMessageBox.question(
            self,
            "确认转换",
            f"确定要对以下列应用 '{transform_name}' 转换吗？\n\n"
            f"列: {', '.join(columns)}\n\n"
            f"此操作将修改原始数据。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            # Apply transformation
            for col in columns:
                if col in df.columns:
                    df[col] = self._apply_transform(df, col, transform_key, params)
            
            # Mark as modified
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            # Emit signal
            self.transform_applied.emit()
            
            QMessageBox.information(
                self,
                "成功",
                f"已成功对 {len(columns)} 列应用转换"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"转换失败:\n{str(e)}")
    
    def _apply_null_drop(self, columns: List[str]) -> None:
        """Apply null drop transformation."""
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        # Count rows with nulls
        null_mask = df[columns].isna().any(axis=1)
        null_count = null_mask.sum()
        
        if null_count == 0:
            QMessageBox.information(self, "提示", "选中的列没有空值")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"将删除 {null_count} 行包含空值的数据。\n\n确定要继续吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            # Drop rows with nulls in selected columns
            new_df = df.dropna(subset=columns)
            
            # Update DataFrame (need to use internal method)
            self._data_manager._dataframe = new_df.reset_index(drop=True)
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            self.transform_applied.emit()
            
            QMessageBox.information(
                self,
                "成功",
                f"已删除 {null_count} 行空值数据"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"删除失败:\n{str(e)}")