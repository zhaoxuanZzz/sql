#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
衍生财务指标（产品表） - financial_analysis_derived_indicators_02
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000007(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询衍生财务指标数据，包括EBITDA、EBIT、总资产收益率等
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"衍生财务指标（TQ_FIN_PROINDICDATA）"，筛选条件如下：
    （1）取近3年的年报以及最新一期半年报数据：
    - 情况一：若现在是第N年4-7月份，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)；若取不到N-1年的年报，则取值同情况三；
    - 情况二：若现在是第N年8月份及以后，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N年的半年报，即REPORTYEAR（会计年度）=N，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    - 情况三：若现在是第N年1-3月份，则REPORTYEAR（会计年度）取第N-2年、N-3年、N-4年、N-5年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N-1年的半年报，即REPORTYEAR（会计年度）=N-1，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    （2）ISVALID=1；
    （3）REPORTTYPE=3（合并期末_调整）；
    3. 若筛选后同一会计年度同一报告类型仍存在多条数据，若CURRENCY有CNY先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件，取衍生字段，字段单位为"元"或"%"，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含衍生财务指标字段
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：根据当前日期动态计算时间范围
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    # 确定报告年度和报告期类型
    annual_report_years = []  # 需要查询年报的年份列表
    semi_annual_year = None   # 需要查询半年报的年份（如果有）
    
    if 4 <= current_month <= 7:
        # 情况一：4-7月份
        annual_report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4]
        semi_annual_year = None  # 不查询半年报
        
        # 检查是否能取到N-1年的年报
        check_sql = """
        SELECT COUNT(*) as cnt
        FROM fcdb.tq_fin_proindicdata
        WHERE COMPCODE = %s
          AND REPORTYEAR = %s
          AND REPORTDATETYPE = '4'
          AND REPORTTYPE = '3'
          AND ISVALID = 1
        """
        check_result = execute_query(check_sql, (compcode, str(current_year - 1)))
        if check_result and check_result[0]['cnt'] == 0:
            # 取不到N-1年的年报，按情况三处理
            annual_report_years = [current_year - 2, current_year - 3, current_year - 4, current_year - 5]
            semi_annual_year = current_year - 1  # 查询N-1年的半年报
    elif current_month >= 8:
        # 情况二：8月及以后
        # 查询N-1、N-2、N-3、N-4年的年报，以及N年的半年报
        annual_report_years = [current_year - 1, current_year - 2, current_year - 3, current_year - 4]
        semi_annual_year = current_year  # 查询N年的半年报
    else:
        # 情况三：1-3月份
        # 查询N-2、N-3、N-4、N-5年的年报，以及N-1年的半年报
        annual_report_years = [current_year - 2, current_year - 3, current_year - 4, current_year - 5]
        semi_annual_year = current_year - 1  # 查询N-1年的半年报
    
    # 步骤3：构建SQL查询
    # 使用OR条件组合：年报年份只查年报，半年报年份只查半年报
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        fs.REPORTYEAR as 会计年度,
        fs.REPORTDATETYPE as 报告期类型,
        fs.CUR as 币种,
        fs.EBITDA as EBITDA,
        fs.EBIT as EBIT,
        fs.EBITMARGIN as EBIT利润率,
        fs.ROA as 总资产收益率,
        fs.ENTRYDATE,
        fs.ENTRYTIME,
        fs.CUR as 币种
    FROM fcdb.tq_fin_proindicdata fs
    INNER JOIN fcdb.tq_comp_info ci ON fs.COMPCODE = ci.COMPCODE
    WHERE fs.COMPCODE = %s
      AND fs.ISVALID = 1
      AND fs.REPORTTYPE = '3'
      AND (
        (fs.REPORTYEAR IN ({}) AND fs.REPORTDATETYPE = '4')
        {}
      )
    ORDER BY fs.REPORTYEAR DESC, fs.REPORTDATETYPE DESC, 
             CASE WHEN fs.CUR = 'CNY' THEN 1 ELSE 2 END,
             fs.ENTRYDATE DESC, fs.ENTRYTIME DESC
    """
    
    # 构建SQL条件
    year_placeholders = ','.join(['%s'] * len(annual_report_years))
    if semi_annual_year is not None:
        semi_condition = "OR (fs.REPORTYEAR = %s AND fs.REPORTDATETYPE = '2')"
        sql = sql.format(year_placeholders, semi_condition)
        params = [compcode] + [str(y) for y in annual_report_years] + [str(semi_annual_year)]
    else:
        sql = sql.format(year_placeholders, "")
        params = [compcode] + [str(y) for y in annual_report_years]
    
    results = execute_query(sql, tuple(params))
    
    # 步骤4：去重处理
    seen_keys = set()
    deduplicated_results = []
    
    for row in results:
        key = (row['会计年度'], row['报告期类型'])
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated_results.append(row)
    
    # 步骤5：计算同比字段（只对年报计算，中报不参与）
    deduplicated_results.sort(key=lambda x: (x['会计年度'], x['报告期类型']))
    
    final_results = []
    for i, row in enumerate(deduplicated_results):
        result_row = dict(row)
        
        # 计算同比（只对年报，且需要找到上一年度的数据）
        if result_row['报告期类型'] == '4':  # 年报
            # 查找上一年度的年报数据
            prev_year = int(result_row['会计年度']) - 1
            prev_row = None
            for r in deduplicated_results:
                if r['会计年度'] == str(prev_year) and r['报告期类型'] == '4':
                    prev_row = r
                    break
            
            if prev_row:
                # 计算EBITDA同比
                if result_row.get('EBITDA') and prev_row.get('EBITDA'):
                    if prev_row['EBITDA'] != 0:
                        ebitda_yoy = ((result_row['EBITDA'] - prev_row['EBITDA']) / prev_row['EBITDA']) * 100
                        result_row['EBITDA同比'] = ebitda_yoy
                    else:
                        result_row['EBITDA同比'] = None
                
                # 计算EBIT同比
                if result_row.get('EBIT') and prev_row.get('EBIT'):
                    if prev_row['EBIT'] != 0:
                        ebit_yoy = ((result_row['EBIT'] - prev_row['EBIT']) / prev_row['EBIT']) * 100
                        result_row['EBIT同比'] = ebit_yoy
                    else:
                        result_row['EBIT同比'] = None
                
                # 计算EBIT利润率同比
                if result_row.get('EBIT利润率') and prev_row.get('EBIT利润率'):
                    if prev_row['EBIT利润率'] != 0:
                        ebit_margin_yoy = ((result_row['EBIT利润率'] - prev_row['EBIT利润率']) / prev_row['EBIT利润率']) * 100
                        result_row['EBIT利润率同比'] = ebit_margin_yoy
                    else:
                        result_row['EBIT利润率同比'] = None
                
                # 计算总资产收益率同比
                if result_row.get('总资产收益率') and prev_row.get('总资产收益率'):
                    if prev_row['总资产收益率'] != 0:
                        roa_yoy = ((result_row['总资产收益率'] - prev_row['总资产收益率']) / prev_row['总资产收益率']) * 100
                        result_row['总资产收益率同比'] = roa_yoy
                    else:
                        result_row['总资产收益率同比'] = None
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
