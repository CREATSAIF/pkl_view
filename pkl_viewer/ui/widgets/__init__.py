"""
Widgets module for PKL Viewer application.

This module contains reusable UI widgets including:
- MainToolBar: Main application toolbar
- StatusBar: Status bar with file and data info
- PaginationWidget: Pagination controls for data navigation
- SearchWidget: Search control widget
- ColumnInfoWidget: Column information panel
"""

from pkl_viewer.ui.widgets.toolbar import MainToolBar
from pkl_viewer.ui.widgets.status_bar import StatusBar
from pkl_viewer.ui.widgets.pagination_widget import PaginationWidget
from pkl_viewer.ui.widgets.search_widget import SearchWidget, SearchOptions
from pkl_viewer.ui.widgets.column_info_widget import ColumnInfoWidget

__all__ = [
    "MainToolBar",
    "StatusBar",
    "PaginationWidget",
    "SearchWidget",
    "SearchOptions",
    "ColumnInfoWidget",
]