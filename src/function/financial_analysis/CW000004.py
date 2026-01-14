#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一般企业资产负债表(新准则产品表) - 资产相关字段 - financial_analysis_balance_sheet_assets_11
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000004(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询一般企业资产负债表数据（资产相关字段），包括近3年年报和最新一期半年报
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"一般企业资产负债表（TQ_FIN_PROBALSHEETNEW）"，筛选条件如下：
    （1）取近3年的年报以及最新一期半年报数据：
    - 情况一：若现在是第N年4-7月份，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)；若取不到N-1年的年报，则取值同情况三；
    - 情况二：若现在是第N年8月份及以后，则REPORTYEAR（会计年度）取第N-1年、N-2年、N-3年、N-4年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N年的半年报，即REPORTYEAR（会计年度）=N，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    - 情况三：若现在是第N年1-3月份，则REPORTYEAR（会计年度）取第N-2年、N-3年、N-4年、N-5年，REPORTDATETYPE（报告期类型）=4=年报(累计)，及第N-1年的半年报，即REPORTYEAR（会计年度）=N-1，REPORTDATETYPE（报告期类型）=2=中报(累计)；
    （2）ISVALID=1；
    （3）REPORTTYPE=3（合并期末_调整）；
    3. 若筛选后同一会计年度同一报告类型仍存在多条数据，若CURRENCY有CNY先取CURRENCY为CNY的，若CURRENCY相同（均为CNY或USD），则取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.根据以上筛选条件，取资产负债表字段，字段单位为"元"或"%"或"次"或"天"，字段映射见L列；
    5.缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含资产负债表资产相关字段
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
        FROM fcdb.tq_fin_probalsheetnew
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
    
    # 步骤3：构建SQL查询（包含资产相关字段）
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        bs.REPORTYEAR as 会计年度,
        bs.REPORTDATETYPE as 报告期类型,
        bs.CUR as 币种,
        bs.CURFDS as 货币资金,
        bs.ACCORECE as 应收账款净额,
        COALESCE(bs.OTHERRECETOT, bs.OTHERRECE) as 其他应收款,
        bs.INVE as 存货净额,
        bs.RECFINANC as 应收款项融资,
        bs.OTHERCURRASSE as 其他流动资产,
        bs.TOTCURRASSET as 流动资产,
        bs.EQUIINVE as 长期股权投资,
        bs.FIXEDASSENET as 固定资产,
        COALESCE(bs.CONSPROGTOT, bs.CONSPROG) as 在建工程,
        bs.RUSEASSETS as 使用权资产,
        bs.OTHERNONCASSE as 其他非流动资产,
        bs.TOTASSET as 总资产,
        bs.PAIDINCAPI as 实收资本,
        bs.UNDIPROF as 未分配利润,
        bs.RIGHAGGR as 所有者权益,
        bs.ENTRYDATE,
        bs.ENTRYTIME,
        bs.CUR as 币种
    FROM fcdb.tq_fin_probalsheetnew bs
    INNER JOIN fcdb.tq_comp_info ci ON bs.COMPCODE = ci.COMPCODE
    WHERE bs.COMPCODE = %s
      AND bs.ISVALID = 1
      AND bs.REPORTTYPE = '3'
      AND bs.REPORTYEAR IN ({})
      AND bs.REPORTDATETYPE IN ({})
    ORDER BY bs.REPORTYEAR DESC, bs.REPORTDATETYPE DESC, 
             CASE WHEN bs.CUR = 'CNY' THEN 1 ELSE 2 END,
             bs.ENTRYDATE DESC, bs.ENTRYTIME DESC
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
    
    # 步骤5：需要查询利润表获取营业成本和营业总收入（用于计算周转率）
    # 查询利润表数据
    from function.financial_analysis.financial_analysis_income_statement_01 import financial_analysis_income_statement_01
    profit_data = financial_analysis_income_statement_01(company_name)
    profit_map = {}
    for p in profit_data:
        key = (p.get('会计年度'), p.get('报告期类型'))
        profit_map[key] = p
    
    # 步骤6：计算计算字段和同比
    deduplicated_results.sort(key=lambda x: (x['会计年度'], x['报告期类型']))
    
    final_results = []
    for i, row in enumerate(deduplicated_results):
        result_row = dict(row)
        key = (result_row['会计年度'], result_row['报告期类型'])
        profit_row = profit_map.get(key)
        
        # 计算占比字段
        总资产 = result_row.get('总资产')
        if 总资产 and 总资产 != 0:
            for field in ['货币资金', '应收账款净额', '其他应收款', '存货净额', '应收款项融资', 
                         '其他流动资产', '流动资产', '长期股权投资', '固定资产', '在建工程',
                         '使用权资产', '其他非流动资产', '实收资本', '未分配利润', '所有者权益']:
                value = result_row.get(field)
                if value:
                    ratio = (value / 总资产) * 100
                    result_row[f'{field}占总资产比例'] = ratio
        
        # 计算周转率（需要利润表数据）
        if profit_row:
            operating_cost = profit_row.get('营业成本', 0) or 0
            total_operating_revenue = profit_row.get('营业总收入', 0) or 0
            
            # 计算存货周转率
            if result_row.get('存货净额'):
                prev_year = int(result_row['会计年度']) - 1
                prev_row = None
                for r in deduplicated_results:
                    if r['会计年度'] == str(prev_year) and r['报告期类型'] == result_row['报告期类型']:
                        prev_row = r
                        break
                
                if prev_row and prev_row.get('存货净额'):
                    存货平均净额 = (result_row['存货净额'] + prev_row['存货净额']) / 2
                    if 存货平均净额 != 0:
                        inventory_turnover = 营业成本 / 存货平均净额
                        result_row['存货周转率'] = inventory_turnover
                        inventory_turnover_days = 360 / 存货周转率 if 存货周转率 != 0 else None
                        result_row['存货周转天数'] = inventory_turnover_days
                
                # 计算应收账款周转率
                if result_row.get('应收账款净额') and result_row.get('应收款项融资'):
                    if prev_row:
                        prev_应收账款 = prev_row.get('应收账款净额', 0) or 0
                        prev_应收款项融资 = prev_row.get('应收款项融资', 0) or 0
                        应收账款平均净额 = (result_row['应收账款净额'] + prev_应收账款) / 2
                        应收款项融资平均净额 = (result_row['应收款项融资'] + prev_应收款项融资) / 2
                        if (应收账款平均净额 + 应收款项融资平均净额) != 0:
                            receivables_turnover = 营业总收入 / (应收账款平均净额 + 应收款项融资平均净额)
                            result_row['应收账款周转率'] = receivables_turnover
                            receivables_turnover_days = 360 / 应收账款周转率 if 应收账款周转率 != 0 else None
                            result_row['应收账款周转天数'] = receivables_turnover_days
        
        # 计算同比（只对年报）
        if result_row['报告期类型'] == '4':
            prev_year = int(result_row['会计年度']) - 1
            prev_row = None
            for r in deduplicated_results:
                if r['会计年度'] == str(prev_year) and r['报告期类型'] == '4':
                    prev_row = r
                    break
            
            if prev_row:
                # 计算各字段同比
                for field in ['货币资金', '应收账款净额', '其他应收款', '存货净额', '应收款项融资',
                             '其他流动资产', '流动资产', '长期股权投资', '固定资产', '在建工程',
                             '使用权资产', '其他非流动资产', '总资产', '实收资本', '未分配利润', '所有者权益']:
                    if result_row.get(field) and prev_row.get(field):
                        if prev_row[field] != 0:
                            yoy = ((result_row[field] - prev_row[field]) / prev_row[field]) * 100
                            result_row[f'{field}同比'] = yoy
                        else:
                            result_row[f'{field}同比'] = None
                
                # 计算周转率同比
                if result_row.get('存货周转率') and prev_row.get('存货周转率'):
                    if prev_row['存货周转率'] != 0:
                        yoy = ((result_row['存货周转率'] - prev_row['存货周转率']) / prev_row['存货周转率']) * 100
                        result_row['存货周转率同比'] = yoy
                
                if result_row.get('存货周转天数') and prev_row.get('存货周转天数'):
                    if prev_row['存货周转天数'] != 0:
                        yoy = ((result_row['存货周转天数'] - prev_row['存货周转天数']) / prev_row['存货周转天数']) * 100
                        result_row['存货周转天数同比'] = yoy
                
                if result_row.get('应收账款周转率') and prev_row.get('应收账款周转率'):
                    if prev_row['应收账款周转率'] != 0:
                        yoy = ((result_row['应收账款周转率'] - prev_row['应收账款周转率']) / prev_row['应收账款周转率']) * 100
                        result_row['应收账款周转率同比'] = yoy
                
                if result_row.get('应收账款周转天数') and prev_row.get('应收账款周转天数'):
                    if prev_row['应收账款周转天数'] != 0:
                        yoy = ((result_row['应收账款周转天数'] - prev_row['应收账款周转天数']) / prev_row['应收账款周转天数']) * 100
                        result_row['应收账款周转天数同比'] = yoy
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
