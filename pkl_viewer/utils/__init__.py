"""
Utils module - Contains utility functions and constants.

This module provides constants, helper functions, validators,
and other utility components used throughout the application.
"""

from pkl_viewer.utils.constants import (
    PAGE_SIZE_OPTIONS,
    DEFAULT_PAGE_SIZE,
    SUPPORTED_DATA_TYPES,
    FILTER_OPERATORS,
    MAX_UNDO_HISTORY,
    BACKUP_RETENTION_COUNT,
    SUPPORTED_COMPRESSION,
)

from pkl_viewer.utils.shortcuts import (
    ShortcutManager,
    ShortcutCategory,
    ShortcutInfo,
    get_shortcut_manager,
)

__all__ = [
    "PAGE_SIZE_OPTIONS",
    "DEFAULT_PAGE_SIZE",
    "SUPPORTED_DATA_TYPES",
    "FILTER_OPERATORS",
    "MAX_UNDO_HISTORY",
    "BACKUP_RETENTION_COUNT",
    "SUPPORTED_COMPRESSION",
    "ShortcutManager",
    "ShortcutCategory",
    "ShortcutInfo",
    "get_shortcut_manager",
]