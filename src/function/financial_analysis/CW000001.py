#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一般企业利润表(新准则产品表) - financial_analysis_income_statement_01
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询一般企业利润表数据，包括近3年年报和最新一期半年报
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"一般企业利润表（TQ_FIN_PROINCSTATEMENTNEW）"，筛选条件如下：
    （1）取近3年的年报以及最新一期半年报数据：
    - 情况一：若现在是第N年4-7月份，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)；若取不到N-1年的年报，则取值同情况三；
    - 情况二：若现在是第N年8月份及以后，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N年的半年报，即REPORTYEAR（会计年度）=N，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    - 情况三：若现在是第N年1-3月份，则REPORTYEAR（会计年度）取第N-2年、N-3年、N-4年、N-5年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N-1年的半年报，即REPORTYEAR（会计年度）=N-1，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    （2）ISVALID=1；
    （3）REPORTTYPE=3（合并期末_调整）；
    3. 若筛选后同一会计年度同一报告类型仍存在多条数据，若CURRENCY有CNY先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件，取利润表字段，字段单位为"元"或"%"，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数，包括：
            - execute_sql_func: SQL执行函数，用于执行SQL查询（需要通过MCP工具或数据库连接执行）
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含利润表字段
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
        
        # 检查是否能取到N-1年的年报，如果取不到则按情况三处理
        check_sql = """
        SELECT COUNT(*) as cnt
        FROM fcdb.tq_fin_proincstatementnew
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
        fs.BIZINCO as 营业收入,
        fs.DEVEEXPE as 研发费用,
        fs.SALESEXPE as 销售费用,
        fs.MANAEXPE as 管理费用,
        fs.FINEXPE as 财务费用,
        (COALESCE(fs.DEVEEXPE, 0) + COALESCE(fs.SALESEXPE, 0) + 
         COALESCE(fs.MANAEXPE, 0) + COALESCE(fs.FINEXPE, 0)) as 期间费用合计,
        fs.NETPROFIT as 净利润,
        fs.BIZTOTINCO as 营业总收入,
        fs.BIZCOST as 营业成本,
        fs.INTEEXPE as 利息支出,
        fs.POUNEXPE as 手续费及佣金支出,
        fs.SURRGOLD as 退保金,
        fs.COMPNETEXPE as 赔付支出净额,
        fs.CONTRESS as 提取保险合同准备金净额,
        fs.POLIDIVIEXPE as 保单红利支出,
        fs.REINEXPE as 分保费用,
        fs.BIZTAX as 税金及附加,
        fs.OTHERINCO as 其他收益,
        fs.ENTRYDATE,
        fs.ENTRYTIME,
        fs.CUR as 币种
    FROM fcdb.tq_fin_proincstatementnew fs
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
    
    # 步骤4：去重处理 - 同一会计年度同一报告类型只保留一条
    # 优先CNY，其次按ENTRYDATE和ENTRYTIME最新
    seen_keys = set()
    deduplicated_results = []
    
    for row in results:
        key = (row['会计年度'], row['报告期类型'])
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated_results.append(row)
    
    # 步骤5：计算计算字段（期间费用合计、同比等）
    # 按会计年度排序，便于计算同比
    deduplicated_results.sort(key=lambda x: (x['会计年度'], x['报告期类型']))
    
    # 计算同比字段（只对年报计算，中报不参与）
    final_results = []
    for i, row in enumerate(deduplicated_results):
        result_row = dict(row)
        
        # 计算期间费用合计（如果还没有计算）
        if '期间费用合计' not in result_row or result_row['期间费用合计'] is None:
            total_period_expense = (
                (result_row.get('研发费用') or 0) +
                (result_row.get('销售费用') or 0) +
                (result_row.get('管理费用') or 0) +
                (result_row.get('财务费用') or 0)
            )
            result_row['期间费用合计'] = total_period_expense if total_period_expense != 0 else None
        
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
                # 计算期间费用合计同比
                if result_row.get('期间费用合计') and prev_row.get('期间费用合计'):
                    if prev_row['期间费用合计'] != 0:
                        total_period_expense_yoy = ((result_row['期间费用合计'] - prev_row['期间费用合计']) / 
                                      prev_row['期间费用合计']) * 100
                        result_row['期间费用合计同比'] = total_period_expense_yoy
                    else:
                        result_row['期间费用合计同比'] = None
                
                # 计算期间费用率
                if result_row.get('营业总收入') and result_row['营业总收入'] != 0:
                    period_expense_ratio = (result_row.get('期间费用合计', 0) / result_row['营业总收入']) * 100
                    result_row['期间费用率'] = period_expense_ratio
                else:
                    result_row['期间费用率'] = None
                
                # 计算期间费用率同比
                if prev_row.get('期间费用率') and prev_row['期间费用率'] != 0:
                    period_expense_ratio_yoy = ((result_row.get('期间费用率', 0) - prev_row['期间费用率']) / 
                                  prev_row['期间费用率']) * 100
                    result_row['期间费用率同比'] = period_expense_ratio_yoy
                else:
                    result_row['期间费用率同比'] = None
                
                # 计算净利润同比
                if result_row.get('净利润') and prev_row.get('净利润'):
                    if prev_row['净利润'] != 0:
                        net_profit_yoy = ((result_row['净利润'] - prev_row['净利润']) / 
                                  prev_row['净利润']) * 100
                        result_row['净利润同比'] = net_profit_yoy
                    else:
                        result_row['净利润同比'] = None
                
                # 计算营业毛利率
                if result_row.get('营业总收入') and result_row['营业总收入'] != 0:
                    operating_gross_margin = ((result_row.get('营业总收入', 0) - result_row.get('营业成本', 0)) / 
                              result_row['营业总收入']) * 100
                    result_row['营业毛利率'] = operating_gross_margin
                else:
                    result_row['营业毛利率'] = None
                
                # 计算营业毛利率同比
                if prev_row.get('营业毛利率') and prev_row['营业毛利率'] != 0:
                    operating_gross_margin_yoy = ((result_row.get('营业毛利率', 0) - prev_row['营业毛利率']) / 
                                  prev_row['营业毛利率']) * 100
                    result_row['营业毛利率同比'] = operating_gross_margin_yoy
                else:
                    result_row['营业毛利率同比'] = None
                
                # 计算营业总收入同比
                if result_row.get('营业总收入') and prev_row.get('营业总收入'):
                    if prev_row['营业总收入'] != 0:
                        total_operating_revenue_yoy = ((result_row['营业总收入'] - prev_row['营业总收入']) / 
                                     prev_row['营业总收入']) * 100
                        result_row['营业总收入同比'] = total_operating_revenue_yoy
                    else:
                        result_row['营业总收入同比'] = None
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
