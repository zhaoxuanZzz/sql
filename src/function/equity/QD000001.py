#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
前十大股东名册 - company_overview_top10_shareholders
"""
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def QD000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询指定公司在最新一期报告期下的A股股东名单明细，并按持股比例从高到低排序输出
    
    取数逻辑：
    1. 锁定目标公司：在公司基础信息表中，用公司全称匹配，且只取有效记录（ISVALID=1），
       拿到该公司的内部编码COMPCODE和公司名称COMPNAME
    2. 找到该公司股东数据的最新报告期：在股东表中，筛选该公司（按COMPCODE）且有效记录（ISVALID=1），
       取该公司所有股东记录的ENDDATE最大值，作为"最新报告期/最新截止日期"
    3. 基于最新报告期提取股东明细：从股东表中取出该公司在"最新截止日期"的所有股东记录（同样ISVALID=1），
       并输出以下字段：信息发布日期PUBLISHDATE、报告期截止日期ENDDATE、股东名称SHHOLDERNAME、股东代码SHHOLDERCODE、
       持股数量HOLDERAMT、持股比例HOLDERRTO、股东股权性质SHHOLDERNATURE、股东机构类型SHHOLDERTYPE、
       股东排名RANK、数据来源DATASOURCE
       同时在结果里补充：市场类型固定为"CN"、公司ID与公司名称
    4. 输出排序：按持股比例HOLDERRTO从高到低排序
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含股东信息字段，按持股比例从高到低排序
    """
    # 步骤1：锁定目标公司
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    compname = company_info['COMPNAME']
    
    # 步骤2：找到该公司股东数据的最新报告期
    max_enddate_sql = """
    SELECT MAX(ENDDATE) as max_enddate
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ISVALID = 1
    """
    
    max_enddate_result = execute_query(max_enddate_sql, (compcode,))
    if not max_enddate_result or not max_enddate_result[0].get('max_enddate'):
        return []
    
    max_enddate = max_enddate_result[0]['max_enddate']
    
    # 步骤3：基于最新报告期提取股东明细
    shareholder_sql = """
    SELECT 
        PUBLISHDATE as 信息发布日期,
        ENDDATE as 报告期截止日期,
        SHHOLDERNAME as 股东名称,
        SHHOLDERCODE as 股东代码,
        HOLDERAMT as 持股数量,
        HOLDERRTO as 持股比例,
        SHHOLDERNATURE as 股东股权性质,
        SHHOLDERTYPE as 股东机构类型,
        `RANK` as 股东排名,
        DATASOURCE as 数据来源
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ENDDATE = %s
      AND ISVALID = 1
    ORDER BY HOLDERRTO DESC
    """
    
    results = execute_query(shareholder_sql, (compcode, max_enddate))
    
    # 步骤4：补充市场类型、公司ID与公司名称
    final_results = []
    for row in results:
        result_row = dict(row)
        result_row['市场类型'] = 'CN'
        result_row['公司ID'] = compcode
        result_row['公司名称'] = compname
        final_results.append(result_row)
    
    return final_results
