"""
Sort Dialog module - Multi-column sort dialog.

This module provides a dialog for creating and managing multi-column
sort configurations with drag-and-drop priority adjustment.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from PyQt5.QtCore import Qt, pyqtSignal, QMimeData
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QLabel,
    QComboBox,
    QPushButton,
    QFrame,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QMessageBox,
    QSizePolicy,
)
from PyQt5.QtGui import QDrag, QIcon

from pkl_viewer.core.data_manager import DataManager


class SortDirection(Enum):
    """Sort direction enumeration."""
    ASCENDING = "asc"
    DESCENDING = "desc"
    
    @classmethod
    def get_display_name(cls, direction: "SortDirection") -> str:
        """Get display name for sort direction."""
        return "升序 (A→Z, 1→9)" if direction == cls.ASCENDING else "降序 (Z→A, 9→1)"
    
    @classmethod
    def get_icon_text(cls, direction: "SortDirection") -> str:
        """Get icon text for sort direction."""
        return "↑" if direction == cls.ASCENDING else "↓"


@dataclass
class SortCondition:
    """
    Represents a single sort condition.
    
    Attributes:
        column: The column name to sort by.
        direction: The sort direction (ascending/descending).
    """
    column: str
    direction: SortDirection
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "column": self.column,
            "direction": self.direction.value,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SortCondition":
        """Create from dictionary."""
        return cls(
            column=data["column"],
            direction=SortDirection(data["direction"]),
        )


class SortItemWidget(QFrame):
    """
    Widget representing a single sort condition in the list.
    
    Signals:
        direction_changed: Emitted when sort direction is changed.
        remove_requested: Emitted when remove button is clicked.
    """
    
    direction_changed = pyqtSignal()
    remove_requested = pyqtSignal(object)  # self
    
    def __init__(
        self,
        column: str,
        direction: SortDirection = SortDirection.ASCENDING,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the sort item widget.
        
        Args:
            column: The column name.
            direction: Initial sort direction.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._column = column
        self._direction = direction
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the UI components."""
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setStyleSheet("""
            SortItemWidget {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 4px;
            }
            SortItemWidget:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)
        
        # Drag handle
        self._drag_handle = QLabel("⋮⋮")
        self._drag_handle.setStyleSheet("""
            color: #6c757d;
            font-size: 14px;
            padding: 0 4px;
        """)
        self._drag_handle.setCursor(Qt.OpenHandCursor)
        self._drag_handle.setToolTip("拖拽调整排序优先级")
        layout.addWidget(self._drag_handle)
        
        # Priority indicator
        self._priority_label = QLabel("1")
        self._priority_label.setStyleSheet("""
            background-color: #007bff;
            color: white;
            font-weight: bold;
            padding: 2px 8px;
            border-radius: 10px;
            min-width: 20px;
        """)
        self._priority_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._priority_label)
        
        # Column name
        self._column_label = QLabel(self._column)
        self._column_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self._column_label, 1)
        
        # Direction toggle button
        self._direction_btn = QPushButton()
        self._direction_btn.setFixedWidth(120)
        self._update_direction_button()
        layout.addWidget(self._direction_btn)
        
        # Remove button
        self._remove_btn = QPushButton("×")
        self._remove_btn.setFixedSize(24, 24)
        self._remove_btn.setStyleSheet("""
            QPushButton {
                color: #dc3545;
                font-weight: bold;
                font-size: 16px;
                border: none;
                border-radius: 12px;
            }
            QPushButton:hover {
                background-color: #dc3545;
                color: white;
            }
        """)
        self._remove_btn.setToolTip("移除此排序条件")
        layout.addWidget(self._remove_btn)
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        self._direction_btn.clicked.connect(self._toggle_direction)
        self._remove_btn.clicked.connect(lambda: self.remove_requested.emit(self))
    
    def _update_direction_button(self) -> None:
        """Update direction button text and style."""
        icon_text = SortDirection.get_icon_text(self._direction)
        display_name = SortDirection.get_display_name(self._direction)
        self._direction_btn.setText(f"{icon_text} {display_name}")
        
        if self._direction == SortDirection.ASCENDING:
            self._direction_btn.setStyleSheet("""
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
            """)
        else:
            self._direction_btn.setStyleSheet("""
                QPushButton {
                    background-color: #fd7e14;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #e96b02;
                }
            """)
    
    def _toggle_direction(self) -> None:
        """Toggle sort direction."""
        if self._direction == SortDirection.ASCENDING:
            self._direction = SortDirection.DESCENDING
        else:
            self._direction = SortDirection.ASCENDING
        
        self._update_direction_button()
        self.direction_changed.emit()
    
    def set_priority(self, priority: int) -> None:
        """Set the priority number display."""
        self._priority_label.setText(str(priority))
    
    @property
    def column(self) -> str:
        """Get the column name."""
        return self._column
    
    @property
    def direction(self) -> SortDirection:
        """Get the sort direction."""
        return self._direction
    
    @direction.setter
    def direction(self, value: SortDirection) -> None:
        """Set the sort direction."""
        self._direction = value
        self._update_direction_button()
    
    def get_sort_condition(self) -> SortCondition:
        """Get the sort condition from this widget."""
        return SortCondition(column=self._column, direction=self._direction)


class SortListWidget(QListWidget):
    """
    Custom list widget with drag-and-drop support for sort items.
    
    Signals:
        order_changed: Emitted when item order changes.
    """
    
    order_changed = pyqtSignal()
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Initialize the sort list widget."""
        super().__init__(parent)
        
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        
        self.setStyleSheet("""
            QListWidget {
                border: 1px solid #dee2e6;
                border-radius: 4px;
                background-color: white;
            }
            QListWidget::item {
                padding: 2px;
                border: none;
            }
            QListWidget::item:selected {
                background-color: transparent;
            }
        """)
    
    def dropEvent(self, event) -> None:
        """Handle drop event."""
        super().dropEvent(event)
        self.order_changed.emit()


class SortDialog(QDialog):
    """
    Multi-column sort dialog.
    
    Features:
    - Add multiple sort conditions
    - Drag-and-drop priority adjustment
    - Toggle sort direction (ascending/descending)
    - Preview sort effect
    - Clear all sorts
    
    Signals:
        sort_applied: Emitted when sort is applied with list of (column, direction) tuples.
        sort_cleared: Emitted when sort is cleared.
    """
    
    sort_applied = pyqtSignal(list)  # List[Tuple[str, str]]
    sort_cleared = pyqtSignal()
    
    def __init__(
        self,
        data_manager: DataManager,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the sort dialog.
        
        Args:
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._data_manager = data_manager
        self._columns: List[str] = []
        self._sort_items: List[SortItemWidget] = []
        
        self._load_columns()
        self._setup_ui()
        self._connect_signals()
    
    def _load_columns(self) -> None:
        """Load column names from data manager."""
        df = self._data_manager.get_dataframe()
        if df is not None:
            self._columns = list(df.columns.astype(str))
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("多列排序")
        self.setMinimumSize(600, 500)
        self.resize(700, 550)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Header
        header_label = QLabel(
            "添加排序条件并拖拽调整优先级。排序将按从上到下的顺序依次应用。"
        )
        header_label.setWordWrap(True)
        header_label.setStyleSheet("color: #666; margin-bottom: 8px;")
        layout.addWidget(header_label)
        
        # Add sort condition section
        add_group = QGroupBox("添加排序条件")
        add_layout = QHBoxLayout(add_group)
        
        add_layout.addWidget(QLabel("选择列:"))
        
        self._column_combo = QComboBox()
        self._column_combo.setMinimumWidth(200)
        self._update_available_columns()
        add_layout.addWidget(self._column_combo, 1)
        
        add_layout.addWidget(QLabel("排序方向:"))
        
        self._direction_combo = QComboBox()
        self._direction_combo.addItem(
            SortDirection.get_display_name(SortDirection.ASCENDING),
            SortDirection.ASCENDING
        )
        self._direction_combo.addItem(
            SortDirection.get_display_name(SortDirection.DESCENDING),
            SortDirection.DESCENDING
        )
        add_layout.addWidget(self._direction_combo)
        
        self._add_btn = QPushButton("添加")
        self._add_btn.clicked.connect(self._add_sort_condition)
        add_layout.addWidget(self._add_btn)
        
        layout.addWidget(add_group)
        
        # Sort conditions list
        list_group = QGroupBox("排序条件 (拖拽调整优先级)")
        list_layout = QVBoxLayout(list_group)
        
        self._sort_list = SortListWidget()
        self._sort_list.setMinimumHeight(200)
        list_layout.addWidget(self._sort_list)
        
        # List action buttons
        list_actions = QHBoxLayout()
        
        self._move_up_btn = QPushButton("↑ 上移")
        self._move_up_btn.clicked.connect(self._move_up)
        list_actions.addWidget(self._move_up_btn)
        
        self._move_down_btn = QPushButton("↓ 下移")
        self._move_down_btn.clicked.connect(self._move_down)
        list_actions.addWidget(self._move_down_btn)
        
        list_actions.addStretch()
        
        self._clear_all_btn = QPushButton("清除所有")
        self._clear_all_btn.setStyleSheet("color: #dc3545;")
        self._clear_all_btn.clicked.connect(self._clear_all)
        list_actions.addWidget(self._clear_all_btn)
        
        list_layout.addLayout(list_actions)
        layout.addWidget(list_group, 1)
        
        # Preview section
        preview_group = QGroupBox("预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self._preview_label = QLabel("排序顺序: (无)")
        self._preview_label.setStyleSheet("font-family: monospace;")
        preview_layout.addWidget(self._preview_label)
        
        layout.addWidget(preview_group)
        
        # Dialog buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self._cancel_btn = QPushButton("取消")
        self._cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._cancel_btn)
        
        self._apply_btn = QPushButton("应用排序")
        self._apply_btn.setDefault(True)
        self._apply_btn.clicked.connect(self._apply_sort)
        button_layout.addWidget(self._apply_btn)
        
        layout.addLayout(button_layout)
    
    def _connect_signals(self) -> None:
        """Connect dialog signals."""
        self._sort_list.order_changed.connect(self._on_order_changed)
    
    def _update_available_columns(self) -> None:
        """Update the column combo box with available columns."""
        self._column_combo.clear()
        
        # Get columns already used in sort
        used_columns = {item.column for item in self._sort_items}
        
        # Add available columns
        available = [col for col in self._columns if col not in used_columns]
        
        if available:
            self._column_combo.addItems(available)
            self._add_btn.setEnabled(True)
        else:
            self._column_combo.addItem("(所有列已添加)")
            self._add_btn.setEnabled(False)
    
    def _add_sort_condition(self) -> None:
        """Add a new sort condition."""
        column = self._column_combo.currentText()
        if not column or column == "(所有列已添加)":
            return
        
        direction = self._direction_combo.currentData()
        if direction is None:
            direction = SortDirection.ASCENDING
        
        # Create sort item widget
        item_widget = SortItemWidget(column, direction)
        item_widget.direction_changed.connect(self._update_preview)
        item_widget.remove_requested.connect(self._remove_sort_item)
        
        # Add to list
        list_item = QListWidgetItem(self._sort_list)
        list_item.setSizeHint(item_widget.sizeHint())
        self._sort_list.addItem(list_item)
        self._sort_list.setItemWidget(list_item, item_widget)
        
        self._sort_items.append(item_widget)
        
        # Update UI
        self._update_priorities()
        self._update_available_columns()
        self._update_preview()
    
    def _remove_sort_item(self, item_widget: SortItemWidget) -> None:
        """Remove a sort item."""
        if item_widget not in self._sort_items:
            return
        
        # Find and remove list item
        for i in range(self._sort_list.count()):
            list_item = self._sort_list.item(i)
            if self._sort_list.itemWidget(list_item) == item_widget:
                self._sort_list.takeItem(i)
                break
        
        self._sort_items.remove(item_widget)
        item_widget.deleteLater()
        
        # Update UI
        self._update_priorities()
        self._update_available_columns()
        self._update_preview()
    
    def _on_order_changed(self) -> None:
        """Handle order change from drag-and-drop."""
        # Rebuild sort items list based on new order
        new_items = []
        for i in range(self._sort_list.count()):
            list_item = self._sort_list.item(i)
            widget = self._sort_list.itemWidget(list_item)
            if widget and isinstance(widget, SortItemWidget):
                new_items.append(widget)
        
        self._sort_items = new_items
        self._update_priorities()
        self._update_preview()
    
    def _update_priorities(self) -> None:
        """Update priority numbers for all items."""
        for i, item in enumerate(self._sort_items):
            item.set_priority(i + 1)
    
    def _move_up(self) -> None:
        """Move selected item up."""
        current_row = self._sort_list.currentRow()
        if current_row > 0:
            item = self._sort_list.takeItem(current_row)
            self._sort_list.insertItem(current_row - 1, item)
            self._sort_list.setCurrentRow(current_row - 1)
            self._on_order_changed()
    
    def _move_down(self) -> None:
        """Move selected item down."""
        current_row = self._sort_list.currentRow()
        if current_row < self._sort_list.count() - 1:
            item = self._sort_list.takeItem(current_row)
            self._sort_list.insertItem(current_row + 1, item)
            self._sort_list.setCurrentRow(current_row + 1)
            self._on_order_changed()
    
    def _clear_all(self) -> None:
        """Clear all sort conditions."""
        if not self._sort_items:
            return
        
        reply = QMessageBox.question(
            self,
            "确认清除",
            "确定要清除所有排序条件吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self._sort_list.clear()
            for item in self._sort_items:
                item.deleteLater()
            self._sort_items.clear()
            
            self._update_available_columns()
            self._update_preview()
            self.sort_cleared.emit()
    
    def _update_preview(self) -> None:
        """Update the sort preview."""
        if not self._sort_items:
            self._preview_label.setText("排序顺序: (无)")
            return
        
        preview_parts = []
        for i, item in enumerate(self._sort_items):
            icon = SortDirection.get_icon_text(item.direction)
            preview_parts.append(f"{i + 1}. {item.column} {icon}")
        
        self._preview_label.setText("排序顺序: " + " → ".join(preview_parts))
    
    def _apply_sort(self) -> None:
        """Apply the sort and close dialog."""
        sort_conditions = self.get_sort_conditions()
        
        # Convert to list of tuples for signal
        sort_list = [
            (cond.column, cond.direction.value)
            for cond in sort_conditions
        ]
        
        self.sort_applied.emit(sort_list)
        self.accept()
    
    def get_sort_conditions(self) -> List[SortCondition]:
        """
        Get the list of sort conditions.
        
        Returns:
            List of SortCondition objects in priority order.
        """
        return [item.get_sort_condition() for item in self._sort_items]
    
    def set_sort_conditions(self, conditions: List[SortCondition]) -> None:
        """
        Set the sort conditions.
        
        Args:
            conditions: List of SortCondition objects.
        """
        # Clear existing
        self._sort_list.clear()
        for item in self._sort_items:
            item.deleteLater()
        self._sort_items.clear()
        
        # Add new conditions
        for cond in conditions:
            if cond.column in self._columns:
                item_widget = SortItemWidget(cond.column, cond.direction)
                item_widget.direction_changed.connect(self._update_preview)
                item_widget.remove_requested.connect(self._remove_sort_item)
                
                list_item = QListWidgetItem(self._sort_list)
                list_item.setSizeHint(item_widget.sizeHint())
                self._sort_list.addItem(list_item)
                self._sort_list.setItemWidget(list_item, item_widget)
                
                self._sort_items.append(item_widget)
        
        self._update_priorities()
        self._update_available_columns()
        self._update_preview()