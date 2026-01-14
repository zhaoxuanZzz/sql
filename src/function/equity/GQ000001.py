#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
股权抵押风险 - 查询当前仍然有效的股权质押明细记录
"""

from datetime import datetime
from typing import List, Dict, Any

from common.db_utils import execute_query
from common.company_utils import get_company_code


def GQ000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询目标公司当前仍然有效的股权质押明细记录（仅保留"质押中"状态），
    并输出质押数量、比例、预警/平仓线、起止日期等字段，用于后续计算股权质押风险指标
    
    取数逻辑：
    1. 锁定目标公司上下文（用于关联质押表）
       - 在公司信息表中，用公司全称匹配目标公司，仅保留有效记录（ISVALID = 1）
       - 通过股票基础信息表，将目标公司COMPCODE映射为证券代码标识SECODE
       - 股权质押表以SECODE作为关联键
    
    2. 提取质押流水明细
       - 在股权质押流水表中筛选对应目标公司的SECODE
       - 记录有效（ISVALID = 1）
       - 仅保留仍在质押中的记录：UNFREEZEDATE为空，或UNFREEZEDATE晚于当前日期
       - 输出字段包括：股东名称、质押方、质押数量、占持股比例、占总股本比例、
         预警线、平仓线、质押起始日、解押/到期日、当前状态
       - 按质押起始日倒序排列，优先展示最新质押记录
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含股权质押明细字段
    """
    # 步骤1：锁定目标公司上下文
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    compname = company_info['COMPNAME']
    
    # 通过股票基础信息表获取SECODE（优先使用tq_sk_basicinfo）
    secode_sql = """
    SELECT DISTINCT SECODE, SYMBOL, SESNAME
    FROM fcdb.tq_sk_basicinfo
    WHERE COMPCODE = %s
      AND ISVALID = 1
      AND LISTSTATUS = '1'
    ORDER BY ENTRYDATE DESC, ENTRYTIME DESC
    LIMIT 1
    """
    
    secode_result = execute_query(secode_sql, (compcode,))
    
    if not secode_result:
        # 如果tq_sk_basicinfo中没有，尝试使用tq_oa_stcode表
        secode_sql2 = """
        SELECT DISTINCT SECODE, SYMBOL, SESNAME
        FROM fcdb.tq_oa_stcode
        WHERE COMPCODE = %s
          AND ISVALID = 1
          AND LISTSTATUS = '1'
        ORDER BY ENTRYDATE DESC, ENTRYTIME DESC
        LIMIT 1
        """
        secode_result = execute_query(secode_sql2, (compcode,))
    
    if not secode_result:
        return []
    
    secode = secode_result[0].get('SECODE')
    current_date_str = datetime.now().strftime('%Y%m%d')
    
    # 步骤2：提取质押流水明细
    # 筛选仍在质押中的记录：UNFREEZEDATE为空，或UNFREEZEDATE晚于当前日期
    pledge_sql = """
    SELECT 
        SHHOLDERNAME as 股东名称,
        PLEDGEENAME as 质押方,
        FROZENSKAMT as 质押数量,
        FROZENRTOH as 占持股比例,
        FROZENRTOT as 占总股本比例,
        ALERTLINE as 预警线,
        STOPLINE as 平仓线,
        FROZENBEGDATE as 质押起始日,
        UNFREEZEDATE as 解押到期日,
        CASE 
            WHEN UNFREEZEDATE IS NULL OR UNFREEZEDATE = '' THEN '质押中'
            WHEN STR_TO_DATE(UNFREEZEDATE, '%%Y%%m%%d') > STR_TO_DATE(%s, '%%Y%%%%d') THEN '质押中'
            ELSE '已解押'
        END as 当前状态
    FROM fcdb.tq_comp_srpledge
    WHERE SECODE = %s
      AND ISVALID = 1
      AND (
          UNFREEZEDATE IS NULL 
          OR UNFREEZEDATE = ''
          OR STR_TO_DATE(UNFREEZEDATE, '%%Y%%m%%d') > STR_TO_DATE(%s, '%%Y%%m%%d')
      )
    ORDER BY 
        CASE 
            WHEN FROZENBEGDATE IS NULL OR FROZENBEGDATE = '' THEN '1900-01-01'
            ELSE STR_TO_DATE(FROZENBEGDATE, '%%Y%%m%%d')
        END DESC
    """
    
    pledge_results = execute_query(pledge_sql, (current_date_str, secode, current_date_str))
    
    # 为每条记录添加公司上下文信息
    results = []
    for pledge in pledge_results:
        result_row = dict(pledge)
        result_row['SECODE'] = secode
        result_row['公司名称'] = compname
        results.append(result_row)
    
    return results
