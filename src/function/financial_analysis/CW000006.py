#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公告目录文件表 - financial_analysis_announcement_directory_10
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000006(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询公告目录文件，获取年报和半年报的PDF链接，用于后续解析非经常性损益调整项
    
    取数逻辑：
    （1）查询企业是否上市
    用户入参公司名称，通过公司名称查询公司是否上市
    查询"机构资料表（TQ_COMP_INFO）"，COMPNAME=用户入参公司名称，且ISVALID（是否有效）=1
    若查得数据，获取COMPCODE（机构内码）&ISLIST（是否上市）
    若ISLIST=1，则公司为上市公司，需要查询股票年报
    若未查到或ISLIST=0，则公司为非上市公司，需要尝试查询债券年报
    （2）股票公告获取
    若ISLIST=1，则公司为上市公司，需要查询股票年报
    通过COMPCODE（机构内码）查询"公告信息(TQ_SK_ANNOUNCEMT)"，ANNTYPE（全文类型）=008（年报） or 021（半年报），且ISVALID（是否有效）=1，取DECLAREDATE（公告日期）取近3年的（N-1、N-2、N-3，参考取数的三种情况）+最近1年的半年报，若存在多条取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条
    获取ANNOUNCEMTID（公告ID）
    关联查询"公告目录文件表（TQ_OA_ANNTFILE）"的RELAID（对应编码）字段
    通过ANNOUNCEMTID（公告ID）=RELAID（对应编码）且ISVALID=1，获取对应的FILELINK（路径相对目录）
    下载或调用附件：使用域名链接获取公告原文：https：//hwfile.finchina.com/MRGG/拼接【TQ_OA_ANNTFILE公告目录文件表】中的【FILELINK路径】
    样例：https://hwfile.finchina.com/MRGG/ZJHSBG/2025/2025-10/2025-10-21/11522006.pdf
    (PS：TQ_OA_ANNTFILE表中的FILELINK"\\"需要替换为"/")
    （3）债券公告获取
    若未查到或ISLIST=0，则公司为非上市公司，需要尝试查询债券年报
    查询"债券当事人（TQ_BD_PARTY）"，PARTYNAME=用户入参公司名称，且PARTYCODE=25 or 10，且ISVALID（是否有效）=1，获取SECURITYID
    会存在多条SECURITYID，可以都进行获取
    通过SECURITYID关联"债券公告新分类表（TQ_BD_NEWANNTTYPE）"，TYPESC=104004（年报）or 104003（中报），且ISVALID=1，去DECLAREDATE（公告日期）取近3年的（N-1、N-2、N-3）+最近1年的中报，若存在多条取ENTRYDATE（录入日期）&ENTRYTIME（录入时间）最新的一条
    获取ANNOUNCEMTID（公告分类编码）
    关联查询"公告目录文件表（ODS_TQ_OA_ANNTFILE_FCDB）"的RELAID（对应编码）字段
    通过ANNOUNCEMTID（公告分类编码）=RELAID（对应编码）且ISVALID=1，获取对应的FILELINK（路径相对目录）
    下载或调用附件：使用域名链接获取公告原文：https：//hwfile.finchina.com/MRGG/拼接【TQ_OA_ANNTFILE公告目录文件表】中的【FILELINK路径】
    样例：https://hwfile.finchina.com/MRGG/ZJHSBG/2025/2025-10/2025-10-21/11522006.pdf(PS：TQ_OA_ANNTFILE表中的FILELINK"\\"需要替换为"/")
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表，包含公告文件链接等信息
    """
    # 步骤1：查询公司代码和是否上市
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    islist = company_info.get('ISLIST', 0)
    
    # 步骤2：根据当前日期计算时间范围
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    # 确定报告年度（近3年+最近1年半年报）
    if 4 <= current_month <= 7:
        report_years = [current_year - 1, current_year - 2, current_year - 3]
        report_years_with_half = report_years + [current_year - 1]  # 包含半年报
    elif current_month >= 8:
        report_years = [current_year - 1, current_year - 2, current_year - 3]
        report_years_with_half = report_years + [current_year]  # 包含半年报
    else:
        report_years = [current_year - 2, current_year - 3, current_year - 4]
        report_years_with_half = report_years + [current_year - 1]  # 包含半年报
    
    results = []
    
    # 步骤3：根据是否上市选择查询方式
    if islist == 1:
        # 上市公司：查询股票公告
        # 计算日期范围（近3年）
        min_date = f"{min(report_years)}0101"
        max_date = f"{current_year}1231"
        
        sql = """
        SELECT 
            ann.ANNOUNCEMTID as 公告ID,
            ann.DECLAREDATE as 公告日期,
            ann.ANNTYPE as 全文类型,
            file.FILELINK as 文件路径,
            ann.ENTRYDATE,
            ann.ENTRYTIME
        FROM fcdb.tq_sk_announcemt ann
        INNER JOIN fcdb.tq_oa_anntfile file ON ann.ANNOUNCEMTID = file.RELAID
        WHERE ann.COMPCODE = %s
          AND ann.ISVALID = 1
          AND file.ISVALID = 1
          AND ann.ANNTYPE IN ('008', '021')
          AND ann.DECLAREDATE >= %s
          AND ann.DECLAREDATE <= %s
        ORDER BY ann.DECLAREDATE DESC,
                 ann.ENTRYDATE DESC, ann.ENTRYTIME DESC
        """
        
        query_results = execute_query(sql, (compcode, min_date, max_date))
        
        # 去重：同一公告日期只保留一条
        seen_dates = set()
        for row in query_results:
            declaredate = row.get('公告日期', '')
            if declaredate and declaredate not in seen_dates:
                seen_dates.add(declaredate)
                filelink = row.get('文件路径', '')
                if filelink:
                    # 替换反斜杠为正斜杠
                    filelink = filelink.replace('\\', '/')
                    # 构建完整URL
                    file_url = f"https://hwfile.finchina.com/MRGG/{filelink}"
                    
                    results.append({
                        '公司名称': company_name,
                        '机构内码': compcode,
                        '公告ID': row.get('公告ID'),
                        '公告日期': declaredate,
                        '全文类型': row.get('全文类型'),
                        '文件链接': file_url,
                        '公告类型': '股票公告'
                    })
    else:
        # 非上市公司：查询债券公告
        # 先查询债券当事人
        party_sql = """
        SELECT DISTINCT SECURITYID
        FROM fcdb.tq_bd_party
        WHERE PARTYNAME = %s
          AND PARTYCODE IN ('25', '10')
          AND ISVALID = 1
        """
        party_results = execute_query(party_sql, (company_name,))
        
        if party_results:
            security_ids = [r['SECURITYID'] for r in party_results]
            placeholders = ','.join(['%s'] * len(security_ids))
            
            # 计算日期范围
            min_date = f"{min(report_years)}0101"
            max_date = f"{current_year}1231"
            
            # 查询债券公告
            bond_sql = f"""
            SELECT 
                bd.ANNOUNCEMTID as 公告分类编码,
                bd.DECLAREDATE as 公告日期,
                bd.TYPESC as 类型代码,
                file.FILELINK as 文件路径,
                bd.ENTRYDATE,
                bd.ENTRYTIME
            FROM fcdb.tq_bd_newannttype bd
            INNER JOIN fcdb.ods_tq_oa_anntfile_fcdb file ON bd.ANNOUNCEMTID = file.RELAID
            WHERE bd.SECURITYID IN ({placeholders})
              AND bd.ISVALID = 1
              AND file.ISVALID = 1
              AND bd.TYPESC IN ('104004', '104003')
              AND bd.DECLAREDATE >= %s
              AND bd.DECLAREDATE <= %s
            ORDER BY bd.DECLAREDATE DESC,
                     bd.ENTRYDATE DESC, bd.ENTRYTIME DESC
            """
            
            query_results = execute_query(bond_sql, tuple(security_ids + [min_date, max_date]))
            
            # 去重
            seen_dates = set()
            for row in query_results:
                declaredate = row.get('公告日期', '')
                if declaredate and declaredate not in seen_dates:
                    seen_dates.add(declaredate)
                    filelink = row.get('文件路径', '')
                    if filelink:
                        filelink = filelink.replace('\\', '/')
                        file_url = f"https://hwfile.finchina.com/MRGG/{filelink}"
                        
                        results.append({
                            '公司名称': company_name,
                            '机构内码': compcode,
                            '公告ID': row.get('公告分类编码'),
                            '公告日期': declaredate,
                            '类型代码': row.get('类型代码'),
                            '文件链接': file_url,
                            '公告类型': '债券公告'
                        })
    
    # 注意：非经常性损益调整项需要从PDF文件中解析，这里只返回文件链接
    # 实际解析需要调用PDF解析工具
    
    return results
