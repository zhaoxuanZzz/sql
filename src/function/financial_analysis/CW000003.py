#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一般企业资产负债表(新准则产品表) - financial_analysis_balance_sheet_07
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000003(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询一般企业资产负债表数据，包括近3年年报和最新一期半年报
    
    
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
        List[Dict]: 查询结果列表，每个字典包含资产负债表字段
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
    
    # 步骤3：构建SQL查询（包含主要字段）
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        bs.REPORTYEAR as 会计年度,
        bs.REPORTDATETYPE as 报告期类型,
        bs.CUR as 币种,
        bs.ACCOPAYA as 应付账款,
        COALESCE(bs.OTHERPAYTOT, bs.OTHERPAY) as 其他应付款,
        bs.TOTLIAB as 总负债,
        bs.SHORTTERMBORR as 短期借款,
        bs.TRADFINLIAB as 交易性金融负债,
        bs.DERILIAB as 衍生金融负债,
        bs.NOTESPAYA as 应付票据,
        bs.DUENONCLIAB as 一年内到期的非流动负债,
        bs.LONGBORR as 长期借款,
        bs.BDSPAYA as 应付债券,
        bs.LEASELIAB as 租赁负债,
        bs.PERBOND as 永续债,
        bs.PREST as 优先股,
        bs.RIGHAGGR as 所有者权益,
        bs.TOTASSET as 总资产,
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
    
    # 步骤5：计算计算字段和同比
    deduplicated_results.sort(key=lambda x: (x['会计年度'], x['报告期类型']))
    
    final_results = []
    for i, row in enumerate(deduplicated_results):
        result_row = dict(row)
        
        # 计算短期债务
        short_term_debt = (
            (result_row.get('短期借款') or 0) +
            (result_row.get('交易性金融负债') or 0) +
            (result_row.get('衍生金融负债') or 0) +
            (result_row.get('应付票据') or 0) +
            (result_row.get('一年内到期的非流动负债') or 0)
        )
        result_row['短期债务'] = short_term_debt if 短期债务 != 0 else None
        
        # 计算长期债务
        long_term_debt = (
            (result_row.get('长期借款') or 0) +
            (result_row.get('应付债券') or 0) +
            (result_row.get('租赁负债') or 0)
        )
        result_row['长期债务'] = long_term_debt if 长期债务 != 0 else None
        
        # 计算总债务
        total_debt = (result_row.get('短期债务', 0) or 0) + (result_row.get('长期债务', 0) or 0)
        result_row['总债务'] = total_debt if 总债务 != 0 else None
        
        # 计算短债占比
        if result_row.get('总债务') and result_row['总债务'] != 0:
            short_term_debt_ratio = (result_row.get('短期债务', 0) / result_row['总债务']) * 100
            result_row['短债占比'] = short_term_debt_ratio
        else:
            result_row['短债占比'] = None
        
        # 计算总资本化比率
        经调整的所有者权益 = (
            (result_row.get('所有者权益', 0) or 0) -
            (result_row.get('永续债', 0) or 0) -
            (result_row.get('优先股', 0) or 0)
        )
        if 总债务 and (总债务 + 经调整的所有者权益) != 0:
            total_capitalization_ratio = (总债务 / (总债务 + 经调整的所有者权益)) * 100
            result_row['总资本化比率 (%)'] = 总资本化比率
        else:
            result_row['总资本化比率 (%)'] = None
        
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
                for field in ['应付账款', '其他应付款', '总负债', '短期债务', '长期债务', '总债务', '所有者权益']:
                    if result_row.get(field) and prev_row.get(field):
                        if prev_row[field] != 0:
                            yoy = ((result_row[field] - prev_row[field]) / prev_row[field]) * 100
                            result_row[f'{field}同比'] = yoy
                        else:
                            result_row[f'{field}同比'] = None
                
                # 计算总资本化比率同比
                if result_row.get('总资本化比率 (%)') and prev_row.get('总资本化比率 (%)'):
                    if prev_row['总资本化比率 (%)'] != 0:
                        yoy = ((result_row['总资本化比率 (%)'] - prev_row['总资本化比率 (%)']) / 
                              prev_row['总资本化比率 (%)']) * 100
                        result_row['总资本化比率同比'] = yoy
                    else:
                        result_row['总资本化比率同比'] = None
                
                # 计算短债占比同比
                if result_row.get('短债占比') and prev_row.get('短债占比'):
                    if prev_row['短债占比'] != 0:
                        yoy = ((result_row['短债占比'] - prev_row['短债占比']) / prev_row['短债占比']) * 100
                        result_row['短债占比同比'] = yoy
                    else:
                        result_row['短债占比同比'] = None
        
        # 清理临时字段
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        if 'CURRENCY' in result_row:
            del result_row['CURRENCY']
        
        final_results.append(result_row)
    
    return final_results
