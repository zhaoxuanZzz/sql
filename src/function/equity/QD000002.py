#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
股权抵制押 - equity_pledge_info
"""
from typing import List, Dict, Any

from common.db_utils import execute_query
from common.company_utils import get_company_code


def QD000002(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询目标公司及其合并范围内子公司的股权质押信息，并标注主体范围
    
    取数逻辑：
    1. 先拿到目标公司合并范围内子公司清单（或集团成员清单）
    2. 对每个主体循环跑同一套目标公司地址押的逻辑
    3. 最终汇总时加一列"主体范围"（本公司/并表子公司/其他）
    
    参数：
        company_name: 公司名称
        **kwargs: 其他可选参数
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含股权质押信息字段和主体范围标识
    """
    # 步骤1：锁定目标公司
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    main_compcode = company_info['COMPCODE']
    main_compname = company_info['COMPNAME']
    
    # 步骤2：获取合并范围内子公司清单（或集团成员清单）
    # 通过tq_group_member_lc表获取集团成员，其中SITCODE或SITCODE2为目标公司代码
    group_members_sql = """
    SELECT DISTINCT
        MNAME as member_name,
        ITCODE as member_code,
        ITCODE2 as member_code2,
        MEMBERTYPE as member_type,
        RELATIONSHIP as relationship,
        INDIRECTHOLDERRTO as indirect_hold_ratio,
        MEMBERLEVEL as member_level,
        MEMBERLEVELLAB as member_level_label
    FROM fcdb.tq_group_member_lc
    WHERE (SITCODE = %s OR SITCODE2 = %s)
      AND ISVALID = 1
    """
    
    group_members = execute_query(group_members_sql, (main_compcode, main_compcode))
    
    # 构建所有需要查询的主体列表（包括目标公司本身）
    entities_to_query = []
    
    # 添加目标公司（标记为本公司）
    entities_to_query.append({
        'compcode': main_compcode,
        'compname': main_compname,
        'entity_scope': '本公司',
        'member_type': None
    })
    
    # 添加并表子公司（通过MEMBERTYPE判断，通常MEMBERTYPE=1表示持股成员，可能是并表子公司）
    # 这里假设MEMBERTYPE=1且INDIRECTHOLDERRTO>=50的为并表子公司
    for member in group_members:
        member_code = member.get('member_code') or member.get('member_code2')
        if not member_code:
            continue
        
        # 判断是否为并表子公司（通常持股比例>=50%或控制权较高）
        indirect_ratio = member.get('indirect_hold_ratio', 0) or 0
        member_type = member.get('member_type', '')
        
        # 如果持股比例>=50%或成员类型为持股成员，标记为并表子公司
        if indirect_ratio >= 50 or member_type == '1':
            entity_scope = '并表子公司'
        else:
            entity_scope = '其他'
        
        entities_to_query.append({
            'compcode': member_code,
            'compname': member.get('member_name', ''),
            'entity_scope': entity_scope,
            'member_type': member_type
        })
    
    # 步骤3：对每个主体循环执行地址押查询逻辑
    all_results = []
    
    for entity in entities_to_query:
        entity_compcode = entity['compcode']
        entity_compname = entity['compname']
        entity_scope = entity['entity_scope']
        
        # 获取该主体的证券代码（SECODE）
        # 通过tq_oa_stcode表获取，优先取有效的、上市状态的证券
        secode_sql = """
        SELECT DISTINCT SECODE, SYMBOL, SESNAME
        FROM fcdb.tq_oa_stcode
        WHERE COMPCODE = %s
          AND ISVALID = 1
          AND LISTSTATUS = '1'
        ORDER BY ENTRYDATE DESC, ENTRYTIME DESC
        LIMIT 1
        """
        
        secode_result = execute_query(secode_sql, (entity_compcode,))
        
        if not secode_result:
            # 如果没有找到证券代码，尝试通过tq_sk_basicinfo表查询
            secode_sql2 = """
            SELECT DISTINCT SECODE, SYMBOL, SESNAME
            FROM fcdb.tq_sk_basicinfo
            WHERE COMPCODE = %s
              AND ISVALID = 1
              AND LISTSTATUS = '1'
            ORDER BY ENTRYDATE DESC, ENTRYTIME DESC
            LIMIT 1
            """
            secode_result = execute_query(secode_sql2, (entity_compcode,))
        
        if not secode_result:
            # 如果仍然没有找到证券代码，跳过该主体
            continue
        
        secode = secode_result[0].get('SECODE')
        
        # 查询该主体的股权质押信息（地址押逻辑）
        # 通过tq_comp_srpledge表查询，使用SECODE关联
        pledge_sql = """
        SELECT 
            FIRSTPUBLISHDATE as 公告日期,
            SYMBOL as 证券代码,
            SESNAME as 证券简称,
            SHHOLDERCODE as 股东代码,
            SHHOLDERNAME as 股东名称,
            PLEDGEENAME as 质押方,
            FROZENSKAMT as 质押股数,
            FROZENRTOH as 占持股比,
            FROZENRTOT as 占总股本比,
            TCLOSE as 质押日收盘价,
            EXCOMPPRICES as 质押日收盘价前复权价,
            ALERTLINE as 预警线,
            STOPLINE as 平仓线,
            FROZENBEGDATE as 质押日期,
            UNFREEZEDATE as 解押日期,
            LATESTPUBLISHDATE as 更新日期,
            DATETYPE as 日期类型
        FROM fcdb.tq_comp_srpledge
        WHERE SECODE = %s
          AND ISVALID = 1
        ORDER BY FROZENBEGDATE DESC, FIRSTPUBLISHDATE DESC
        """
        
        pledge_results = execute_query(pledge_sql, (secode,))
        
        # 为每条质押记录添加主体信息
        for pledge in pledge_results:
            result_row = dict(pledge)
            result_row['主体范围'] = entity_scope
            result_row['主体公司代码'] = entity_compcode
            result_row['主体公司名称'] = entity_compname
            all_results.append(result_row)
    
    return all_results
