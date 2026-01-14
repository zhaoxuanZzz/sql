#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
财务基础分析function的通用辅助函数
"""
from datetime import datetime
from typing import List, Dict, Any, Tuple


def calculate_report_years_and_types() -> Tuple[List[int], List[int]]:
    """
    根据当前日期计算报告年度和报告期类型
    
    Returns:
        (report_years, report_types): 报告年度列表和报告期类型列表
    """
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    report_years = []
    report_types = []
    
    if 4 <= current_month <= 7:
        # 情况一：4-7月份
        report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4]
        report_types = [4]  # 年报
    elif current_month >= 8:
        # 情况二：8月及以后
        report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4, current_year]
        report_types = [4, 2]  # 年报和中报
    else:
        # 情况三：1-3月份
        report_years = [current_year - 2, current_year - 3, current_year - 4, current_year - 5, current_year - 1]
        report_types = [4, 2]  # 年报和中报
    
    return report_years, report_types


def deduplicate_results(results: List[Dict[str, Any]], 
                       key_fields: Tuple[str, ...] = ('会计年度', '报告期类型')) -> List[Dict[str, Any]]:
    """
    对查询结果进行去重处理
    同一key_fields组合只保留一条，优先CNY，其次按ENTRYDATE和ENTRYTIME最新
    
    Args:
        results: 查询结果列表
        key_fields: 用于去重的字段组合
        
    Returns:
        去重后的结果列表
    """
    # 按优先级排序：优先CNY，其次按ENTRYDATE和ENTRYTIME最新
    sorted_results = sorted(
        results,
        key=lambda x: (
            tuple(x.get(field, '') for field in key_fields),
            0 if x.get('CURRENCY') == 'CNY' or x.get('币种') == 'CNY' else 1,
            x.get('ENTRYDATE', '') or '',
            x.get('ENTRYTIME', '') or ''
        ),
        reverse=True
    )
    
    # 去重
    seen_keys = set()
    deduplicated = []
    for row in sorted_results:
        key = tuple(str(row.get(field, '')) for field in key_fields)
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated.append(row)
    
    return deduplicated


def calculate_year_over_year(current_value: Any, prev_value: Any) -> Optional[float]:
    """
    计算同比
    
    Args:
        current_value: 当前值
        prev_value: 上一年度值
        
    Returns:
        同比百分比，如果无法计算返回None
    """
    if current_value is None or prev_value is None:
        return None
    try:
        current = float(current_value)
        prev = float(prev_value)
        if prev == 0:
            return None
        return ((current - prev) / prev) * 100
    except (ValueError, TypeError):
        return None
