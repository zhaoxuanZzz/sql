#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公司对外担保（累计表） - financial_analysis_external_guarantee_04
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000005(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询公司对外担保数据，取最新的一条数据
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"公司对外担保（累计表）(TQ_COMP_GUARANTEEACC)"，筛选条件如下：
    （1）取DECLAREDATE最新的一条数据；
    （2）ISVALID=1；
    3.若筛选后仍存在DECLAREDATE相同的多条数据，先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件取对外担保字段，字段单位为"万元"或"%"，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，通常只有一条记录
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：查询最新的一条数据
    # 注意：SQL中的%字符需要转义为%%，避免与Python字符串格式化冲突
    # 但参数占位符使用%s，执行前需要将%%s替换为%s
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        ga.CURRENCY as 币种,
        ga.REPORTENDDATE as 报告截至日期,
        ga.DECLAREDATE as 公告日期,
        ga.ACTACCGUARAMT as 实际发生担保数额累计,
        ga.AGATONETASSET as 实际发生担保数额累计占公司净资产比例,
        ga.EXACCGUARAMT as 对外担保数额累计_不包括控股子公司,
        ga.SUBCOMPACCGUARAMT as 对控股子公司担保数额累计,
        ga.GUARAMTACT as 报告期内担保发生额合计,
        ga.EXGUARAMTACT as 报告期内对外担保发生额合计,
        ga.SUBCOMPGUARAMT as 报告期内对子公司担保发生额合计,
        ga.OVERRIDEACCGUARAMT as 逾期担保数额累计,
        ga.EXORACCGUARAMT as 对外逾期担保数额累计,
        ga.SUBCOMPORACCGUARAMT as 对控股子公司逾期担保数额累计,
        ga.VIOGUARAMT as 违规担保数额合计,
        ga.RELAPARTYGUARAMT as 为控股股东及公司持股50pct以下的其他关联方提供担保的金额,
        ga.DEBTGUARAMT as 直接或间接为资产负债率超过70pct的被担保对象提供的债务担保金额,
        ga.NETASSETGUARAMT as 担保总额超过净资产50pct部分的金额,
        ga.DATASOUCE as 数据来源公告,
        ga.MEMO as 对外担保说明,
        ga.ENTRYDATE,
        ga.ENTRYTIME,
        ga.CURRENCY as CURRENCY_FIELD
    FROM fcdb.tq_comp_guaranteeacc ga
    INNER JOIN fcdb.tq_comp_info ci ON ga.COMPCODE = ci.COMPCODE
    WHERE ga.COMPCODE = %s
      AND ga.ISVALID = 1
    ORDER BY ga.DECLAREDATE DESC,
             CASE WHEN ga.CURRENCY = 'CNY' THEN 1 ELSE 2 END,
             ga.ENTRYDATE DESC, ga.ENTRYTIME DESC
    LIMIT 1
    """
    
    results = execute_query(sql, (compcode,))
    
    # 清理临时字段
    final_results = []
    for row in results:
        result_row = dict(row)
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY_FIELD' in result_row:
            del result_row['CURRENCY_FIELD']
        final_results.append(result_row)
    
    return final_results
