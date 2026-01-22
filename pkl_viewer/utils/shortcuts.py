"""
Shortcuts module - Keyboard shortcut management.

This module provides the ShortcutManager class that manages all keyboard
shortcuts in the application, including shortcut definitions, mapping,
and conflict detection.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Callable, Set

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import QAction, QWidget, QShortcut


class ShortcutCategory(Enum):
    """Categories for organizing shortcuts."""
    FILE = "文件操作"
    EDIT = "编辑操作"
    DATA = "数据操作"
    NAVIGATION = "导航"
    VIEW = "视图"
    TOOLS = "工具"
    HELP = "帮助"


@dataclass
class ShortcutInfo:
    """
    Information about a keyboard shortcut.
    
    Attributes:
        key: The unique identifier for the shortcut.
        sequence: The key sequence (e.g., "Ctrl+S").
        description: Human-readable description of the action.
        category: The category this shortcut belongs to.
        is_customizable: Whether the user can customize this shortcut.
    """
    key: str
    sequence: str
    description: str
    category: ShortcutCategory
    is_customizable: bool = True


class ShortcutManager:
    """
    Manages keyboard shortcuts for the application.
    
    This class provides:
    - Centralized shortcut definitions
    - Shortcut mapping and lookup
    - Conflict detection
    - Support for custom shortcuts (optional)
    
    Attributes:
        shortcuts: Dictionary of all registered shortcuts.
    """
    
    # Default shortcut definitions
    DEFAULT_SHORTCUTS: Dict[str, ShortcutInfo] = {
        # File operations
        "file.new": ShortcutInfo(
            "file.new", "Ctrl+N", "新建", ShortcutCategory.FILE
        ),
        "file.open": ShortcutInfo(
            "file.open", "Ctrl+O", "打开", ShortcutCategory.FILE
        ),
        "file.save": ShortcutInfo(
            "file.save", "Ctrl+S", "保存", ShortcutCategory.FILE
        ),
        "file.save_as": ShortcutInfo(
            "file.save_as", "Ctrl+Shift+S", "另存为", ShortcutCategory.FILE
        ),
        "file.close": ShortcutInfo(
            "file.close", "Ctrl+W", "关闭", ShortcutCategory.FILE
        ),
        "file.exit": ShortcutInfo(
            "file.exit", "Ctrl+Q", "退出", ShortcutCategory.FILE
        ),
        
        # Edit operations
        "edit.undo": ShortcutInfo(
            "edit.undo", "Ctrl+Z", "撤销", ShortcutCategory.EDIT
        ),
        "edit.redo": ShortcutInfo(
            "edit.redo", "Ctrl+Y", "重做", ShortcutCategory.EDIT
        ),
        "edit.redo_alt": ShortcutInfo(
            "edit.redo_alt", "Ctrl+Shift+Z", "重做（备用）", ShortcutCategory.EDIT
        ),
        "edit.cut": ShortcutInfo(
            "edit.cut", "Ctrl+X", "剪切", ShortcutCategory.EDIT
        ),
        "edit.copy": ShortcutInfo(
            "edit.copy", "Ctrl+C", "复制", ShortcutCategory.EDIT
        ),
        "edit.paste": ShortcutInfo(
            "edit.paste", "Ctrl+V", "粘贴", ShortcutCategory.EDIT
        ),
        "edit.delete": ShortcutInfo(
            "edit.delete", "Delete", "删除", ShortcutCategory.EDIT
        ),
        "edit.select_all": ShortcutInfo(
            "edit.select_all", "Ctrl+A", "全选", ShortcutCategory.EDIT
        ),
        "edit.find": ShortcutInfo(
            "edit.find", "Ctrl+F", "查找", ShortcutCategory.EDIT
        ),
        "edit.find_replace": ShortcutInfo(
            "edit.find_replace", "Ctrl+H", "查找替换", ShortcutCategory.EDIT
        ),
        
        # Data operations
        "data.add_row": ShortcutInfo(
            "data.add_row", "Ctrl+Shift+N", "添加行", ShortcutCategory.DATA
        ),
        "data.delete_row": ShortcutInfo(
            "data.delete_row", "Ctrl+Shift+D", "删除行", ShortcutCategory.DATA
        ),
        "data.add_column": ShortcutInfo(
            "data.add_column", "Ctrl+Shift+C", "添加列", ShortcutCategory.DATA
        ),
        "data.refresh": ShortcutInfo(
            "data.refresh", "F5", "刷新", ShortcutCategory.DATA
        ),
        "data.filter": ShortcutInfo(
            "data.filter", "Ctrl+Shift+F", "过滤", ShortcutCategory.DATA
        ),
        "data.sort": ShortcutInfo(
            "data.sort", "Ctrl+Shift+O", "排序", ShortcutCategory.DATA
        ),
        
        # Navigation
        "nav.goto_row": ShortcutInfo(
            "nav.goto_row", "Ctrl+G", "跳转到行", ShortcutCategory.NAVIGATION
        ),
        "nav.goto_start": ShortcutInfo(
            "nav.goto_start", "Ctrl+Home", "跳转到开头", ShortcutCategory.NAVIGATION
        ),
        "nav.goto_end": ShortcutInfo(
            "nav.goto_end", "Ctrl+End", "跳转到结尾", ShortcutCategory.NAVIGATION
        ),
        "nav.page_up": ShortcutInfo(
            "nav.page_up", "Page Up", "上一页", ShortcutCategory.NAVIGATION
        ),
        "nav.page_down": ShortcutInfo(
            "nav.page_down", "Page Down", "下一页", ShortcutCategory.NAVIGATION
        ),
        "nav.next_match": ShortcutInfo(
            "nav.next_match", "F3", "下一个匹配", ShortcutCategory.NAVIGATION
        ),
        "nav.prev_match": ShortcutInfo(
            "nav.prev_match", "Shift+F3", "上一个匹配", ShortcutCategory.NAVIGATION
        ),
        
        # View
        "view.statistics": ShortcutInfo(
            "view.statistics", "Ctrl+Shift+S", "统计信息", ShortcutCategory.VIEW
        ),
        "view.fullscreen": ShortcutInfo(
            "view.fullscreen", "F11", "全屏切换", ShortcutCategory.VIEW
        ),
        "view.zoom_in": ShortcutInfo(
            "view.zoom_in", "Ctrl++", "放大", ShortcutCategory.VIEW
        ),
        "view.zoom_out": ShortcutInfo(
            "view.zoom_out", "Ctrl+-", "缩小", ShortcutCategory.VIEW
        ),
        "view.zoom_reset": ShortcutInfo(
            "view.zoom_reset", "Ctrl+0", "重置缩放", ShortcutCategory.VIEW
        ),
        
        # Tools
        "tools.sql_query": ShortcutInfo(
            "tools.sql_query", "Ctrl+Shift+Q", "SQL查询", ShortcutCategory.TOOLS
        ),
        "tools.batch_ops": ShortcutInfo(
            "tools.batch_ops", "Ctrl+Shift+B", "批量操作", ShortcutCategory.TOOLS
        ),
        
        # Help
        "help.help": ShortcutInfo(
            "help.help", "F1", "帮助", ShortcutCategory.HELP
        ),
        "help.shortcuts": ShortcutInfo(
            "help.shortcuts", "Ctrl+/", "快捷键列表", ShortcutCategory.HELP
        ),
    }
    
    _instance: Optional['ShortcutManager'] = None
    
    @classmethod
    def instance(cls) -> 'ShortcutManager':
        """
        Get the singleton instance of ShortcutManager.
        
        Returns:
            The ShortcutManager instance.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize the ShortcutManager."""
        # Copy default shortcuts
        self._shortcuts: Dict[str, ShortcutInfo] = dict(self.DEFAULT_SHORTCUTS)
        
        # Custom shortcuts (user overrides)
        self._custom_shortcuts: Dict[str, str] = {}
        
        # Registered actions
        self._actions: Dict[str, QAction] = {}
        
        # Registered shortcuts
        self._qshortcuts: Dict[str, QShortcut] = {}
    
    def get_shortcut(self, key: str) -> Optional[ShortcutInfo]:
        """
        Get shortcut information by key.
        
        Args:
            key: The shortcut key identifier.
            
        Returns:
            ShortcutInfo if found, None otherwise.
        """
        return self._shortcuts.get(key)
    
    def get_sequence(self, key: str) -> Optional[str]:
        """
        Get the key sequence for a shortcut.
        
        Args:
            key: The shortcut key identifier.
            
        Returns:
            The key sequence string if found, None otherwise.
        """
        # Check custom shortcuts first
        if key in self._custom_shortcuts:
            return self._custom_shortcuts[key]
        
        shortcut = self._shortcuts.get(key)
        if shortcut:
            return shortcut.sequence
        return None
    
    def get_key_sequence(self, key: str) -> Optional[QKeySequence]:
        """
        Get the QKeySequence for a shortcut.
        
        Args:
            key: The shortcut key identifier.
            
        Returns:
            QKeySequence if found, None otherwise.
        """
        sequence = self.get_sequence(key)
        if sequence:
            return QKeySequence(sequence)
        return None
    
    def set_custom_shortcut(self, key: str, sequence: str) -> bool:
        """
        Set a custom shortcut sequence.
        
        Args:
            key: The shortcut key identifier.
            sequence: The new key sequence.
            
        Returns:
            True if successful, False if there's a conflict.
        """
        if key not in self._shortcuts:
            return False
        
        shortcut = self._shortcuts[key]
        if not shortcut.is_customizable:
            return False
        
        # Check for conflicts
        if self._has_conflict(key, sequence):
            return False
        
        self._custom_shortcuts[key] = sequence
        
        # Update registered action if exists
        if key in self._actions:
            self._actions[key].setShortcut(QKeySequence(sequence))
        
        return True
    
    def reset_shortcut(self, key: str) -> bool:
        """
        Reset a shortcut to its default value.
        
        Args:
            key: The shortcut key identifier.
            
        Returns:
            True if successful, False otherwise.
        """
        if key in self._custom_shortcuts:
            del self._custom_shortcuts[key]
            
            # Update registered action if exists
            if key in self._actions:
                shortcut = self._shortcuts.get(key)
                if shortcut:
                    self._actions[key].setShortcut(QKeySequence(shortcut.sequence))
            
            return True
        return False
    
    def reset_all_shortcuts(self) -> None:
        """Reset all shortcuts to their default values."""
        self._custom_shortcuts.clear()
        
        # Update all registered actions
        for key, action in self._actions.items():
            shortcut = self._shortcuts.get(key)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut.sequence))
    
    def _has_conflict(self, key: str, sequence: str) -> bool:
        """
        Check if a key sequence conflicts with existing shortcuts.
        
        Args:
            key: The shortcut key to exclude from conflict check.
            sequence: The key sequence to check.
            
        Returns:
            True if there's a conflict, False otherwise.
        """
        for shortcut_key, shortcut_info in self._shortcuts.items():
            if shortcut_key == key:
                continue
            
            # Check custom shortcuts first
            existing_sequence = self._custom_shortcuts.get(
                shortcut_key, shortcut_info.sequence
            )
            
            if existing_sequence.lower() == sequence.lower():
                return True
        
        return False
    
    def get_conflicts(self) -> List[tuple]:
        """
        Get all shortcut conflicts.
        
        Returns:
            List of tuples (key1, key2, sequence) for conflicting shortcuts.
        """
        conflicts = []
        sequences_seen: Dict[str, str] = {}
        
        for key, shortcut in self._shortcuts.items():
            sequence = self._custom_shortcuts.get(key, shortcut.sequence).lower()
            
            if sequence in sequences_seen:
                conflicts.append((sequences_seen[sequence], key, sequence))
            else:
                sequences_seen[sequence] = key
        
        return conflicts
    
    def register_action(self, key: str, action: QAction) -> None:
        """
        Register a QAction with a shortcut.
        
        Args:
            key: The shortcut key identifier.
            action: The QAction to register.
        """
        self._actions[key] = action
        
        sequence = self.get_sequence(key)
        if sequence:
            action.setShortcut(QKeySequence(sequence))
    
    def create_shortcut(
        self,
        key: str,
        parent: QWidget,
        callback: Callable[[], None],
    ) -> Optional[QShortcut]:
        """
        Create a QShortcut for a shortcut key.
        
        Args:
            key: The shortcut key identifier.
            parent: The parent widget.
            callback: The callback function to execute.
            
        Returns:
            The created QShortcut or None if key not found.
        """
        sequence = self.get_key_sequence(key)
        if sequence is None:
            return None
        
        shortcut = QShortcut(sequence, parent)
        shortcut.activated.connect(callback)
        
        self._qshortcuts[key] = shortcut
        
        return shortcut
    
    def get_shortcuts_by_category(
        self,
        category: ShortcutCategory,
    ) -> List[ShortcutInfo]:
        """
        Get all shortcuts in a category.
        
        Args:
            category: The category to filter by.
            
        Returns:
            List of ShortcutInfo objects in the category.
        """
        return [
            shortcut for shortcut in self._shortcuts.values()
            if shortcut.category == category
        ]
    
    def get_all_shortcuts(self) -> List[ShortcutInfo]:
        """
        Get all shortcuts.
        
        Returns:
            List of all ShortcutInfo objects.
        """
        return list(self._shortcuts.values())
    
    def get_shortcuts_grouped(self) -> Dict[ShortcutCategory, List[ShortcutInfo]]:
        """
        Get all shortcuts grouped by category.
        
        Returns:
            Dictionary mapping categories to lists of shortcuts.
        """
        grouped: Dict[ShortcutCategory, List[ShortcutInfo]] = {}
        
        for shortcut in self._shortcuts.values():
            if shortcut.category not in grouped:
                grouped[shortcut.category] = []
            grouped[shortcut.category].append(shortcut)
        
        return grouped
    
    def get_shortcut_text(self, key: str) -> str:
        """
        Get a formatted shortcut text for display in menus.
        
        Args:
            key: The shortcut key identifier.
            
        Returns:
            Formatted shortcut text (e.g., "Ctrl+S") or empty string.
        """
        sequence = self.get_sequence(key)
        return sequence if sequence else ""
    
    def apply_to_action(self, key: str, action: QAction) -> None:
        """
        Apply a shortcut to an action.
        
        Args:
            key: The shortcut key identifier.
            action: The QAction to apply the shortcut to.
        """
        sequence = self.get_key_sequence(key)
        if sequence:
            action.setShortcut(sequence)
            
            # Also set the shortcut in the status tip
            shortcut_info = self.get_shortcut(key)
            if shortcut_info:
                current_tip = action.statusTip()
                if current_tip and shortcut_info.sequence not in current_tip:
                    action.setStatusTip(f"{current_tip} ({shortcut_info.sequence})")


# Convenience function to get the shortcut manager instance
def get_shortcut_manager() -> ShortcutManager:
    """
    Get the global ShortcutManager instance.
    
    Returns:
        The ShortcutManager singleton instance.
    """
    return ShortcutManager.instance()