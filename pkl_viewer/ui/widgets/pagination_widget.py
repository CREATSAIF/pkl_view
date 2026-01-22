"""
Pagination Widget module - Widget for data pagination controls.

This module provides the PaginationWidget class that allows users to
navigate through paginated data with page size selection and navigation.
"""

from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QPushButton,
    QSpinBox,
    QFrame,
    QSizePolicy,
)

from pkl_viewer.utils.constants import PAGE_SIZE_OPTIONS, DEFAULT_PAGE_SIZE


class PaginationWidget(QWidget):
    """
    Widget for data pagination controls.
    
    Features:
    - Page size selection dropdown
    - Navigation buttons (first, previous, next, last)
    - Current page / total pages display
    - Jump to page input
    - Total records and current range display
    
    Signals:
        page_changed: Emitted when the page changes (new_page)
        page_size_changed: Emitted when page size changes (new_size)
    """
    
    # Signals
    page_changed = pyqtSignal(int)  # new_page (1-based)
    page_size_changed = pyqtSignal(int)  # new_size
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the pagination widget.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._current_page = 1
        self._total_pages = 1
        self._total_rows = 0
        self._page_size = DEFAULT_PAGE_SIZE
        
        self._setup_ui()
        self._connect_signals()
        self._update_display()
    
    def _setup_ui(self) -> None:
        """Setup the widget UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 2, 5, 2)
        layout.setSpacing(10)
        
        # Page size selector
        self._create_page_size_selector(layout)
        
        # Add separator
        layout.addWidget(self._create_separator())
        
        # Navigation buttons
        self._create_navigation_buttons(layout)
        
        # Add separator
        layout.addWidget(self._create_separator())
        
        # Page info and jump
        self._create_page_info(layout)
        
        # Add separator
        layout.addWidget(self._create_separator())
        
        # Record info
        self._create_record_info(layout)
        
        # Add stretch to push everything to the left
        layout.addStretch()
    
    def _create_separator(self) -> QFrame:
        """Create a vertical separator line."""
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Sunken)
        return separator
    
    def _create_page_size_selector(self, layout: QHBoxLayout) -> None:
        """Create the page size selector."""
        layout.addWidget(QLabel("每页显示:"))
        
        self._page_size_combo = QComboBox()
        self._page_size_combo.setMinimumWidth(70)
        
        for size in PAGE_SIZE_OPTIONS:
            self._page_size_combo.addItem(str(size), size)
        
        # Set default
        default_index = PAGE_SIZE_OPTIONS.index(DEFAULT_PAGE_SIZE) if DEFAULT_PAGE_SIZE in PAGE_SIZE_OPTIONS else 0
        self._page_size_combo.setCurrentIndex(default_index)
        
        layout.addWidget(self._page_size_combo)
        layout.addWidget(QLabel("条"))
    
    def _create_navigation_buttons(self, layout: QHBoxLayout) -> None:
        """Create navigation buttons."""
        # First page button
        self._first_btn = QPushButton("⏮")
        self._first_btn.setToolTip("首页")
        self._first_btn.setFixedWidth(30)
        self._first_btn.setFlat(True)
        layout.addWidget(self._first_btn)
        
        # Previous page button
        self._prev_btn = QPushButton("◀")
        self._prev_btn.setToolTip("上一页")
        self._prev_btn.setFixedWidth(30)
        self._prev_btn.setFlat(True)
        layout.addWidget(self._prev_btn)
        
        # Next page button
        self._next_btn = QPushButton("▶")
        self._next_btn.setToolTip("下一页")
        self._next_btn.setFixedWidth(30)
        self._next_btn.setFlat(True)
        layout.addWidget(self._next_btn)
        
        # Last page button
        self._last_btn = QPushButton("⏭")
        self._last_btn.setToolTip("末页")
        self._last_btn.setFixedWidth(30)
        self._last_btn.setFlat(True)
        layout.addWidget(self._last_btn)
    
    def _create_page_info(self, layout: QHBoxLayout) -> None:
        """Create page info display and jump input."""
        layout.addWidget(QLabel("第"))
        
        # Page number spinbox
        self._page_spinbox = QSpinBox()
        self._page_spinbox.setMinimum(1)
        self._page_spinbox.setMaximum(1)
        self._page_spinbox.setValue(1)
        self._page_spinbox.setMinimumWidth(60)
        layout.addWidget(self._page_spinbox)
        
        # Total pages label
        self._total_pages_label = QLabel("/ 1 页")
        layout.addWidget(self._total_pages_label)
        
        # Go button
        self._go_btn = QPushButton("跳转")
        self._go_btn.setFixedWidth(50)
        layout.addWidget(self._go_btn)
    
    def _create_record_info(self, layout: QHBoxLayout) -> None:
        """Create record count info display."""
        self._record_info_label = QLabel("显示 0-0 / 共 0 条")
        self._record_info_label.setMinimumWidth(150)
        layout.addWidget(self._record_info_label)
    
    def _connect_signals(self) -> None:
        """Connect internal signals."""
        # Page size change
        self._page_size_combo.currentIndexChanged.connect(self._on_page_size_changed)
        
        # Navigation buttons
        self._first_btn.clicked.connect(self._on_first_page)
        self._prev_btn.clicked.connect(self._on_prev_page)
        self._next_btn.clicked.connect(self._on_next_page)
        self._last_btn.clicked.connect(self._on_last_page)
        
        # Go button
        self._go_btn.clicked.connect(self._on_go_to_page)
        
        # Page spinbox enter key
        self._page_spinbox.editingFinished.connect(self._on_go_to_page)
    
    def _update_display(self) -> None:
        """Update the display based on current state."""
        # Update total pages label
        self._total_pages_label.setText(f"/ {self._total_pages} 页")
        
        # Update page spinbox range
        self._page_spinbox.setMaximum(max(1, self._total_pages))
        self._page_spinbox.setValue(self._current_page)
        
        # Update navigation button states
        self._first_btn.setEnabled(self._current_page > 1)
        self._prev_btn.setEnabled(self._current_page > 1)
        self._next_btn.setEnabled(self._current_page < self._total_pages)
        self._last_btn.setEnabled(self._current_page < self._total_pages)
        
        # Update record info
        if self._total_rows > 0:
            start = (self._current_page - 1) * self._page_size + 1
            end = min(self._current_page * self._page_size, self._total_rows)
            self._record_info_label.setText(
                f"显示 {start}-{end} / 共 {self._total_rows} 条"
            )
        else:
            self._record_info_label.setText("显示 0-0 / 共 0 条")
    
    def _on_page_size_changed(self, index: int) -> None:
        """Handle page size combo change."""
        new_size = self._page_size_combo.currentData()
        if new_size and new_size != self._page_size:
            self._page_size = new_size
            self.page_size_changed.emit(new_size)
    
    def _on_first_page(self) -> None:
        """Handle first page button click."""
        if self._current_page != 1:
            self._current_page = 1
            self._update_display()
            self.page_changed.emit(1)
    
    def _on_prev_page(self) -> None:
        """Handle previous page button click."""
        if self._current_page > 1:
            self._current_page -= 1
            self._update_display()
            self.page_changed.emit(self._current_page)
    
    def _on_next_page(self) -> None:
        """Handle next page button click."""
        if self._current_page < self._total_pages:
            self._current_page += 1
            self._update_display()
            self.page_changed.emit(self._current_page)
    
    def _on_last_page(self) -> None:
        """Handle last page button click."""
        if self._current_page != self._total_pages:
            self._current_page = self._total_pages
            self._update_display()
            self.page_changed.emit(self._total_pages)
    
    def _on_go_to_page(self) -> None:
        """Handle go to page action."""
        target_page = self._page_spinbox.value()
        if target_page != self._current_page and 1 <= target_page <= self._total_pages:
            self._current_page = target_page
            self._update_display()
            self.page_changed.emit(target_page)
    
    # =========================================================================
    # Public Methods
    # =========================================================================
    
    def set_page_info(
        self,
        current_page: int,
        total_pages: int,
        total_rows: int,
    ) -> None:
        """
        Set the pagination information.
        
        Args:
            current_page: The current page number (1-based).
            total_pages: The total number of pages.
            total_rows: The total number of rows.
        """
        self._current_page = max(1, current_page)
        self._total_pages = max(1, total_pages)
        self._total_rows = max(0, total_rows)
        self._update_display()
    
    def set_page_size(self, size: int) -> None:
        """
        Set the page size.
        
        Args:
            size: The page size.
        """
        if size in PAGE_SIZE_OPTIONS:
            index = PAGE_SIZE_OPTIONS.index(size)
            self._page_size_combo.setCurrentIndex(index)
            self._page_size = size
    
    def get_current_page(self) -> int:
        """Get the current page number (1-based)."""
        return self._current_page
    
    def get_page_size(self) -> int:
        """Get the current page size."""
        return self._page_size
    
    def get_total_pages(self) -> int:
        """Get the total number of pages."""
        return self._total_pages
    
    def get_total_rows(self) -> int:
        """Get the total number of rows."""
        return self._total_rows
    
    def reset(self) -> None:
        """Reset pagination to initial state."""
        self._current_page = 1
        self._total_pages = 1
        self._total_rows = 0
        self._update_display()
    
    def go_to_page(self, page: int) -> None:
        """
        Go to a specific page.
        
        Args:
            page: The page number (1-based).
        """
        if 1 <= page <= self._total_pages and page != self._current_page:
            self._current_page = page
            self._update_display()
            self.page_changed.emit(page)
    
    def refresh(self) -> None:
        """Refresh the display."""
        self._update_display()