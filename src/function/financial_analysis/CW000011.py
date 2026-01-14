#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
跨表计算 - financial_analysis_cross_table_calculation_09
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000011(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：跨表计算经营性业务利润，需要从利润表和资产负债表等多个表获取数据
    
    取数逻辑：
    跨表计算
    缺失值处理，若字段为空或null，则取值留空；计算值（标绿标黄），存在分母为0的情况，改字段留空不计算；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，包含跨表计算字段
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：调用利润表function获取数据
    from function.financial_analysis.financial_analysis_income_statement_01 import financial_analysis_income_statement_01
    
    profit_data = financial_analysis_income_statement_01(company_name)
    if not profit_data:
        return []
    
    # 步骤3：需要获取非经常性损益调整项
    # 这个需要从公告目录文件表解析PDF获取，这里简化处理
    # 实际实现需要调用公告目录文件表function
    
    # 步骤4：计算经营性业务利润
    final_results = []
    for row in profit_data:
        result_row = {
            '公司名称': row.get('公司名称'),
            '机构内码': row.get('机构内码'),
            '会计年度': row.get('会计年度'),
            '报告期类型': row.get('报告期类型'),
            '币种': row.get('币种')
        }
        
        # 计算经营性业务利润
        # 经营性业务利润=BIZTOTINCO（营业总收入）-BIZCOST（营业成本）-INTEEXPE（利息支出）
        # -POUNEXPE（手续费及佣金支出）-SURRGOLD（退保金）-COMPNETEXPE（赔付支出净额）
        # -CONTRESS（提取保险合同准备金净额）-POLIDIVIEXPE（保单红利支出）
        # -REINEXPE（分保费用）-BIZTAX（税金及附加）-期间费用合计+OTHERINCO（其他收益）
        # -非经常性损益调整项
        
        total_operating_revenue = row.get('营业总收入', 0) or 0
        operating_cost = row.get('营业成本', 0) or 0
        interest_expense = row.get('利息支出', 0) or 0
        commission_expense = row.get('手续费及佣金支出', 0) or 0
        surrender_value = row.get('退保金', 0) or 0
        net_claim_payment = row.get('赔付支出净额', 0) or 0
        insurance_reserve = row.get('提取保险合同准备金净额', 0) or 0
        policy_dividend_expense = row.get('保单红利支出', 0) or 0
        reinsurance_expense = row.get('分保费用', 0) or 0
        tax_and_surcharge = row.get('税金及附加', 0) or 0
        total_period_expense = row.get('期间费用合计', 0) or 0
        other_income = row.get('其他收益', 0) or 0
        非经常性损益调整项 = 0  # 需要从公告目录文件表获取，这里暂时设为0
        
        operating_business_profit = (
            营业总收入 - 营业成本 - 利息支出 - 手续费及佣金支出 - 退保金 -
            赔付支出净额 - 提取保险合同准备金净额 - 保单红利支出 - 分保费用 -
            税金及附加 - 期间费用合计 + 其他收益 - 非经常性损益调整项
        )
        
        result_row['经营性业务利润'] = operating_business_profit if 经营性业务利润 != 0 else None
        
        # 计算同比（只对年报）
        if row.get('报告期类型') == '4':
            prev_year = int(row.get('会计年度', 0)) - 1
            prev_row = None
            for r in profit_data:
                if r.get('会计年度') == str(prev_year) and r.get('报告期类型') == '4':
                    prev_row = r
                    break
            
            if prev_row:
                prev_经营性业务利润 = prev_row.get('经营性业务利润')
                if result_row.get('经营性业务利润') and prev_经营性业务利润:
                    if prev_经营性业务利润 != 0:
                        yoy = ((result_row['经营性业务利润'] - prev_经营性业务利润) / prev_经营性业务利润) * 100
                        result_row['经营性业务利润同比'] = yoy
                    else:
                        result_row['经营性业务利润同比'] = None
        
        final_results.append(result_row)
    
    return final_results
