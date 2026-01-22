"""
Query Engine module - SQL query engine for DataFrame operations.

This module provides the QueryEngine class that enables SQL-like queries
on pandas DataFrames using pandasql.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING

import pandas as pd

try:
    import pandasql as ps
    PANDASQL_AVAILABLE = True
except ImportError:
    PANDASQL_AVAILABLE = False

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


@dataclass
class QueryResult:
    """
    Represents the result of a SQL query.
    
    Attributes:
        success: Whether the query executed successfully.
        data: The resulting DataFrame (if successful).
        row_count: Number of rows in the result.
        execution_time: Time taken to execute the query (in seconds).
        error_message: Error message (if failed).
        sql: The original SQL query.
    """
    success: bool
    data: Optional[pd.DataFrame] = None
    row_count: int = 0
    execution_time: float = 0.0
    error_message: str = ""
    sql: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "row_count": self.row_count,
            "execution_time": self.execution_time,
            "error_message": self.error_message,
            "sql": self.sql,
        }


@dataclass
class QueryHistoryItem:
    """
    Represents a query history item.
    
    Attributes:
        sql: The SQL query.
        timestamp: When the query was executed.
        success: Whether the query was successful.
        row_count: Number of rows returned.
        execution_time: Time taken to execute.
    """
    sql: str
    timestamp: float
    success: bool
    row_count: int = 0
    execution_time: float = 0.0


class QueryEngine:
    """
    SQL query engine for DataFrame operations.
    
    This class provides SQL query capabilities on pandas DataFrames,
    including query validation, execution, history tracking, and
    result caching.
    
    Attributes:
        data_manager: The data manager instance.
        table_name: The default table name for queries.
    """
    
    # Default table name for the DataFrame
    DEFAULT_TABLE_NAME = "df"
    
    # Maximum number of history items to keep
    MAX_HISTORY_SIZE = 100
    
    # Maximum cache size
    MAX_CACHE_SIZE = 20
    
    # SQL keywords for validation
    SQL_KEYWORDS = {
        'SELECT', 'FROM', 'WHERE', 'ORDER', 'BY', 'GROUP', 'HAVING',
        'LIMIT', 'OFFSET', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER',
        'ON', 'AND', 'OR', 'NOT', 'IN', 'LIKE', 'BETWEEN', 'IS', 'NULL',
        'AS', 'DISTINCT', 'TOP', 'ASC', 'DESC', 'UNION', 'ALL',
        'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'CASE', 'WHEN', 'THEN',
        'ELSE', 'END', 'CAST', 'COALESCE', 'NULLIF',
    }
    
    # Available SQL functions
    AVAILABLE_FUNCTIONS = {
        'Aggregate': ['COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'GROUP_CONCAT'],
        'String': ['UPPER', 'LOWER', 'LENGTH', 'SUBSTR', 'TRIM', 'LTRIM', 'RTRIM',
                   'REPLACE', 'INSTR', 'PRINTF'],
        'Numeric': ['ABS', 'ROUND', 'CEIL', 'FLOOR', 'MOD', 'RANDOM'],
        'Date/Time': ['DATE', 'TIME', 'DATETIME', 'STRFTIME', 'JULIANDAY'],
        'Null Handling': ['COALESCE', 'NULLIF', 'IFNULL'],
        'Conditional': ['CASE', 'IIF'],
        'Type Conversion': ['CAST', 'TYPEOF'],
    }
    
    # Common SQL templates
    SQL_TEMPLATES = [
        ("选择所有列", "SELECT * FROM {table}"),
        ("选择特定列", "SELECT column1, column2 FROM {table}"),
        ("带条件查询", "SELECT * FROM {table} WHERE column = 'value'"),
        ("排序查询", "SELECT * FROM {table} ORDER BY column ASC"),
        ("分组统计", "SELECT column, COUNT(*) as count FROM {table} GROUP BY column"),
        ("聚合查询", "SELECT COUNT(*), AVG(column), SUM(column) FROM {table}"),
        ("去重查询", "SELECT DISTINCT column FROM {table}"),
        ("限制行数", "SELECT * FROM {table} LIMIT 100"),
        ("模糊匹配", "SELECT * FROM {table} WHERE column LIKE '%pattern%'"),
        ("空值查询", "SELECT * FROM {table} WHERE column IS NULL"),
        ("非空查询", "SELECT * FROM {table} WHERE column IS NOT NULL"),
        ("范围查询", "SELECT * FROM {table} WHERE column BETWEEN 10 AND 100"),
        ("IN查询", "SELECT * FROM {table} WHERE column IN ('a', 'b', 'c')"),
        ("多条件查询", "SELECT * FROM {table} WHERE col1 = 'a' AND col2 > 10"),
        ("分组并过滤", "SELECT column, COUNT(*) as cnt FROM {table} GROUP BY column HAVING cnt > 5"),
    ]
    
    def __init__(self, data_manager: Optional["DataManager"] = None) -> None:
        """
        Initialize the query engine.
        
        Args:
            data_manager: The data manager instance.
        """
        self._data_manager = data_manager
        self._table_name = self.DEFAULT_TABLE_NAME
        self._history: deque[QueryHistoryItem] = deque(maxlen=self.MAX_HISTORY_SIZE)
        self._cache: Dict[str, QueryResult] = {}
        self._cache_order: deque[str] = deque(maxlen=self.MAX_CACHE_SIZE)
        self._additional_tables: Dict[str, pd.DataFrame] = {}
    
    def set_data_manager(self, data_manager: "DataManager") -> None:
        """
        Set the data manager.
        
        Args:
            data_manager: The data manager to use.
        """
        self._data_manager = data_manager
        self._clear_cache()
    
    def get_table_name(self) -> str:
        """
        Get the default table name.
        
        Returns:
            The default table name for queries.
        """
        return self._table_name
    
    def set_table_name(self, name: str) -> None:
        """
        Set the default table name.
        
        Args:
            name: The new table name.
        """
        self._table_name = name
        self._clear_cache()
    
    def register_table(self, name: str, dataframe: pd.DataFrame) -> None:
        """
        Register an additional table for JOIN operations.
        
        Args:
            name: The table name.
            dataframe: The DataFrame to register.
        """
        self._additional_tables[name] = dataframe
        self._clear_cache()
    
    def unregister_table(self, name: str) -> None:
        """
        Unregister an additional table.
        
        Args:
            name: The table name to unregister.
        """
        if name in self._additional_tables:
            del self._additional_tables[name]
            self._clear_cache()
    
    def get_registered_tables(self) -> List[str]:
        """
        Get list of registered table names.
        
        Returns:
            List of table names including the default table.
        """
        tables = [self._table_name]
        tables.extend(self._additional_tables.keys())
        return tables
    
    def get_available_functions(self) -> Dict[str, List[str]]:
        """
        Get available SQL functions organized by category.
        
        Returns:
            Dictionary of function categories and their functions.
        """
        return self.AVAILABLE_FUNCTIONS.copy()
    
    def get_sql_templates(self) -> List[Tuple[str, str]]:
        """
        Get SQL query templates.
        
        Returns:
            List of (name, template) tuples.
        """
        return [(name, template.format(table=self._table_name)) 
                for name, template in self.SQL_TEMPLATES]
    
    def validate_query(self, sql: str) -> Tuple[bool, str]:
        """
        Validate a SQL query.
        
        Args:
            sql: The SQL query to validate.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        if not sql or not sql.strip():
            return False, "SQL查询不能为空"
        
        sql_upper = sql.upper().strip()
        
        # Check if it starts with SELECT
        if not sql_upper.startswith('SELECT'):
            return False, "只支持SELECT查询"
        
        # Check for dangerous operations
        dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'CREATE', 'ALTER', 'TRUNCATE']
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                return False, f"不允许使用 {keyword} 操作"
        
        # Check for FROM clause
        if 'FROM' not in sql_upper:
            return False, "查询必须包含FROM子句"
        
        # Check for valid table reference
        valid_tables = [self._table_name.upper()] + [t.upper() for t in self._additional_tables.keys()]
        has_valid_table = any(table in sql_upper for table in valid_tables)
        if not has_valid_table:
            return False, f"查询必须引用有效的表名: {', '.join(self.get_registered_tables())}"
        
        # Basic syntax check - try to parse
        try:
            # Check balanced parentheses
            if sql.count('(') != sql.count(')'):
                return False, "括号不匹配"
            
            # Check balanced quotes
            single_quotes = sql.count("'")
            if single_quotes % 2 != 0:
                return False, "单引号不匹配"
            
            double_quotes = sql.count('"')
            if double_quotes % 2 != 0:
                return False, "双引号不匹配"
                
        except Exception as e:
            return False, f"语法错误: {str(e)}"
        
        return True, ""
    
    def execute_query(
        self,
        sql: str,
        use_cache: bool = True,
    ) -> QueryResult:
        """
        Execute a SQL query.
        
        Args:
            sql: The SQL query to execute.
            use_cache: Whether to use cached results.
            
        Returns:
            QueryResult with the query results.
        """
        # Check if pandasql is available
        if not PANDASQL_AVAILABLE:
            return QueryResult(
                success=False,
                error_message="pandasql库未安装，请运行: pip install pandasql",
                sql=sql,
            )
        
        # Check data manager
        if self._data_manager is None:
            return QueryResult(
                success=False,
                error_message="数据管理器未设置",
                sql=sql,
            )
        
        # Get DataFrame
        df = self._data_manager.get_dataframe()
        if df is None:
            return QueryResult(
                success=False,
                error_message="没有加载数据",
                sql=sql,
            )
        
        # Validate query
        is_valid, error_msg = self.validate_query(sql)
        if not is_valid:
            return QueryResult(
                success=False,
                error_message=error_msg,
                sql=sql,
            )
        
        # Check cache
        cache_key = sql.strip().lower()
        if use_cache and cache_key in self._cache:
            cached_result = self._cache[cache_key]
            return QueryResult(
                success=cached_result.success,
                data=cached_result.data.copy() if cached_result.data is not None else None,
                row_count=cached_result.row_count,
                execution_time=cached_result.execution_time,
                error_message=cached_result.error_message,
                sql=sql,
            )
        
        # Execute query
        start_time = time.time()
        
        try:
            # Build environment with all tables
            env = {self._table_name: df}
            env.update(self._additional_tables)
            
            # Execute using pandasql
            result_df = ps.sqldf(sql, env)
            
            execution_time = time.time() - start_time
            
            result = QueryResult(
                success=True,
                data=result_df,
                row_count=len(result_df),
                execution_time=execution_time,
                sql=sql,
            )
            
            # Add to history
            self._add_to_history(QueryHistoryItem(
                sql=sql,
                timestamp=time.time(),
                success=True,
                row_count=len(result_df),
                execution_time=execution_time,
            ))
            
            # Add to cache
            self._add_to_cache(cache_key, result)
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_message = str(e)
            
            # Try to provide more helpful error messages
            if "no such column" in error_message.lower():
                error_message = f"列名错误: {error_message}"
            elif "no such table" in error_message.lower():
                error_message = f"表名错误: {error_message}"
            elif "syntax error" in error_message.lower():
                error_message = f"SQL语法错误: {error_message}"
            
            # Add to history
            self._add_to_history(QueryHistoryItem(
                sql=sql,
                timestamp=time.time(),
                success=False,
                execution_time=execution_time,
            ))
            
            return QueryResult(
                success=False,
                error_message=error_message,
                execution_time=execution_time,
                sql=sql,
            )
    
    def get_column_info(self) -> List[Dict[str, str]]:
        """
        Get column information for the current DataFrame.
        
        Returns:
            List of dictionaries with column name and dtype.
        """
        if self._data_manager is None:
            return []
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return []
        
        return [
            {"name": str(col), "dtype": str(df[col].dtype)}
            for col in df.columns
        ]
    
    def get_history(self) -> List[QueryHistoryItem]:
        """
        Get query history.
        
        Returns:
            List of QueryHistoryItem objects.
        """
        return list(self._history)
    
    def get_recent_queries(self, limit: int = 10) -> List[str]:
        """
        Get recent successful queries.
        
        Args:
            limit: Maximum number of queries to return.
            
        Returns:
            List of SQL query strings.
        """
        successful = [h.sql for h in self._history if h.success]
        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for sql in reversed(successful):
            if sql not in seen:
                seen.add(sql)
                unique.append(sql)
                if len(unique) >= limit:
                    break
        return unique
    
    def clear_history(self) -> None:
        """Clear query history."""
        self._history.clear()
    
    def _add_to_history(self, item: QueryHistoryItem) -> None:
        """Add an item to history."""
        self._history.append(item)
    
    def _add_to_cache(self, key: str, result: QueryResult) -> None:
        """Add a result to cache."""
        # Remove oldest if at capacity
        if len(self._cache) >= self.MAX_CACHE_SIZE:
            if self._cache_order:
                oldest_key = self._cache_order.popleft()
                if oldest_key in self._cache:
                    del self._cache[oldest_key]
        
        self._cache[key] = result
        self._cache_order.append(key)
    
    def _clear_cache(self) -> None:
        """Clear the query cache."""
        self._cache.clear()
        self._cache_order.clear()
    
    def get_sample_queries(self) -> List[str]:
        """
        Get sample queries based on current DataFrame structure.
        
        Returns:
            List of sample SQL queries.
        """
        if self._data_manager is None:
            return []
        
        df = self._data_manager.get_dataframe()
        if df is None or df.empty:
            return []
        
        samples = []
        table = self._table_name
        columns = list(df.columns)
        
        # Basic select all
        samples.append(f"SELECT * FROM {table} LIMIT 100")
        
        # Select specific columns
        if len(columns) >= 2:
            cols = ", ".join(f'"{c}"' if ' ' in str(c) else str(c) for c in columns[:3])
            samples.append(f"SELECT {cols} FROM {table}")
        
        # Find numeric columns for aggregation
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if numeric_cols:
            col = numeric_cols[0]
            col_quoted = f'"{col}"' if ' ' in str(col) else str(col)
            samples.append(f"SELECT AVG({col_quoted}), MIN({col_quoted}), MAX({col_quoted}) FROM {table}")
        
        # Find string columns for grouping
        string_cols = df.select_dtypes(include=['object']).columns.tolist()
        if string_cols:
            col = string_cols[0]
            col_quoted = f'"{col}"' if ' ' in str(col) else str(col)
            samples.append(f"SELECT {col_quoted}, COUNT(*) as count FROM {table} GROUP BY {col_quoted}")
        
        return samples
    
    def explain_query(self, sql: str) -> str:
        """
        Provide a simple explanation of a SQL query.
        
        Args:
            sql: The SQL query to explain.
            
        Returns:
            Human-readable explanation.
        """
        sql_upper = sql.upper()
        parts = []
        
        if 'SELECT' in sql_upper:
            if 'DISTINCT' in sql_upper:
                parts.append("选择不重复的数据")
            elif '*' in sql:
                parts.append("选择所有列")
            else:
                parts.append("选择特定列")
        
        if 'WHERE' in sql_upper:
            parts.append("带有过滤条件")
        
        if 'GROUP BY' in sql_upper:
            parts.append("按列分组")
        
        if 'HAVING' in sql_upper:
            parts.append("对分组结果过滤")
        
        if 'ORDER BY' in sql_upper:
            if 'DESC' in sql_upper:
                parts.append("降序排列")
            else:
                parts.append("升序排列")
        
        if 'LIMIT' in sql_upper:
            parts.append("限制返回行数")
        
        if 'JOIN' in sql_upper:
            parts.append("连接多个表")
        
        # Check for aggregate functions
        agg_funcs = ['COUNT', 'SUM', 'AVG', 'MIN', 'MAX']
        used_aggs = [f for f in agg_funcs if f in sql_upper]
        if used_aggs:
            parts.append(f"使用聚合函数: {', '.join(used_aggs)}")
        
        return "，".join(parts) if parts else "基本查询"