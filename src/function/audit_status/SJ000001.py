#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
审计报告 - audit_status_audit_report_01
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def SJ000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询审计报告数据，包括近3年的审计报告
    
    取数逻辑：
    1.查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）
    2.通过COMPCODE（机构内码）查询"审计报告表（TQ_FIN_AUDITREPORT）"，筛选条件如下：
    （1）取近3年的审计报告数据：获取AUDITDATE大于等于【N-3年1231】的所有数据；
    （2）ISVALID=1；
    3. 若筛选后同一审计日期同一报告日期存在多条数据，按照AUDITNO、REPORTDATE、AUDITDATE、DECLAREDATE、DOMACCFIRM、FGNACCFIRM去重，取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条；
    4.缺失值处理，若字段为空或null，则取值留空；
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，每个字典包含审计报告字段
    """
    # 步骤1：查询公司代码
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    
    # 步骤2：计算时间范围（近3年）
    current_year = datetime.now().year
    min_audit_date = f"{current_year - 3}1231"
    
    # 步骤3：构建SQL查询
    sql = """
    SELECT 
        ci.COMPNAME as 公司名称,
        ci.COMPCODE as 机构内码,
        ar.REPORTDATE as 报表日期,
        ar.AUDITNO as 审计序号,
        ar.AUDITDATE as 审计日期,
        ar.AUDITOPINION as 审计意见,
        ar.DOMACCFIRM as 境内会计师事务所,
        ar.FGNACCFIRM as 境外会计师事务所,
        ar.CPA as 注册会计师,
        ar.DECLAREDATE as 公告日期,
        ar.ENTRYDATE,
        ar.ENTRYTIME
    FROM fcdb.tq_fin_auditreport ar
    INNER JOIN fcdb.tq_comp_info ci ON ar.COMPCODE = ci.COMPCODE
    WHERE ar.COMPCODE = %s
      AND ar.ISVALID = 1
      AND ar.AUDITDATE >= %s
    ORDER BY ar.AUDITDATE DESC, ar.REPORTDATE DESC, 
             ar.ENTRYDATE DESC, ar.ENTRYTIME DESC
    """
    
    results = execute_query(sql, (compcode, min_audit_date))
    
    # 步骤4：去重处理 - 按照AUDITNO、REPORTDATE、AUDITDATE、DECLAREDATE、DOMACCFIRM、FGNACCFIRM去重
    seen_keys = set()
    deduplicated_results = []
    
    for row in results:
        key = (
            row.get('审计序号', ''),
            row.get('报表日期', ''),
            row.get('审计日期', ''),
            row.get('公告日期', ''),
            row.get('境内会计师事务所', ''),
            row.get('境外会计师事务所', '')
        )
        if key not in seen_keys:
            seen_keys.add(key)
            deduplicated_results.append(row)
    
    # 清理临时字段
    final_results = []
    for row in deduplicated_results:
        result_row = dict(row)
        if 'ENTRYDATE' in result_row:
            del result_row['ENTRYDATE']
        if 'ENTRYTIME' in result_row:
            del result_row['ENTRYTIME']
        final_results.append(result_row)
    
    return final_results
