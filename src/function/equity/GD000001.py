#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
第一大一致行动组 - 识别并输出一致行动组信息
"""

from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def GD000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：在目标公司最新一期股东快照中，识别并输出是否存在一致行动组；
    若存在，则进一步输出每个一致行动组的成员列表与合并持股比例，并提供组内成员的明细证据字段
    
    取数逻辑：
    Step 0: 锁定目标公司与最新一期股东快照
    - 在公司基础表中，按公司全称精确匹配目标公司，获取内部编码COMPCODE
    - 在股东快照表中，针对该公司取ENDDATE最大值，作为最新一期股东快照的截止日期
    - 后续所有一致行动判断与汇总，均仅在该最新ENDDATE的快照范围内进行
    
    Step 1: 判断目标公司是否存在一致行动组
    - 在股东快照表中筛选ACTCONCERTGROUP非空的记录，并按ACTCONCERTGROUP分组
    - 对每个分组计算成员数量和组内持股比例合计
    - 只要存在任意分组member_cnt >= 2，即可判定为存在一致行动组
    
    Step 2: 输出每个一致行动组是谁+合并持股多少（组层摘要）
    - 对所有有效一致行动组（成员数 >= 2），输出组级别汇总信息
    - 计算成员数、合并持股比例、成员列表（按持股比例从高到低拼接）
    
    Step 3: 输出一致行动组成员明细（逐条证据）
    - 将Step 2的组级摘要进一步拆解为成员级别的明细证据
    - 输出每个组内成员的完整信息，包括组号、股东排名、股东名称/代码、持股比例/数量、关系说明字段等
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数
    
    返回：
        List[Dict]: 查询结果列表，包含：
        - 如果不存在一致行动组：返回包含has_act_concert_group=0的单个字典
        - 如果存在一致行动组：返回包含组摘要和成员明细的列表
    """
    # Step 0: 锁定目标公司与最新一期股东快照
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    compname = company_info['COMPNAME']
    
    # 获取最新一期股东快照的截止日期
    max_enddate_sql = """
    SELECT MAX(ENDDATE) as max_enddate
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ISVALID = 1
    """
    
    max_enddate_result = execute_query(max_enddate_sql, (compcode,))
    if not max_enddate_result or not max_enddate_result[0].get('max_enddate'):
        return []
    
    max_enddate = max_enddate_result[0]['max_enddate']
    
    # Step 1: 判断是否存在一致行动组
    check_group_sql = """
    SELECT 
        ACTCONCERTGROUP,
        COUNT(*) as member_cnt,
        SUM(HOLDERRTO) as grp_hold_pct
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ENDDATE = %s
      AND ISVALID = 1
      AND ACTCONCERTGROUP IS NOT NULL
      AND ACTCONCERTGROUP != ''
    GROUP BY ACTCONCERTGROUP
    HAVING COUNT(*) >= 2
    """
    
    group_check_result = execute_query(check_group_sql, (compcode, max_enddate))
    
    # 统计所有组（包括成员数不足2的组）
    all_group_sql = """
    SELECT 
        COUNT(DISTINCT ACTCONCERTGROUP) as group_cnt_total
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ENDDATE = %s
      AND ISVALID = 1
      AND ACTCONCERTGROUP IS NOT NULL
      AND ACTCONCERTGROUP != ''
    """
    
    all_group_result = execute_query(all_group_sql, (compcode, max_enddate))
    group_cnt_total = all_group_result[0]['group_cnt_total'] if all_group_result else 0
    group_cnt_member_ge_2 = len(group_check_result)
    
    # 如果不存在有效一致行动组，返回判断结果
    if group_cnt_member_ge_2 == 0:
        return [{
            'has_act_concert_group': 0,
            'group_cnt_total': group_cnt_total,
            'group_cnt_member_ge_2': 0,
            '公司ID': compcode,
            '公司名称': compname,
            '最新报告期': max_enddate
        }]
    
    # Step 2: 输出每个一致行动组的组层摘要
    group_summary_sql = """
    SELECT 
        ACTCONCERTGROUP as 组号,
        COUNT(*) as member_cnt,
        SUM(HOLDERRTO) as grp_hold_pct,
        GROUP_CONCAT(
            CONCAT(SHHOLDERNAME, '(', ROUND(HOLDERRTO, 2), '%)')
            ORDER BY HOLDERRTO DESC
            SEPARATOR '；'
        ) as members
    FROM fcdb.tq_sk_shareholder
    WHERE COMPCODE = %s
      AND ENDDATE = %s
      AND ISVALID = 1
      AND ACTCONCERTGROUP IS NOT NULL
      AND ACTCONCERTGROUP != ''
    GROUP BY ACTCONCERTGROUP
    HAVING COUNT(*) >= 2
    ORDER BY grp_hold_pct DESC
    """
    
    group_summary_result = execute_query(group_summary_sql, (compcode, max_enddate))
    
    # 获取所有有效一致行动组的组号列表
    valid_groups = [row['组号'] for row in group_check_result]
    
    # Step 3: 输出一致行动组成员明细
    if valid_groups:
        placeholders = ','.join(['%s'] * len(valid_groups))
        member_detail_sql = f"""
        SELECT 
            ACTCONCERTGROUP as 组号,
            `RANK` as 股东排名,
            SHHOLDERNAME as 股东名称,
            SHHOLDERCODE as 股东代码,
            HOLDERRTO as 持股比例,
            HOLDERAMT as 持股数量,
            SHHOLDERRELEMEMO as 关系说明字段,
            SHHOLDRELEGROUP as 关系组
        FROM fcdb.tq_sk_shareholder
        WHERE COMPCODE = %s
          AND ENDDATE = %s
          AND ISVALID = 1
          AND ACTCONCERTGROUP IS NOT NULL
          AND ACTCONCERTGROUP != ''
          AND ACTCONCERTGROUP IN ({placeholders})
        ORDER BY ACTCONCERTGROUP, HOLDERRTO DESC
        """
        
        member_detail_result = execute_query(member_detail_sql, (compcode, max_enddate) + tuple(valid_groups))
    else:
        member_detail_result = []
    
    # 组合返回结果
    results = []
    
    # 首先添加判断结果
    results.append({
        'has_act_concert_group': 1,
        'group_cnt_total': group_cnt_total,
        'group_cnt_member_ge_2': group_cnt_member_ge_2,
        '公司ID': compcode,
        '公司名称': compname,
        '最新报告期': max_enddate,
        'result_type': '判断结果'
    })
    
    # 添加组层摘要
    for summary in group_summary_result:
        results.append({
            '组号': summary['组号'],
            '成员数': summary['member_cnt'],
            '合并持股比例': round(summary['grp_hold_pct'], 4) if summary['grp_hold_pct'] else None,
            '成员列表': summary['members'],
            '公司ID': compcode,
            '公司名称': compname,
            '最新报告期': max_enddate,
            'result_type': '组层摘要'
        })
    
    # 添加成员明细
    for detail in member_detail_result:
        results.append({
            '组号': detail['组号'],
            '股东排名': detail['股东排名'],
            '股东名称': detail['股东名称'],
            '股东代码': detail['股东代码'],
            '持股比例': round(detail['持股比例'], 4) if detail['持股比例'] else None,
            '持股数量': detail['持股数量'],
            '关系说明字段': detail['关系说明字段'],
            '关系组': detail['关系组'],
            '公司ID': compcode,
            '公司名称': compname,
            '最新报告期': max_enddate,
            'result_type': '成员明细'
        })
    
    return results
