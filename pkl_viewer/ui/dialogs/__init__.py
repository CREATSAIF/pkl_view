"""
Dialogs module for PKL Viewer application.

This module contains dialog windows including:
- AboutDialog: About application dialog
- AddRowDialog: Dialog for adding new rows
- AddColumnDialog: Dialog for adding new columns
- EditCellDialog: Dialog for editing cell values
- FilterDialog: Advanced filter dialog
- SortDialog: Multi-column sort dialog
- ExportDialog: Data export dialog
- StatisticsDialog: Data statistics dialog
- SQLQueryDialog: SQL query dialog
- FindReplaceDialog: Find and replace dialog
- BatchTransformDialog: Batch transformation dialog
- HelpDialog: Help and documentation dialog
- ShortcutsDialog: Keyboard shortcuts dialog
"""

from pkl_viewer.ui.dialogs.about_dialog import AboutDialog
from pkl_viewer.ui.dialogs.add_row_dialog import AddRowDialog
from pkl_viewer.ui.dialogs.add_column_dialog import AddColumnDialog
from pkl_viewer.ui.dialogs.edit_cell_dialog import EditCellDialog
from pkl_viewer.ui.dialogs.filter_dialog import FilterDialog
from pkl_viewer.ui.dialogs.sort_dialog import SortDialog
from pkl_viewer.ui.dialogs.export_dialog import ExportDialog
from pkl_viewer.ui.dialogs.statistics_dialog import StatisticsDialog
from pkl_viewer.ui.dialogs.sql_query_dialog import SQLQueryDialog
from pkl_viewer.ui.dialogs.find_replace_dialog import FindReplaceDialog
from pkl_viewer.ui.dialogs.batch_transform_dialog import BatchTransformDialog
from pkl_viewer.ui.dialogs.help_dialog import HelpDialog, ShortcutsDialog

__all__ = [
    "AboutDialog",
    "AddRowDialog",
    "AddColumnDialog",
    "EditCellDialog",
    "FilterDialog",
    "SortDialog",
    "ExportDialog",
    "StatisticsDialog",
    "SQLQueryDialog",
    "FindReplaceDialog",
    "BatchTransformDialog",
    "HelpDialog",
    "ShortcutsDialog",
]