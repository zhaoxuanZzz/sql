#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
股权冻结风险 - 查询目标公司当前仍处于未解冻状态的高风险股权冻结明细
"""

from datetime import datetime
from typing import List, Dict, Any

from common.db_utils import execute_query
from common.company_utils import get_company_code


def GQ000002(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询目标公司当前仍处于未解冻状态的股权冻结明细，并排除"主动质押"类冻结，
    重点聚焦可能带来司法风险或轮候风险的冻结事件，用于判断公司股权冻结风险暴露情况
    
    取数逻辑：
    1. 锁定目标公司
       - 在公司基础信息表中，按公司全称COMPNAME精确匹配目标公司
       - 仅保留有效记录（ISVALID = 1）
       - 获取目标公司的内部编码COMPCODE，用于后续关联股权冻结明细表
    
    2. 从股权冻结明细表提取"高风险冻结记录"
       - 在股权冻结表中，按COMPCODE匹配目标公司
       - 仅保留有效记录（ISVALID = 1）
       - 时效过滤：仅保留当前仍未解冻的记录（解冻日期为空，或解冻日期晚于当前日期）
       - 类型过滤：排除主动质押类冻结（FROZENRSNTYPE <> '1'），仅保留更偏被动风险的冻结类型
    
    3. 关联公告日期表获取最新公告日期
    
    4. 输出字段包括：被冻结股东名称、冻结数量（万股）、占其持股比例（%）、冻结类型、
       执行机关、冻结原因详情、冻结起始日、解冻日期、冻结期限、公告日期
    
    5. 按冻结起始日倒序排列，优先展示最新发生的冻结事件
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含股权冻结明细字段
    """
    # 步骤1：锁定目标公司
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    compname = company_info['COMPNAME']
    
    # 获取当前日期字符串（YYYYMMDD格式）
    current_date_str = datetime.now().strftime('%Y%m%d')
    
    # 步骤2和3：从股权冻结明细表提取高风险冻结记录，并关联公告日期表
    # 筛选条件：
    # 1. 时效过滤：解冻日期为空，或解冻日期晚于当前日期
    # 2. 类型过滤：排除主动质押（FROZENRSNTYPE <> '1'）
    freezing_sql = """
    SELECT 
        f.SHHOLDERNAME as 被冻结股东名称,
        f.FROZENSKAMT as 冻结数量,
        f.FROZENRTOH as 占其持股比例,
        CASE f.FROZENRSNTYPE
            WHEN '2' THEN '司法冻结'
            WHEN '4' THEN '轮候冻结'
            WHEN '3' THEN '质押式回购'
            WHEN '99' THEN '其他'
            ELSE '未分类'
        END as 冻结类型,
        f.LICGOVMT as 执行机关,
        f.FROZENRSN as 冻结原因详情,
        f.FROZENBEGDATE as 冻结起始日,
        f.UNFREEZEDATE as 解冻日期,
        f.FREEZINGPERIOD as 冻结期限,
        COALESCE(
            MAX(d.DECLAREDATE),
            f.LATESTPUBLISHDATE,
            f.FIRSTPUBLISHDATE
        ) as 公告日期
    FROM fcdb.tq_comp_freezingsk f
    LEFT JOIN fcdb.tq_comp_sfrzdate d
        ON f.SFRZID = d.SFRZID
        AND d.ISVALID = 1
        AND d.DECLAREDATE IS NOT NULL
        AND d.DECLAREDATE != ''
    WHERE f.COMPCODE = %s
      AND f.ISVALID = 1
      AND f.FROZENRSNTYPE <> '1'
      AND (
          f.UNFREEZEDATE IS NULL 
          OR f.UNFREEZEDATE = ''
          OR STR_TO_DATE(f.UNFREEZEDATE, '%%Y%%m%%d') > STR_TO_DATE(%s, '%%Y%%m%%d')
      )
    GROUP BY 
        f.ID,
        f.SHHOLDERNAME,
        f.FROZENSKAMT,
        f.FROZENRTOH,
        f.FROZENRSNTYPE,
        f.LICGOVMT,
        f.FROZENRSN,
        f.FROZENBEGDATE,
        f.UNFREEZEDATE,
        f.FREEZINGPERIOD,
        f.LATESTPUBLISHDATE,
        f.FIRSTPUBLISHDATE
    ORDER BY 
        CASE 
            WHEN f.FROZENBEGDATE IS NULL OR f.FROZENBEGDATE = '' THEN '19000101'
            ELSE STR_TO_DATE(f.FROZENBEGDATE, '%%Y%%m%%d')
        END DESC
    """
    
    freezing_results = execute_query(freezing_sql, (compcode, current_date_str))
    
    # 为每条记录添加公司上下文信息，并处理数值格式化
    results = []
    for freezing in freezing_results:
        result_row = dict(freezing)
        result_row['公司ID'] = compcode
        result_row['公司名称'] = compname
        
        # 格式化冻结数量（万股）
        if result_row.get('冻结数量') is not None:
            try:
                frozen_amount = float(result_row['冻结数量'])
                result_row['冻结数量'] = round(frozen_amount / 10000, 2) if frozen_amount > 0 else 0
            except (ValueError, TypeError):
                result_row['冻结数量'] = None
        
        # 格式化占其持股比例（%）
        if result_row.get('占其持股比例') is not None:
            try:
                frozen_ratio = float(result_row['占其持股比例'])
                result_row['占其持股比例'] = round(frozen_ratio * 100, 2) if frozen_ratio > 0 else 0
            except (ValueError, TypeError):
                result_row['占其持股比例'] = None
        
        results.append(result_row)
    
    return results
