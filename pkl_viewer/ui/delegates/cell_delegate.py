"""
Cell Delegate module - Custom delegate for DataFrame cells.

This module provides a QStyledItemDelegate implementation that provides
type-specific editors and display formatting for DataFrame cells.
"""

from __future__ import annotations

from typing import Any, Optional

import pandas as pd
import numpy as np

from PyQt5.QtCore import Qt, QModelIndex, QAbstractItemModel, QLocale
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import (
    QStyledItemDelegate,
    QWidget,
    QLineEdit,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QDateTimeEdit,
    QDateEdit,
    QCheckBox,
    QStyleOptionViewItem,
    QApplication,
    QStyle,
)

from pkl_viewer.models.dataframe_model import DataFrameTableModel
from pkl_viewer.utils.constants import (
    DATETIME_DISPLAY_FORMAT,
    DATE_DISPLAY_FORMAT,
    MAX_DISPLAY_STRING_LENGTH,
)


class CellDelegate(QStyledItemDelegate):
    """
    Custom delegate for DataFrame table cells.
    
    This delegate provides:
    - Type-specific editors based on column data type:
      - String: QLineEdit
      - Integer: QSpinBox
      - Float: QDoubleSpinBox
      - Boolean: QComboBox (True/False)
      - DateTime: QDateTimeEdit
      - Date: QDateEdit
    - Custom display formatting (number formatting, date formatting)
    - Null value display handling (gray italic "NULL")
    - Visual indicators for different data types
    """
    
    # Colors for different states
    NULL_COLOR = QColor(128, 128, 128)  # Gray for null values
    NULL_BACKGROUND = QColor(255, 255, 200)  # Light yellow background for null
    MODIFIED_BACKGROUND = QColor(255, 255, 224)  # Light yellow for modified cells
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the cell delegate.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        # Locale for number formatting
        self._locale = QLocale()
    
    # =========================================================================
    # Editor Creation
    # =========================================================================
    
    def createEditor(
        self,
        parent: QWidget,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> Optional[QWidget]:
        """
        Create an appropriate editor widget based on the column data type.
        
        Args:
            parent: The parent widget for the editor.
            option: Style options for the item.
            index: The model index of the item being edited.
            
        Returns:
            The editor widget appropriate for the data type.
        """
        model = index.model()
        if not isinstance(model, DataFrameTableModel):
            return super().createEditor(parent, option, index)
        
        # Get column type
        column = index.column()
        dtype = model.get_column_type(column)
        
        # Create appropriate editor based on type
        if dtype.startswith("int"):
            return self._create_int_editor(parent, dtype)
        elif dtype.startswith("float"):
            return self._create_float_editor(parent)
        elif dtype == "bool":
            return self._create_bool_editor(parent)
        elif dtype.startswith("datetime"):
            return self._create_datetime_editor(parent)
        elif dtype.startswith("date"):
            return self._create_date_editor(parent)
        else:
            # Default to line edit for strings and other types
            return self._create_string_editor(parent)
    
    def _create_string_editor(self, parent: QWidget) -> QLineEdit:
        """Create a string editor."""
        editor = QLineEdit(parent)
        editor.setFrame(True)
        return editor
    
    def _create_int_editor(self, parent: QWidget, dtype: str) -> QSpinBox:
        """Create an integer editor."""
        editor = QSpinBox(parent)
        editor.setFrame(True)
        
        # Set range based on integer type
        if dtype == "int8":
            editor.setRange(-128, 127)
        elif dtype == "int16":
            editor.setRange(-32768, 32767)
        elif dtype == "int32":
            editor.setRange(-2147483648, 2147483647)
        else:  # int64 or default
            # QSpinBox has limited range, use max int32 as practical limit
            editor.setRange(-2147483648, 2147483647)
        
        return editor
    
    def _create_float_editor(self, parent: QWidget) -> QDoubleSpinBox:
        """Create a float editor."""
        editor = QDoubleSpinBox(parent)
        editor.setFrame(True)
        editor.setDecimals(6)
        editor.setRange(-1e15, 1e15)
        editor.setStepType(QDoubleSpinBox.AdaptiveDecimalStepType)
        return editor
    
    def _create_bool_editor(self, parent: QWidget) -> QComboBox:
        """Create a boolean editor."""
        editor = QComboBox(parent)
        editor.addItems(["True", "False", ""])
        editor.setFrame(True)
        return editor
    
    def _create_datetime_editor(self, parent: QWidget) -> QDateTimeEdit:
        """Create a datetime editor."""
        editor = QDateTimeEdit(parent)
        editor.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        editor.setCalendarPopup(True)
        editor.setFrame(True)
        return editor
    
    def _create_date_editor(self, parent: QWidget) -> QDateEdit:
        """Create a date editor."""
        editor = QDateEdit(parent)
        editor.setDisplayFormat("yyyy-MM-dd")
        editor.setCalendarPopup(True)
        editor.setFrame(True)
        return editor
    
    # =========================================================================
    # Editor Data Management
    # =========================================================================
    
    def setEditorData(self, editor: QWidget, index: QModelIndex) -> None:
        """
        Set the editor data from the model.
        
        Args:
            editor: The editor widget.
            index: The model index.
        """
        value = index.model().data(index, Qt.EditRole)
        
        if isinstance(editor, QSpinBox):
            if value is None or (isinstance(value, float) and np.isnan(value)):
                editor.setValue(0)
            else:
                try:
                    editor.setValue(int(value))
                except (ValueError, TypeError):
                    editor.setValue(0)
        
        elif isinstance(editor, QDoubleSpinBox):
            if value is None or (isinstance(value, float) and np.isnan(value)):
                editor.setValue(0.0)
            else:
                try:
                    editor.setValue(float(value))
                except (ValueError, TypeError):
                    editor.setValue(0.0)
        
        elif isinstance(editor, QComboBox):
            if value is None or value == "":
                editor.setCurrentIndex(2)  # Empty
            elif value is True or str(value).lower() == "true":
                editor.setCurrentIndex(0)  # True
            else:
                editor.setCurrentIndex(1)  # False
        
        elif isinstance(editor, QDateTimeEdit):
            if value is None or value == "":
                editor.setDateTime(editor.minimumDateTime())
            elif isinstance(value, pd.Timestamp):
                editor.setDateTime(value.to_pydatetime())
            elif isinstance(value, str):
                try:
                    dt = pd.to_datetime(value)
                    editor.setDateTime(dt.to_pydatetime())
                except:
                    editor.setDateTime(editor.minimumDateTime())
            else:
                editor.setDateTime(editor.minimumDateTime())
        
        elif isinstance(editor, QDateEdit):
            if value is None or value == "":
                editor.setDate(editor.minimumDate())
            elif isinstance(value, pd.Timestamp):
                editor.setDate(value.date())
            elif isinstance(value, str):
                try:
                    dt = pd.to_datetime(value)
                    editor.setDate(dt.date())
                except:
                    editor.setDate(editor.minimumDate())
            else:
                editor.setDate(editor.minimumDate())
        
        elif isinstance(editor, QLineEdit):
            if value is None:
                editor.setText("")
            else:
                editor.setText(str(value))
        
        else:
            super().setEditorData(editor, index)
    
    def setModelData(
        self,
        editor: QWidget,
        model: QAbstractItemModel,
        index: QModelIndex,
    ) -> None:
        """
        Set the model data from the editor.
        
        Args:
            editor: The editor widget.
            model: The data model.
            index: The model index.
        """
        if isinstance(editor, QSpinBox):
            value = editor.value()
        
        elif isinstance(editor, QDoubleSpinBox):
            value = editor.value()
        
        elif isinstance(editor, QComboBox):
            text = editor.currentText()
            if text == "True":
                value = True
            elif text == "False":
                value = False
            else:
                value = None
        
        elif isinstance(editor, QDateTimeEdit):
            value = pd.Timestamp(editor.dateTime().toPyDateTime())
        
        elif isinstance(editor, QDateEdit):
            value = pd.Timestamp(editor.date().toPyDate())
        
        elif isinstance(editor, QLineEdit):
            value = editor.text()
            if value == "":
                value = None
        
        else:
            super().setModelData(editor, model, index)
            return
        
        model.setData(index, value, Qt.EditRole)
    
    def updateEditorGeometry(
        self,
        editor: QWidget,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        """
        Update the editor geometry to fit the cell.
        
        Args:
            editor: The editor widget.
            option: Style options.
            index: The model index.
        """
        editor.setGeometry(option.rect)
    
    # =========================================================================
    # Display Formatting
    # =========================================================================
    
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        """
        Paint the cell with custom formatting.
        
        Args:
            painter: The painter to use.
            option: Style options for the item.
            index: The model index.
        """
        # Get the value
        value = index.model().data(index, Qt.DisplayRole)
        
        # Check if value is null
        is_null = self._is_null_value(value, index)
        
        # Initialize style option
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        
        # Draw background
        painter.save()
        
        if is_null:
            # Draw null value with special styling
            self._paint_null_cell(painter, opt, index)
        else:
            # Draw normal cell
            super().paint(painter, option, index)
        
        painter.restore()
    
    def _is_null_value(self, value: Any, index: QModelIndex) -> bool:
        """Check if a value should be considered null."""
        if value is None:
            return True
        if isinstance(value, str) and value == "":
            return True
        if isinstance(value, float) and np.isnan(value):
            return True
        return False
    
    def _paint_null_cell(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        """Paint a cell with null value."""
        # Draw background
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
            text_color = option.palette.highlightedText().color()
        else:
            painter.fillRect(option.rect, self.NULL_BACKGROUND)
            text_color = self.NULL_COLOR
        
        # Draw "NULL" text in italic
        painter.setPen(QPen(text_color))
        font = painter.font()
        font.setItalic(True)
        painter.setFont(font)
        
        # Draw text
        text_rect = option.rect.adjusted(4, 0, -4, 0)
        painter.drawText(
            text_rect,
            Qt.AlignLeft | Qt.AlignVCenter,
            "NULL"
        )
    
    def displayText(self, value: Any, locale: QLocale) -> str:
        """
        Format the display text for a value.
        
        Args:
            value: The value to format.
            locale: The locale to use for formatting.
            
        Returns:
            Formatted string representation.
        """
        if value is None:
            return ""
        
        if isinstance(value, float):
            if np.isnan(value):
                return ""
            # Format with thousand separators and appropriate decimals
            return locale.toString(value, 'g', 6)
        
        if isinstance(value, int):
            return locale.toString(value)
        
        if isinstance(value, bool):
            return "True" if value else "False"
        
        if isinstance(value, pd.Timestamp):
            return value.strftime(DATETIME_DISPLAY_FORMAT)
        
        # Default string conversion
        text = str(value)
        if len(text) > MAX_DISPLAY_STRING_LENGTH:
            text = text[:MAX_DISPLAY_STRING_LENGTH - 3] + "..."
        return text
    
    # =========================================================================
    # Size Hints
    # =========================================================================
    
    def sizeHint(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> 'QSize':
        """
        Get the size hint for a cell.
        
        Args:
            option: Style options.
            index: The model index.
            
        Returns:
            The recommended size for the cell.
        """
        size = super().sizeHint(option, index)
        # Ensure minimum height
        if size.height() < 25:
            size.setHeight(25)
        return size