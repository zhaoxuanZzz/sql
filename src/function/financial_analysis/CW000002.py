#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一般企业现金流量表(新准则产品表) - financial_analysis_cash_flow_03
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000002(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询一般企业现金流量表数据，包括近3年年报和最新一期半年报
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"一般企业现金流量表（TQ_FIN_PROCFSTATEMENTNEW）"，筛选条件如下：
    （1）取近3年的年报以及最新一期半年报数据：
    - 情况一：若现在是第N年4-7月份，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)；若取不到N-1年的年报，则取值同情况三；
    - 情况二：若现在是第N年8月份及以后，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N年的半年报，即REPORTYEAR（会计年度）=N，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    - 情况三：若现在是第N年1-3月份，则REPORTYEAR（会计年度）取第N-2年、N-3年、N-4年、N-5年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N-1年的半年报，即REPORTYEAR（会计年度）=N-1，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    （2）ISVALID=1；
    （3）REPORTTYPE=3（合并期末_调整）；
    3. 若筛选后同一会计年度同一报告类型仍存在多条数据，若CURRENCY有CNY先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件，取现金流量表字段，字段单位为"元"或"%"或"次"或"天"，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含现金流量表字段
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：根据当前日期动态计算时间范围
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    report_years = []
    report_types = []
    
    if 4 <= current_month <= 7:
        report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4]
        report_types = [4]
        check_sql = """
        SELECT COUNT(*) as cnt
        FROM fcdb.tq_fin_procfstatementnew
        WHERE COMPCODE = %s AND REPORTYEAR = %s
          AND REPORTDATETYPE = '4' AND REPORTTYPE = '3' AND ISVALID = 1
        """
        check_result = execute_query(check_sql, (compcode, str(current_year - 1)))
        if check_result and check_result[0]['cnt'] == 0:
            report_years = [current_year - 2, current_year - 3, current_year - 4, current_year - 5]
            report_types = [4]
            report_years.append(current_year - 1)
            report_types.append(2)
    elif current_month >= 8:
        report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4, current_year]
        report_types = [4, 2]
    else:
        report_years = [current_year - 2, current_year - 3, current_year - 4, current_year - 5, current_year - 1]
        report_types = [4, 2]
    
    # 步骤3：构建SQL查询
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        fs.REPORTYEAR as 会计年度,
        fs.REPORTDATETYPE as 报告期类型,
        fs.CUR as 币种,
        fs.MANANETR as 经营活动产生的现金流量净额,
        fs.INVNETCASHFLOW as 投资活动产生的现金流量净额,
        fs.FINNETCFLOW as 筹资活动产生的现金流量净额,
        fs.ACQUASSETCASH as 资本支出,
        fs.ENTRYDATE,
        fs.ENTRYTIME,
        fs.CUR as 币种
    FROM fcdb.tq_fin_procfstatementnew fs
    INNER JOIN fcdb.tq_comp_info ci ON fs.COMPCODE = ci.COMPCODE
    WHERE fs.COMPCODE = %s
      AND fs.ISVALID = 1
      AND fs.REPORTTYPE = '3'
      AND fs.REPORTYEAR IN ({})
      AND fs.REPORTDATETYPE IN ({})
    ORDER BY fs.REPORTYEAR DESC, fs.REPORTDATETYPE DESC, 
             CASE WHEN fs.CUR = 'CNY' THEN 1 ELSE 2 END,
             fs.ENTRYDATE DESC, fs.ENTRYTIME DESC
    """
    
    year_placeholders = ','.join(['%s'] * len(report_years))
    type_placeholders = ','.join(['%s'] * len(report_types))
    sql = sql.format(year_placeholders, type_placeholders)
    
    params = [compcode] + [str(y) for y in report_years] + [str(t) for t in report_types]
    results = execute_query(sql, tuple(params))
    
    # 步骤4：去重处理
    seen_keys = set()
    deduplicated_results = []
    for row in results:
        key = (row['会计年度'], row['报告期类型'])
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated_results.append(row)
    
    # 步骤5：计算同比字段和跨表计算字段
    deduplicated_results.sort(key=lambda x: (x['会计年度'], x['报告期类型']))
    
    # 需要查询资产负债表获取总债务（用于计算经营净现金/总债务）
    # 这里简化处理，如果需要可以调用资产负债表function
    
    final_results = []
    for i, row in enumerate(deduplicated_results):
        result_row = dict(row)
        
        # 计算同比（只对年报）
        if result_row['报告期类型'] == '4':
            prev_year = int(result_row['会计年度']) - 1
            prev_row = None
            for r in deduplicated_results:
                if r['会计年度'] == str(prev_year) and r['报告期类型'] == '4':
                    prev_row = r
                    break
            
            if prev_row:
                # 计算经营活动产生的现金流量净额同比
                if result_row.get('经营活动产生的现金流量净额') and prev_row.get('经营活动产生的现金流量净额'):
                    if prev_row['经营活动产生的现金流量净额'] != 0:
                        yoy = ((result_row['经营活动产生的现金流量净额'] - prev_row['经营活动产生的现金流量净额']) / 
                              prev_row['经营活动产生的现金流量净额']) * 100
                        result_row['经营活动产生的现金流量净额同比'] = yoy
                
                # 计算投资活动产生的现金流量净额同比
                if result_row.get('投资活动产生的现金流量净额') and prev_row.get('投资活动产生的现金流量净额'):
                    if prev_row['投资活动产生的现金流量净额'] != 0:
                        yoy = ((result_row['投资活动产生的现金流量净额'] - prev_row['投资活动产生的现金流量净额']) / 
                              prev_row['投资活动产生的现金流量净额']) * 100
                        result_row['投资活动产生的现金流量净额同比'] = yoy
                
                # 计算筹资活动产生的现金流量净额同比
                if result_row.get('筹资活动产生的现金流量净额') and prev_row.get('筹资活动产生的现金流量净额'):
                    if prev_row['筹资活动产生的现金流量净额'] != 0:
                        yoy = ((result_row['筹资活动产生的现金流量净额'] - prev_row['筹资活动产生的现金流量净额']) / 
                              prev_row['筹资活动产生的现金流量净额']) * 100
                        result_row['筹资活动产生的现金流量净额同比'] = yoy
                
                # 计算资本支出同比
                if result_row.get('资本支出') and prev_row.get('资本支出'):
                    if prev_row['资本支出'] != 0:
                        yoy = ((result_row['资本支出'] - prev_row['资本支出']) / prev_row['资本支出']) * 100
                        result_row['资本支出同比'] = yoy
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
