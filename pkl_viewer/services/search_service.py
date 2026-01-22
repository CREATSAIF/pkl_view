"""
Search Service module - Service for searching DataFrame data.

This module provides the SearchService class for performing searches,
navigating matches, and highlighting search results.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd
import numpy as np

from pkl_viewer.core.data_manager import DataManager


@dataclass
class SearchOptions:
    """
    Search options configuration.
    
    Attributes:
        case_sensitive: Whether search is case-sensitive.
        whole_word: Whether to match whole words only.
        regex: Whether to use regex pattern matching.
        search_columns: List of columns to search in (empty = all columns).
    """
    case_sensitive: bool = False
    whole_word: bool = False
    regex: bool = False
    search_columns: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "case_sensitive": self.case_sensitive,
            "whole_word": self.whole_word,
            "regex": self.regex,
            "search_columns": self.search_columns,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SearchOptions":
        """Create from dictionary."""
        return cls(
            case_sensitive=data.get("case_sensitive", False),
            whole_word=data.get("whole_word", False),
            regex=data.get("regex", False),
            search_columns=data.get("search_columns", []),
        )


@dataclass
class SearchMatch:
    """
    Represents a single search match.
    
    Attributes:
        row: Row index in the DataFrame.
        column: Column name.
        value: The matched value.
        start: Start position of match in string.
        end: End position of match in string.
    """
    row: int
    column: str
    value: Any
    start: int = 0
    end: int = 0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "row": self.row,
            "column": self.column,
            "value": self.value,
            "start": self.start,
            "end": self.end,
        }


class SearchService:
    """
    Service for searching DataFrame data.
    
    Provides methods for searching, navigating matches, and
    managing search state.
    
    Attributes:
        data_manager: The data manager instance.
    """
    
    def __init__(self, data_manager: DataManager) -> None:
        """
        Initialize the search service.
        
        Args:
            data_manager: The data manager instance.
        """
        self._data_manager = data_manager
        self._current_query: str = ""
        self._current_options: SearchOptions = SearchOptions()
        self._matches: List[SearchMatch] = []
        self._current_match_index: int = -1
        self._match_mask: Optional[pd.DataFrame] = None
    
    def search(
        self,
        query: str,
        options: Optional[SearchOptions] = None,
    ) -> List[SearchMatch]:
        """
        Execute a search on the DataFrame.
        
        Args:
            query: The search query string.
            options: Search options (uses defaults if None).
            
        Returns:
            List of SearchMatch objects.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        if not query:
            self.clear_search()
            return []
        
        # Store search state
        self._current_query = query
        self._current_options = options or SearchOptions()
        self._matches = []
        self._current_match_index = -1
        
        # Determine columns to search
        if self._current_options.search_columns:
            columns = [c for c in self._current_options.search_columns if c in df.columns]
        else:
            columns = list(df.columns)
        
        # Build search pattern
        pattern = self._build_pattern(query, self._current_options)
        
        # Create match mask DataFrame
        self._match_mask = pd.DataFrame(False, index=df.index, columns=df.columns)
        
        # Search each column
        for col in columns:
            try:
                matches_in_col = self._search_column(df, col, pattern)
                self._matches.extend(matches_in_col)
                
                # Update mask
                for match in matches_in_col:
                    self._match_mask.loc[match.row, col] = True
            except Exception:
                # Skip columns that can't be searched
                continue
        
        # Sort matches by row, then column
        self._matches.sort(key=lambda m: (m.row, list(df.columns).index(m.column)))
        
        # Set current match to first if any
        if self._matches:
            self._current_match_index = 0
        
        return self._matches
    
    def _build_pattern(self, query: str, options: SearchOptions) -> re.Pattern:
        """Build regex pattern from query and options."""
        # Escape special characters if not using regex
        if not options.regex:
            pattern_str = re.escape(query)
        else:
            pattern_str = query
        
        # Add word boundaries if whole word matching
        if options.whole_word:
            pattern_str = r'\b' + pattern_str + r'\b'
        
        # Compile with flags
        flags = 0 if options.case_sensitive else re.IGNORECASE
        
        try:
            return re.compile(pattern_str, flags)
        except re.error:
            # If regex is invalid, escape and try again
            return re.compile(re.escape(query), flags)
    
    def _search_column(
        self,
        df: pd.DataFrame,
        column: str,
        pattern: re.Pattern,
    ) -> List[SearchMatch]:
        """Search a single column for matches."""
        matches = []
        
        for idx, value in df[column].items():
            if pd.isna(value):
                continue
            
            str_value = str(value)
            
            # Find all matches in the value
            for match in pattern.finditer(str_value):
                matches.append(SearchMatch(
                    row=idx,
                    column=column,
                    value=value,
                    start=match.start(),
                    end=match.end(),
                ))
        
        return matches
    
    def find_next(self) -> Optional[SearchMatch]:
        """
        Navigate to the next match.
        
        Returns:
            The next SearchMatch, or None if no matches.
        """
        if not self._matches:
            return None
        
        self._current_match_index = (self._current_match_index + 1) % len(self._matches)
        return self._matches[self._current_match_index]
    
    def find_previous(self) -> Optional[SearchMatch]:
        """
        Navigate to the previous match.
        
        Returns:
            The previous SearchMatch, or None if no matches.
        """
        if not self._matches:
            return None
        
        self._current_match_index = (self._current_match_index - 1) % len(self._matches)
        return self._matches[self._current_match_index]
    
    def get_match_count(self) -> int:
        """
        Get the total number of matches.
        
        Returns:
            Number of matches.
        """
        return len(self._matches)
    
    def get_current_match(self) -> Optional[SearchMatch]:
        """
        Get the current match.
        
        Returns:
            Current SearchMatch, or None if no current match.
        """
        if not self._matches or self._current_match_index < 0:
            return None
        return self._matches[self._current_match_index]
    
    def get_current_match_index(self) -> int:
        """
        Get the current match index (1-based for display).
        
        Returns:
            Current match index (1-based), or 0 if no matches.
        """
        if not self._matches or self._current_match_index < 0:
            return 0
        return self._current_match_index + 1
    
    def get_matches(self) -> List[SearchMatch]:
        """
        Get all matches.
        
        Returns:
            List of all SearchMatch objects.
        """
        return self._matches.copy()
    
    def get_match_mask(self) -> Optional[pd.DataFrame]:
        """
        Get the match mask DataFrame.
        
        Returns:
            DataFrame with True for cells containing matches.
        """
        return self._match_mask
    
    def get_matching_rows(self) -> List[int]:
        """
        Get list of row indices that contain matches.
        
        Returns:
            List of row indices.
        """
        return list(set(m.row for m in self._matches))
    
    def get_matching_columns(self) -> List[str]:
        """
        Get list of column names that contain matches.
        
        Returns:
            List of column names.
        """
        return list(set(m.column for m in self._matches))
    
    def highlight_matches(self, row: int, column: str, value: str) -> str:
        """
        Get highlighted HTML for a cell value.
        
        Args:
            row: Row index.
            column: Column name.
            value: Cell value as string.
            
        Returns:
            HTML string with highlighted matches.
        """
        if not self._current_query or not value:
            return value
        
        # Check if this cell has matches
        cell_matches = [m for m in self._matches if m.row == row and m.column == column]
        
        if not cell_matches:
            return value
        
        # Build pattern
        pattern = self._build_pattern(self._current_query, self._current_options)
        
        # Replace matches with highlighted version
        def replace_match(match):
            return f'<span style="background-color: #ffff00; font-weight: bold;">{match.group()}</span>'
        
        try:
            return pattern.sub(replace_match, str(value))
        except Exception:
            return value
    
    def is_cell_match(self, row: int, column: str) -> bool:
        """
        Check if a cell contains a match.
        
        Args:
            row: Row index.
            column: Column name.
            
        Returns:
            True if cell contains a match.
        """
        if self._match_mask is None:
            return False
        
        try:
            return bool(self._match_mask.loc[row, column])
        except (KeyError, IndexError):
            return False
    
    def is_current_match(self, row: int, column: str) -> bool:
        """
        Check if a cell is the current match.
        
        Args:
            row: Row index.
            column: Column name.
            
        Returns:
            True if cell is the current match.
        """
        current = self.get_current_match()
        if current is None:
            return False
        return current.row == row and current.column == column
    
    def clear_search(self) -> None:
        """Clear the current search."""
        self._current_query = ""
        self._current_options = SearchOptions()
        self._matches = []
        self._current_match_index = -1
        self._match_mask = None
    
    def has_search(self) -> bool:
        """
        Check if a search is active.
        
        Returns:
            True if a search is active.
        """
        return bool(self._current_query)
    
    def get_search_info(self) -> Dict[str, Any]:
        """
        Get information about current search state.
        
        Returns:
            Dictionary with search information.
        """
        return {
            "query": self._current_query,
            "options": self._current_options.to_dict(),
            "match_count": len(self._matches),
            "current_index": self.get_current_match_index(),
            "has_search": self.has_search(),
            "matching_rows": len(self.get_matching_rows()),
            "matching_columns": len(self.get_matching_columns()),
        }
    
    def go_to_match(self, index: int) -> Optional[SearchMatch]:
        """
        Go to a specific match by index.
        
        Args:
            index: Match index (0-based).
            
        Returns:
            The SearchMatch at that index, or None.
        """
        if not self._matches or index < 0 or index >= len(self._matches):
            return None
        
        self._current_match_index = index
        return self._matches[index]
    
    def find_in_selection(
        self,
        query: str,
        rows: List[int],
        columns: List[str],
        options: Optional[SearchOptions] = None,
    ) -> List[SearchMatch]:
        """
        Search within a selection of cells.
        
        Args:
            query: The search query.
            rows: List of row indices.
            columns: List of column names.
            options: Search options.
            
        Returns:
            List of matches within the selection.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return []
        
        if not query:
            return []
        
        options = options or SearchOptions()
        pattern = self._build_pattern(query, options)
        matches = []
        
        for row in rows:
            if row not in df.index:
                continue
            for col in columns:
                if col not in df.columns:
                    continue
                
                value = df.loc[row, col]
                if pd.isna(value):
                    continue
                
                str_value = str(value)
                for match in pattern.finditer(str_value):
                    matches.append(SearchMatch(
                        row=row,
                        column=col,
                        value=value,
                        start=match.start(),
                        end=match.end(),
                    ))
        
        return matches
    
    def replace(
        self,
        search_query: str,
        replace_text: str,
        options: Optional[SearchOptions] = None,
        selection_only: bool = False,
        rows: Optional[List[int]] = None,
        columns: Optional[List[str]] = None,
    ) -> int:
        """
        Replace matches with new text.
        
        Args:
            search_query: The search query.
            replace_text: The replacement text.
            options: Search options.
            selection_only: Whether to replace only in selection.
            rows: Rows to search in (if selection_only).
            columns: Columns to search in (if selection_only).
            
        Returns:
            Number of replacements made.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return 0
        
        options = options or SearchOptions()
        pattern = self._build_pattern(search_query, options)
        
        # Determine scope
        if selection_only and rows and columns:
            target_rows = rows
            target_cols = columns
        else:
            target_rows = list(df.index)
            target_cols = options.search_columns if options.search_columns else list(df.columns)
        
        replacement_count = 0
        
        for row in target_rows:
            if row not in df.index:
                continue
            for col in target_cols:
                if col not in df.columns:
                    continue
                
                value = df.loc[row, col]
                if pd.isna(value):
                    continue
                
                str_value = str(value)
                new_value, count = pattern.subn(replace_text, str_value)
                
                if count > 0:
                    # Try to preserve original type
                    try:
                        original_dtype = type(value)
                        if original_dtype == int:
                            new_value = int(new_value)
                        elif original_dtype == float:
                            new_value = float(new_value)
                    except (ValueError, TypeError):
                        pass
                    
                    df.loc[row, col] = new_value
                    replacement_count += count
        
        # Clear search after replace
        if replacement_count > 0:
            self.clear_search()
        
        return replacement_count
    
    def replace_current(self, replace_text: str) -> bool:
        """
        Replace the current match.
        
        Args:
            replace_text: The replacement text.
            
        Returns:
            True if replacement was made.
        """
        current = self.get_current_match()
        if current is None:
            return False
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return False
        
        value = df.loc[current.row, current.column]
        if pd.isna(value):
            return False
        
        str_value = str(value)
        pattern = self._build_pattern(self._current_query, self._current_options)
        
        # Replace only the first occurrence
        new_value = pattern.sub(replace_text, str_value, count=1)
        
        if new_value != str_value:
            df.loc[current.row, current.column] = new_value
            
            # Re-run search to update matches
            self.search(self._current_query, self._current_options)
            return True
        
        return False