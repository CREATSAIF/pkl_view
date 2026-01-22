"""
Filter Dialog module - Advanced filter dialog for data filtering.

This module provides a dialog for creating and managing complex filter
conditions with support for multiple conditions, logical operators,
and condition groups.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Callable

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QScrollArea,
    QFrame,
    QGroupBox,
    QCheckBox,
    QSpinBox,
    QDoubleSpinBox,
    QDateTimeEdit,
    QMessageBox,
    QFileDialog,
    QSplitter,
    QListWidget,
    QListWidgetItem,
    QToolButton,
    QSizePolicy,
)
from PyQt5.QtGui import QIcon

from pkl_viewer.models.filter_condition import (
    FilterCondition,
    FilterOperator,
    FilterGroup,
    FilterLogic,
)
from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.utils.constants import FILTER_OPERATORS


class ConditionWidget(QFrame):
    """
    Widget representing a single filter condition.
    
    Provides UI controls for selecting column, operator, and value(s)
    for a filter condition.
    
    Signals:
        condition_changed: Emitted when the condition is modified.
        remove_requested: Emitted when the remove button is clicked.
    """
    
    condition_changed = pyqtSignal()
    remove_requested = pyqtSignal(object)  # self
    
    def __init__(
        self,
        columns: List[str],
        column_types: Dict[str, str],
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the condition widget.
        
        Args:
            columns: List of available column names.
            column_types: Dictionary mapping column names to their data types.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._columns = columns
        self._column_types = column_types
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the UI components."""
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setStyleSheet("""
            ConditionWidget {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 4px;
                margin: 2px;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)
        
        # Enable/Disable checkbox
        self._enabled_checkbox = QCheckBox()
        self._enabled_checkbox.setChecked(True)
        self._enabled_checkbox.setToolTip("启用/禁用此条件")
        layout.addWidget(self._enabled_checkbox)
        
        # Column selector
        self._column_combo = QComboBox()
        self._column_combo.setMinimumWidth(120)
        self._column_combo.addItems(self._columns)
        self._column_combo.setToolTip("选择列")
        layout.addWidget(self._column_combo)
        
        # Operator selector
        self._operator_combo = QComboBox()
        self._operator_combo.setMinimumWidth(140)
        self._update_operators()
        self._operator_combo.setToolTip("选择操作符")
        layout.addWidget(self._operator_combo)
        
        # Value input container
        self._value_container = QWidget()
        self._value_layout = QHBoxLayout(self._value_container)
        self._value_layout.setContentsMargins(0, 0, 0, 0)
        self._value_layout.setSpacing(4)
        layout.addWidget(self._value_container, 1)
        
        # Create value inputs
        self._create_value_inputs()
        
        # Case sensitive checkbox (for string operations)
        self._case_sensitive_checkbox = QCheckBox("区分大小写")
        self._case_sensitive_checkbox.setToolTip("字符串比较时区分大小写")
        layout.addWidget(self._case_sensitive_checkbox)
        
        # Remove button
        self._remove_btn = QToolButton()
        self._remove_btn.setText("×")
        self._remove_btn.setToolTip("删除此条件")
        self._remove_btn.setStyleSheet("""
            QToolButton {
                color: #d9534f;
                font-weight: bold;
                font-size: 16px;
                border: none;
                padding: 2px 6px;
            }
            QToolButton:hover {
                background-color: #d9534f;
                color: white;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self._remove_btn)
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        self._enabled_checkbox.stateChanged.connect(self._on_condition_changed)
        self._column_combo.currentIndexChanged.connect(self._on_column_changed)
        self._operator_combo.currentIndexChanged.connect(self._on_operator_changed)
        self._case_sensitive_checkbox.stateChanged.connect(self._on_condition_changed)
        self._remove_btn.clicked.connect(lambda: self.remove_requested.emit(self))
    
    def _update_operators(self) -> None:
        """Update available operators based on selected column type."""
        self._operator_combo.clear()
        
        column = self._column_combo.currentText()
        col_type = self._column_types.get(column, "object")
        
        # Determine which operators to show based on column type
        if col_type.startswith(("int", "float")):
            operators = FilterOperator.get_numeric_operators()
        elif col_type.startswith("datetime"):
            operators = FilterOperator.get_datetime_operators()
        else:
            operators = FilterOperator.get_string_operators()
        
        for op in operators:
            display_name = FilterOperator.get_display_name(op)
            self._operator_combo.addItem(display_name, op)
    
    def _create_value_inputs(self) -> None:
        """Create value input widgets based on operator."""
        # Clear existing widgets
        while self._value_layout.count():
            item = self._value_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        operator = self._operator_combo.currentData()
        if operator is None:
            operator = FilterOperator.EQUALS
        
        # Check if operator requires value
        if not FilterOperator.requires_value(operator):
            # No value needed for IS_NULL, IS_NOT_NULL
            placeholder = QLabel("(无需输入值)")
            placeholder.setStyleSheet("color: #888;")
            self._value_layout.addWidget(placeholder)
            self._value_input = None
            self._value2_input = None
            return
        
        # Get column type for appropriate input widget
        column = self._column_combo.currentText()
        col_type = self._column_types.get(column, "object")
        
        # Create primary value input
        self._value_input = self._create_input_for_type(col_type)
        self._value_input.setToolTip("输入比较值")
        self._value_layout.addWidget(self._value_input)
        
        # Create secondary value input for BETWEEN operator
        if FilterOperator.requires_second_value(operator):
            and_label = QLabel("和")
            self._value_layout.addWidget(and_label)
            
            self._value2_input = self._create_input_for_type(col_type)
            self._value2_input.setToolTip("输入第二个比较值")
            self._value_layout.addWidget(self._value2_input)
        else:
            self._value2_input = None
        
        # Update case sensitive visibility
        self._update_case_sensitive_visibility()
    
    def _create_input_for_type(self, col_type: str) -> QWidget:
        """Create an appropriate input widget for the column type."""
        if col_type.startswith("int"):
            widget = QSpinBox()
            widget.setRange(-2147483648, 2147483647)
            widget.valueChanged.connect(self._on_condition_changed)
        elif col_type.startswith("float"):
            widget = QDoubleSpinBox()
            widget.setRange(-1e308, 1e308)
            widget.setDecimals(6)
            widget.valueChanged.connect(self._on_condition_changed)
        elif col_type.startswith("datetime"):
            widget = QDateTimeEdit()
            widget.setCalendarPopup(True)
            widget.dateTimeChanged.connect(self._on_condition_changed)
        else:
            widget = QLineEdit()
            widget.setPlaceholderText("输入值...")
            widget.textChanged.connect(self._on_condition_changed)
        
        widget.setMinimumWidth(100)
        return widget
    
    def _update_case_sensitive_visibility(self) -> None:
        """Update case sensitive checkbox visibility."""
        column = self._column_combo.currentText()
        col_type = self._column_types.get(column, "object")
        operator = self._operator_combo.currentData()
        
        # Show case sensitive only for string columns and string operators
        is_string = col_type in ("object", "string", "str")
        is_string_op = operator in (
            FilterOperator.EQUALS,
            FilterOperator.NOT_EQUALS,
            FilterOperator.CONTAINS,
            FilterOperator.NOT_CONTAINS,
            FilterOperator.STARTS_WITH,
            FilterOperator.ENDS_WITH,
            FilterOperator.REGEX,
        )
        
        self._case_sensitive_checkbox.setVisible(is_string and is_string_op)
    
    def _on_column_changed(self) -> None:
        """Handle column selection change."""
        self._update_operators()
        self._create_value_inputs()
        self.condition_changed.emit()
    
    def _on_operator_changed(self) -> None:
        """Handle operator selection change."""
        self._create_value_inputs()
        self.condition_changed.emit()
    
    def _on_condition_changed(self) -> None:
        """Handle any condition change."""
        self.condition_changed.emit()
    
    def get_condition(self) -> Optional[FilterCondition]:
        """
        Get the filter condition from this widget.
        
        Returns:
            FilterCondition object, or None if invalid.
        """
        column = self._column_combo.currentText()
        operator = self._operator_combo.currentData()
        
        if not column or operator is None:
            return None
        
        # Get value(s)
        value = None
        value2 = None
        
        if FilterOperator.requires_value(operator):
            value = self._get_input_value(self._value_input)
            if value is None or (isinstance(value, str) and not value):
                return None
            
            if FilterOperator.requires_second_value(operator):
                value2 = self._get_input_value(self._value2_input)
                if value2 is None or (isinstance(value2, str) and not value2):
                    return None
        
        try:
            return FilterCondition(
                column=column,
                operator=operator,
                value=value,
                value2=value2,
                case_sensitive=self._case_sensitive_checkbox.isChecked(),
                enabled=self._enabled_checkbox.isChecked(),
            )
        except ValueError:
            return None
    
    def _get_input_value(self, widget: Optional[QWidget]) -> Any:
        """Get value from an input widget."""
        if widget is None:
            return None
        
        if isinstance(widget, QSpinBox):
            return widget.value()
        elif isinstance(widget, QDoubleSpinBox):
            return widget.value()
        elif isinstance(widget, QDateTimeEdit):
            return widget.dateTime().toPyDateTime()
        elif isinstance(widget, QLineEdit):
            return widget.text()
        
        return None
    
    def set_condition(self, condition: FilterCondition) -> None:
        """
        Set the widget state from a filter condition.
        
        Args:
            condition: The filter condition to load.
        """
        # Set column
        index = self._column_combo.findText(condition.column)
        if index >= 0:
            self._column_combo.setCurrentIndex(index)
        
        # Set operator
        for i in range(self._operator_combo.count()):
            if self._operator_combo.itemData(i) == condition.operator:
                self._operator_combo.setCurrentIndex(i)
                break
        
        # Set values
        self._create_value_inputs()
        
        if condition.value is not None and self._value_input:
            self._set_input_value(self._value_input, condition.value)
        
        if condition.value2 is not None and self._value2_input:
            self._set_input_value(self._value2_input, condition.value2)
        
        # Set other options
        self._case_sensitive_checkbox.setChecked(condition.case_sensitive)
        self._enabled_checkbox.setChecked(condition.enabled)
    
    def _set_input_value(self, widget: QWidget, value: Any) -> None:
        """Set value to an input widget."""
        if isinstance(widget, QSpinBox):
            widget.setValue(int(value))
        elif isinstance(widget, QDoubleSpinBox):
            widget.setValue(float(value))
        elif isinstance(widget, QDateTimeEdit):
            from PyQt5.QtCore import QDateTime
            widget.setDateTime(QDateTime(value))
        elif isinstance(widget, QLineEdit):
            widget.setText(str(value))


class FilterGroupWidget(QGroupBox):
    """
    Widget representing a group of filter conditions.
    
    Supports nested groups and logical operators (AND/OR).
    
    Signals:
        group_changed: Emitted when the group is modified.
        remove_requested: Emitted when the remove button is clicked.
    """
    
    group_changed = pyqtSignal()
    remove_requested = pyqtSignal(object)  # self
    
    def __init__(
        self,
        columns: List[str],
        column_types: Dict[str, str],
        level: int = 0,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the filter group widget.
        
        Args:
            columns: List of available column names.
            column_types: Dictionary mapping column names to their data types.
            level: Nesting level (for visual distinction).
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._columns = columns
        self._column_types = column_types
        self._level = level
        self._condition_widgets: List[ConditionWidget] = []
        self._group_widgets: List[FilterGroupWidget] = []
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the UI components."""
        # Set title and style based on level
        self.setTitle(f"条件组 (层级 {self._level + 1})")
        
        colors = ["#e8f4f8", "#f8e8f4", "#f4f8e8", "#f8f4e8"]
        bg_color = colors[self._level % len(colors)]
        self.setStyleSheet(f"""
            FilterGroupWidget {{
                background-color: {bg_color};
                border: 1px solid #ccc;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
            }}
        """)
        
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(8)
        
        # Header with logic selector and buttons
        header_layout = QHBoxLayout()
        
        # Logic selector
        header_layout.addWidget(QLabel("组合逻辑:"))
        self._logic_combo = QComboBox()
        self._logic_combo.addItem("AND (所有条件都满足)", FilterLogic.AND)
        self._logic_combo.addItem("OR (任一条件满足)", FilterLogic.OR)
        self._logic_combo.currentIndexChanged.connect(self._on_group_changed)
        header_layout.addWidget(self._logic_combo)
        
        header_layout.addStretch()
        
        # Add condition button
        self._add_condition_btn = QPushButton("+ 添加条件")
        self._add_condition_btn.clicked.connect(self._add_condition)
        header_layout.addWidget(self._add_condition_btn)
        
        # Add group button (only for level 0)
        if self._level < 2:  # Limit nesting depth
            self._add_group_btn = QPushButton("+ 添加条件组")
            self._add_group_btn.clicked.connect(self._add_group)
            header_layout.addWidget(self._add_group_btn)
        
        # Remove group button (not for root level)
        if self._level > 0:
            self._remove_btn = QPushButton("删除组")
            self._remove_btn.setStyleSheet("color: #d9534f;")
            self._remove_btn.clicked.connect(lambda: self.remove_requested.emit(self))
            header_layout.addWidget(self._remove_btn)
        
        main_layout.addLayout(header_layout)
        
        # Conditions container
        self._conditions_container = QWidget()
        self._conditions_layout = QVBoxLayout(self._conditions_container)
        self._conditions_layout.setContentsMargins(0, 0, 0, 0)
        self._conditions_layout.setSpacing(4)
        main_layout.addWidget(self._conditions_container)
        
        # Groups container
        self._groups_container = QWidget()
        self._groups_layout = QVBoxLayout(self._groups_container)
        self._groups_layout.setContentsMargins(0, 0, 0, 0)
        self._groups_layout.setSpacing(8)
        main_layout.addWidget(self._groups_container)
    
    def _add_condition(self) -> None:
        """Add a new condition to this group."""
        widget = ConditionWidget(self._columns, self._column_types, self)
        widget.condition_changed.connect(self._on_group_changed)
        widget.remove_requested.connect(self._remove_condition)
        
        self._condition_widgets.append(widget)
        self._conditions_layout.addWidget(widget)
        self._on_group_changed()
    
    def _remove_condition(self, widget: ConditionWidget) -> None:
        """Remove a condition from this group."""
        if widget in self._condition_widgets:
            self._condition_widgets.remove(widget)
            self._conditions_layout.removeWidget(widget)
            widget.deleteLater()
            self._on_group_changed()
    
    def _add_group(self) -> None:
        """Add a nested group."""
        widget = FilterGroupWidget(
            self._columns,
            self._column_types,
            level=self._level + 1,
            parent=self,
        )
        widget.group_changed.connect(self._on_group_changed)
        widget.remove_requested.connect(self._remove_group)
        
        self._group_widgets.append(widget)
        self._groups_layout.addWidget(widget)
        self._on_group_changed()
    
    def _remove_group(self, widget: FilterGroupWidget) -> None:
        """Remove a nested group."""
        if widget in self._group_widgets:
            self._group_widgets.remove(widget)
            self._groups_layout.removeWidget(widget)
            widget.deleteLater()
            self._on_group_changed()
    
    def _on_group_changed(self) -> None:
        """Handle group change."""
        self.group_changed.emit()
    
    def get_filter_group(self) -> FilterGroup:
        """
        Get the filter group from this widget.
        
        Returns:
            FilterGroup object.
        """
        logic = self._logic_combo.currentData()
        if logic is None:
            logic = FilterLogic.AND
        
        group = FilterGroup(logic=logic)
        
        # Add conditions
        for widget in self._condition_widgets:
            condition = widget.get_condition()
            if condition:
                group.add_condition(condition)
        
        # Add nested groups
        for widget in self._group_widgets:
            nested_group = widget.get_filter_group()
            if not nested_group.is_empty():
                group.add_group(nested_group)
        
        return group
    
    def set_filter_group(self, group: FilterGroup) -> None:
        """
        Set the widget state from a filter group.
        
        Args:
            group: The filter group to load.
        """
        # Clear existing
        for widget in self._condition_widgets[:]:
            self._remove_condition(widget)
        for widget in self._group_widgets[:]:
            self._remove_group(widget)
        
        # Set logic
        for i in range(self._logic_combo.count()):
            if self._logic_combo.itemData(i) == group.logic:
                self._logic_combo.setCurrentIndex(i)
                break
        
        # Add conditions
        for condition in group.conditions:
            self._add_condition()
            self._condition_widgets[-1].set_condition(condition)
        
        # Add nested groups
        for nested_group in group.groups:
            self._add_group()
            self._group_widgets[-1].set_filter_group(nested_group)
    
    def clear(self) -> None:
        """Clear all conditions and groups."""
        for widget in self._condition_widgets[:]:
            self._remove_condition(widget)
        for widget in self._group_widgets[:]:
            self._remove_group(widget)


class FilterDialog(QDialog):
    """
    Advanced filter dialog for creating complex filter conditions.
    
    Features:
    - Multiple filter conditions
    - Logical operators (AND/OR)
    - Condition groups (parentheses)
    - Preview filtered result count
    - Save/load filter configurations
    
    Signals:
        filter_applied: Emitted when filter is applied with FilterGroup.
        filter_cleared: Emitted when filter is cleared.
    """
    
    filter_applied = pyqtSignal(object)  # FilterGroup
    filter_cleared = pyqtSignal()
    
    def __init__(
        self,
        data_manager: DataManager,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the filter dialog.
        
        Args:
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._data_manager = data_manager
        self._columns: List[str] = []
        self._column_types: Dict[str, str] = {}
        
        self._load_column_info()
        self._setup_ui()
        self._connect_signals()
    
    def _load_column_info(self) -> None:
        """Load column information from data manager."""
        df = self._data_manager.get_dataframe()
        if df is not None:
            self._columns = list(df.columns.astype(str))
            self._column_types = {
                str(col): str(df[col].dtype)
                for col in df.columns
            }
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("高级过滤")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Header
        header_label = QLabel(
            "创建过滤条件来筛选数据。可以添加多个条件并使用 AND/OR 逻辑组合。"
        )
        header_label.setWordWrap(True)
        header_label.setStyleSheet("color: #666; margin-bottom: 8px;")
        layout.addWidget(header_label)
        
        # Main filter area with scroll
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameStyle(QFrame.NoFrame)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        
        # Root filter group
        self._root_group = FilterGroupWidget(
            self._columns,
            self._column_types,
            level=0,
            parent=scroll_content,
        )
        self._root_group.group_changed.connect(self._update_preview)
        scroll_layout.addWidget(self._root_group)
        scroll_layout.addStretch()
        
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area, 1)
        
        # Preview section
        preview_group = QGroupBox("预览")
        preview_layout = QHBoxLayout(preview_group)
        
        self._preview_label = QLabel("匹配行数: -")
        self._preview_label.setStyleSheet("font-weight: bold;")
        preview_layout.addWidget(self._preview_label)
        
        preview_layout.addStretch()
        
        self._preview_btn = QPushButton("刷新预览")
        self._preview_btn.clicked.connect(self._update_preview)
        preview_layout.addWidget(self._preview_btn)
        
        layout.addWidget(preview_group)
        
        # Save/Load buttons
        file_layout = QHBoxLayout()
        
        self._save_btn = QPushButton("保存过滤条件...")
        self._save_btn.clicked.connect(self._save_filter)
        file_layout.addWidget(self._save_btn)
        
        self._load_btn = QPushButton("加载过滤条件...")
        self._load_btn.clicked.connect(self._load_filter)
        file_layout.addWidget(self._load_btn)
        
        file_layout.addStretch()
        layout.addLayout(file_layout)
        
        # Dialog buttons
        button_layout = QHBoxLayout()
        
        self._clear_btn = QPushButton("清除所有")
        self._clear_btn.clicked.connect(self._clear_filter)
        button_layout.addWidget(self._clear_btn)
        
        button_layout.addStretch()
        
        self._cancel_btn = QPushButton("取消")
        self._cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._cancel_btn)
        
        self._apply_btn = QPushButton("应用过滤")
        self._apply_btn.setDefault(True)
        self._apply_btn.clicked.connect(self._apply_filter)
        button_layout.addWidget(self._apply_btn)
        
        layout.addLayout(button_layout)
    
    def _connect_signals(self) -> None:
        """Connect dialog signals."""
        pass
    
    def _update_preview(self) -> None:
        """Update the preview of filtered results."""
        df = self._data_manager.get_dataframe()
        if df is None:
            self._preview_label.setText("匹配行数: 无数据")
            return
        
        filter_group = self._root_group.get_filter_group()
        
        if filter_group.is_empty():
            self._preview_label.setText(f"匹配行数: {len(df)} (全部)")
            return
        
        try:
            mask = filter_group.apply(df)
            match_count = mask.sum()
            total_count = len(df)
            percentage = (match_count / total_count * 100) if total_count > 0 else 0
            
            self._preview_label.setText(
                f"匹配行数: {match_count} / {total_count} ({percentage:.1f}%)"
            )
        except Exception as e:
            self._preview_label.setText(f"预览错误: {str(e)}")
    
    def _apply_filter(self) -> None:
        """Apply the filter and close dialog."""
        filter_group = self._root_group.get_filter_group()
        self.filter_applied.emit(filter_group)
        self.accept()
    
    def _clear_filter(self) -> None:
        """Clear all filter conditions."""
        self._root_group.clear()
        self._update_preview()
        self.filter_cleared.emit()
    
    def _save_filter(self) -> None:
        """Save filter configuration to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存过滤条件",
            "",
            "JSON文件 (*.json);;所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            filter_group = self._root_group.get_filter_group()
            config = self._filter_group_to_dict(filter_group)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2, default=str)
            
            QMessageBox.information(self, "成功", "过滤条件已保存")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")
    
    def _load_filter(self) -> None:
        """Load filter configuration from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "加载过滤条件",
            "",
            "JSON文件 (*.json);;所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            filter_group = self._dict_to_filter_group(config)
            self._root_group.set_filter_group(filter_group)
            self._update_preview()
            
            QMessageBox.information(self, "成功", "过滤条件已加载")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载失败: {str(e)}")
    
    def _filter_group_to_dict(self, group: FilterGroup) -> dict:
        """Convert FilterGroup to dictionary for serialization."""
        return {
            "logic": group.logic.value,
            "enabled": group.enabled,
            "conditions": [cond.to_dict() for cond in group.conditions],
            "groups": [
                self._filter_group_to_dict(g) for g in group.groups
            ],
        }
    def _dict_to_filter_group(self, data: dict) -> FilterGroup:
        """Convert dictionary to FilterGroup."""
        group = FilterGroup(
            logic=FilterLogic(data.get("logic", "and")),
            enabled=data.get("enabled", True),
        )
        
        # Add conditions
        for cond_data in data.get("conditions", []):
            try:
                condition = FilterCondition.from_dict(cond_data)
                group.add_condition(condition)
            except (ValueError, KeyError):
                pass
        
        # Add nested groups
        for group_data in data.get("groups", []):
            nested_group = self._dict_to_filter_group(group_data)
            group.add_group(nested_group)
        
        return group
    
    def get_filter_group(self) -> FilterGroup:
        """
        Get the current filter group.
        
        Returns:
            The FilterGroup from the dialog.
        """
        return self._root_group.get_filter_group()
    
    def set_filter_group(self, group: FilterGroup) -> None:
        """
        Set the filter group in the dialog.
        
        Args:
            group: The FilterGroup to load.
        """
        self._root_group.set_filter_group(group)
        self._update_preview()
        