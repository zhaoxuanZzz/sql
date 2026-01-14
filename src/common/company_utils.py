#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公司相关业务方法
"""
from typing import Dict, Any, Optional

from common.db_utils import execute_query


def get_company_code(company_name: str) -> Optional[Dict[str, Any]]:
    """
    根据公司名称查询公司代码
    
    Args:
        company_name: 公司名称
        
    Returns:
        包含COMPCODE的字典，如果未找到返回None
    """
    sql = """
    SELECT COMPCODE, COMPNAME, ISLIST
    FROM fcdb.tq_comp_info
    WHERE COMPNAME = %s AND ISVALID = 1
    LIMIT 1
    """
    
    results = execute_query(sql, (company_name,))
    return results[0] if results else None
