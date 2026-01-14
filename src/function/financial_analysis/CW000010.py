#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
财务附注-一般增减变动（附注明细类型：受限资产） - financial_analysis_notes_restricted_assets_05
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000010(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询财务附注-一般增减变动数据，附注明细类型为受限资产，取最新一期年报或半年报
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"财务附注_一般增减变动（TQ_FIN_PRONOTESCOMCHG）"，筛选条件如下：
    （1）取最新一期年报或半年报（中报）数据：REPORTDATETYPE（报告期类型）=4=年报(累计)或=2=中报(累计)，取REPORTYEAR（会计年度）最新的会计年度；
    （2）ISVALID=1；
    （3）REPORTTYPE=1（合并期末）；
    （4）FNOTESDETTYPE=36=受限资产；
    3. 若筛选后同一会计年度同一报告类型仍存在多条相同，若CURRENCY有CNY先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件，取财务附注_一般增减变动表字段，字段单位为"元"或"%"或没有单位，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，包含财务附注字段
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：查询最新一期年报或半年报
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        fn.REPORTYEAR as 会计年度,
        fn.REPORTDATETYPE as 报告期类型,
        fn.CUR as 币种,
        fn.FNOTESPRONAME as 项目名称,
        fn.AMTEP as 期末值,
        fn.MEMO as 受限原因,
        fn.ENTRYDATE,
        fn.ENTRYTIME,
        fn.CUR as 币种
    FROM fcdb.tq_fin_pronotescomchg fn
    INNER JOIN fcdb.tq_comp_info ci ON fn.COMPCODE = ci.COMPCODE
    WHERE fn.COMPCODE = %s
      AND fn.ISVALID = 1
      AND fn.REPORTTYPE = '1'
      AND fn.FNOTESDETTYPE = '36'
      AND fn.REPORTDATETYPE IN ('4', '2')
    ORDER BY fn.REPORTYEAR DESC, fn.REPORTDATETYPE DESC,
             CASE WHEN fn.CUR = 'CNY' THEN 1 ELSE 2 END,
             fn.ENTRYDATE DESC, fn.ENTRYTIME DESC
    """
    
    results = execute_query(sql, (compcode,))
    
    if not results:
        return []
    
    # 步骤3：获取最新的会计年度和报告期类型
    latest_year = results[0]['会计年度']
    latest_report_type = results[0]['报告期类型']
    
    # 过滤出最新一期的数据
    filtered_results = [
        r for r in results 
        if r['会计年度'] == latest_year and r['报告期类型'] == latest_report_type
    ]
    
    # 步骤4：去重处理
    seen_keys = set()
    deduplicated_results = []
    for row in filtered_results:
        key = (row['会计年度'], row['报告期类型'], row.get('项目名称', ''))
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated_results.append(row)
    
    # 步骤5：计算受限资产占总资产比例
    # 需要查询资产负债表获取总资产
    balance_sheet_sql = """
    SELECT TOTASSET as 总资产
    FROM fcdb.tq_fin_probalsheetnew
    WHERE COMPCODE = %s
      AND REPORTYEAR = %s
      AND REPORTDATETYPE = %s
      AND REPORTTYPE = '3'
      AND ISVALID = 1
    ORDER BY CASE WHEN CUR = 'CNY' THEN 1 ELSE 2 END,
             ENTRYDATE DESC, ENTRYTIME DESC
    LIMIT 1
    """
    balance_sheet_result = execute_query(balance_sheet_sql, (compcode, latest_year, latest_report_type))
    total_asset = balance_sheet_result[0]['总资产'] if balance_sheet_result else None
    
    # 查找"合计"项目的期末值
    total_restricted = None
    for row in deduplicated_results:
        if row.get('项目名称') == '合计':
            total_restricted = row.get('期末值')
            break
    
    # 计算受限资产占总资产比例
    final_results = []
    for row in deduplicated_results:
        result_row = dict(row)
        
        # 如果是合计项目，计算占比
        if result_row.get('项目名称') == '合计' and total_asset and total_asset != 0:
            if total_restricted:
                ratio = (total_restricted / total_asset) * 100
                result_row['受限资产占总资产比例 (%)'] = ratio
            else:
                result_row['受限资产占总资产比例 (%)'] = None
        else:
            result_row['受限资产占总资产比例 (%)'] = None
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
