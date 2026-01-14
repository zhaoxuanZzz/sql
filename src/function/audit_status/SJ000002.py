#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
违规当事人表 - audit_status_violation_party_02
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def SJ000002(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询违规当事人数据，基于审计报告中的注册会计师信息
    
    取数逻辑：
    1.PARTYNAME(当事人名称)=CPA（注册会计师），CPA是通过对上述审计报告表查询获得的字段，多个注册会计师在CPA字段内用顿号隔开，因此CPA字段存在多个注册会计师的，要转换成多个当事人名称
    2.筛选条件：
    （1）ISVALID=1；
    （2）RELETYPE（与主体公司关系）=12=注册会计师；
    （3）取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）为3年内的数据；
    3.缺失值处理，若字段为空或null，则取值留空；
    4.金额单位为"万元"
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含违规当事人字段
    """
    # 步骤1：先查询审计报告获取CPA字段
    from function.audit_status.audit_status_audit_report_01 import audit_status_audit_report_01
    
    audit_reports = audit_status_audit_report_01(company_name)
    if not audit_reports:
        return []
    
    # 步骤2：提取所有CPA（注册会计师）名称
    cpa_names = set()
    for report in audit_reports:
        cpa = report.get('注册会计师')
        if cpa:
            # CPA字段可能包含多个名称，用顿号分隔
            names = [name.strip() for name in str(cpa).split('、') if name.strip()]
            cpa_names.update(names)
    
    if not cpa_names:
        return []
    
    # 步骤3：计算时间范围（3年内）
    three_years_ago = datetime.now() - timedelta(days=3*365)
    min_entry_date = three_years_ago.strftime('%Y%m%d')
    
    # 步骤4：查询违规当事人表
    # 构建IN子句
    cpa_list = list(cpa_names)
    placeholders = ','.join(['%s'] * len(cpa_list))
    
    sql = f"""
    SELECT 
        vp.PARTYNAME as 当事人名称,
        vp.VIORESCNAME as 违规处罚原因,
        vp.VIOTYPECNAME as 违规处罚类型,
        vp.RELETYPE as 与主体公司关系,
        vp.PENALTYAMT as 处罚金额,
        vp.VIOMOD as 违规性质,
        vp.CONILLINCOME as 没收违法所得,
        vp.FORFEITUREAMT as 罚没金额,
        vp.CURRENCY as 币种,
        vp.ISIMPORTANT as 是否重大影响,
        vp.VIORESCODEN as 违规原因类型,
        vp.VIOTYPECODEN as 处罚类型,
        vp.DUTY as 个人所属职务
    FROM fcdb.tq_comp_vioparty vp
    WHERE vp.PARTYNAME IN ({placeholders})
      AND vp.ISVALID = 1
      AND vp.RELETYPE = '12'
      AND vp.ENTRYDATE >= %s
    ORDER BY vp.ENTRYDATE DESC, vp.ENTRYTIME DESC
    """
    
    params = cpa_list + [min_entry_date]
    results = execute_query(sql, tuple(params))
    
    return results
