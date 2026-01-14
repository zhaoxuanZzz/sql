#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股权穿透查询工具
通过SQL递归查询目标公司的股东信息，最多穿透6层，生成树状结构
"""

import pymysql
import json
import argparse
import os
from typing import Dict, List, Set, Optional, Any


class EquityPenetration:
    """股权穿透查询类"""
    
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        """
        初始化数据库连接
        
        Args:
            host: 数据库主机
            port: 数据库端口
            database: 数据库名
            user: 用户名
            password: 密码
        """
        self.db_config = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password,
            'charset': 'utf8mb4',
            'cursorclass': pymysql.cursors.DictCursor
        }
        self.connection = None
    
    def connect(self):
        """建立数据库连接"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            return True
        except Exception as e:
            print(f"数据库连接失败: {e}")
            return False
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
    
    def get_company_code(self, company_name: str) -> Optional[Dict[str, Any]]:
        """
        根据公司名称查询公司代码
        
        Args:
            company_name: 公司名称
            
        Returns:
            包含ITCODE, ITCODE2, ITNAME的字典，如果未找到返回None
        """
        sql = """
        SELECT ITCODE, ITCODE2, ITNAME 
        FROM fcdb.tcr0001_v2 
        WHERE ITNAME = %s AND FLAG IN (0, 2) 
        LIMIT 1
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (company_name,))
                result = cursor.fetchone()
                return result
        except Exception as e:
            print(f"查询公司代码失败: {e}")
            return None
    
    def get_shareholders(self, company_code: str) -> List[Dict[str, Any]]:
        """
        查询指定公司的直接股东（单个查询，用于兼容）
        
        Args:
            company_code: 公司代码（8位或10位）
            
        Returns:
            股东信息列表
        """
        return self.get_shareholders_batch([company_code]).get(company_code, [])
    
    def get_shareholders_batch(self, company_codes: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """
        批量查询多个公司的直接股东
        
        Args:
            company_codes: 公司代码列表（8位或10位）
            
        Returns:
            字典，key为公司代码，value为该公司的股东信息列表
        """
        if not company_codes:
            return {}
        
        # 构建代码映射：同时支持8位和10位代码匹配
        # 对于每个输入代码，生成所有可能的匹配形式（8位、10位、以及10位的前8位）
        all_codes_to_query = set()
        code_mapping = {}  # 查询用的代码 -> 原始输入代码列表
        
        for code in company_codes:
            if not code:
                continue
            all_codes_to_query.add(code)
            if code not in code_mapping:
                code_mapping[code] = []
            code_mapping[code].append(code)
            
            # 如果是10位代码，也添加8位版本
            if len(code) == 10:
                code_8 = code[:8]
                all_codes_to_query.add(code_8)
                if code_8 not in code_mapping:
                    code_mapping[code_8] = []
                code_mapping[code_8].append(code)
            # 如果是8位代码，也尝试匹配10位（通过前缀匹配）
            elif len(code) == 8:
                # 8位代码可能匹配10位代码的前8位
                pass  # 已经在all_codes_to_query中添加了
        
        if not all_codes_to_query:
            return {code: [] for code in company_codes}
        
        # 构建IN子句的占位符
        all_codes_list = list(all_codes_to_query)
        placeholders = ','.join(['%s'] * len(all_codes_list))
        sql = f"""
        SELECT 
            ITCODE,
            ITCODE2,
            CR0002_001 AS shareholder_type,
            CR0002_002 AS shareholder_code_8,
            CR0002_011 AS shareholder_code_10,
            CR0002_003 AS shareholder_name,
            CR0002_004 AS equity_ratio,
            CR0002_007 AS equity_amount
        FROM fcdb.tcr0002_v2_1
        WHERE (ITCODE IN ({placeholders}) OR ITCODE2 IN ({placeholders}))
            AND FLAG IN (0, 2)
            AND CR0002_001 IS NOT NULL
        ORDER BY ITCODE, ITCODE2, CR0002_004 DESC
        """
        try:
            with self.connection.cursor() as cursor:
                # 执行查询，参数需要重复两次（ITCODE和ITCODE2）
                cursor.execute(sql, all_codes_list + all_codes_list)
                results = cursor.fetchall()
                
                # 按原始输入的公司代码分组
                shareholders_dict = {}
                for result in results:
                    # 转换Decimal类型为float
                    if result.get('equity_ratio') is not None:
                        result['equity_ratio'] = float(result['equity_ratio'])
                    if result.get('equity_amount') is not None:
                        result['equity_amount'] = float(result['equity_amount'])
                    
                    # 确定匹配的原始输入代码
                    # 优先匹配ITCODE，其次ITCODE2
                    matched_codes = set()
                    result_itcode = result.get('ITCODE')
                    result_itcode2 = result.get('ITCODE2')
                    
                    if result_itcode and result_itcode in code_mapping:
                        matched_codes.update(code_mapping[result_itcode])
                    if result_itcode2 and result_itcode2 in code_mapping:
                        matched_codes.update(code_mapping[result_itcode2])
                    # 如果ITCODE2是10位，也尝试匹配其前8位
                    if result_itcode2 and len(result_itcode2) == 10:
                        code_8 = result_itcode2[:8]
                        if code_8 in code_mapping:
                            matched_codes.update(code_mapping[code_8])
                    
                    # 移除ITCODE和ITCODE2字段，只保留股东信息
                    shareholder_info = {k: v for k, v in result.items() 
                                      if k not in ['ITCODE', 'ITCODE2']}
                    
                    # 将股东信息添加到所有匹配的原始代码
                    for orig_code in matched_codes:
                        if orig_code not in shareholders_dict:
                            shareholders_dict[orig_code] = []
                        shareholders_dict[orig_code].append(shareholder_info)
                
                # 确保所有输入的公司代码都有对应的条目（即使为空列表）
                for code in company_codes:
                    if code not in shareholders_dict:
                        shareholders_dict[code] = []
                
                return shareholders_dict
        except Exception as e:
            print(f"批量查询股东信息失败: {e}")
            import traceback
            traceback.print_exc()
            return {code: [] for code in company_codes}
    
    def is_state_owned(self, company_code: str) -> bool:
        """
        判断是否为国资控制主体（单个查询，用于兼容）
        
        Args:
            company_code: 公司代码（8位）
            
        Returns:
            如果是国资控制主体返回True，否则返回False
        """
        result = self.is_state_owned_batch([company_code])
        return result.get(company_code, False)
    
    def is_state_owned_batch(self, company_codes: List[str]) -> Dict[str, bool]:
        """
        批量判断多个公司是否为国资控制主体
        
        Args:
            company_codes: 公司代码列表（8位）
            
        Returns:
            字典，key为公司代码，value为是否为国资控制主体
        """
        if not company_codes:
            return {}
        
        # 过滤掉None和空字符串
        valid_codes = [code for code in company_codes if code and len(code) >= 8]
        if not valid_codes:
            return {code: False for code in company_codes}
        
        # 提取8位代码
        codes_8 = [code[:8] if len(code) > 8 else code for code in valid_codes]
        
        # 构建IN子句的占位符
        placeholders = ','.join(['%s'] * len(codes_8))
        sql = f"""
        SELECT DISTINCT COMPCODE
        FROM fcdb.tq_comp_orgtype
        WHERE COMPCODE IN ({placeholders})
            AND ISVALID = 1
            AND ORGTYPECODE IN ('A01', 'A02', 'A03')
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(sql, codes_8)
                results = cursor.fetchall()
                
                # 构建结果字典
                state_owned_codes = {row['COMPCODE'] for row in results}
                result_dict = {}
                
                # 匹配原始代码和8位代码
                for code in company_codes:
                    if not code:
                        result_dict[code] = False
                        continue
                    code_8 = code[:8] if len(code) >= 8 else code
                    result_dict[code] = code_8 in state_owned_codes
                
                return result_dict
        except Exception as e:
            # 如果查询失败，默认返回False
            print(f"批量查询国资信息失败: {e}")
            return {code: False for code in company_codes}
    
    def should_penetrate(self, shareholder_info: Dict[str, Any], depth: int, max_depth: int, 
                         company_code: Optional[str] = None) -> bool:
        """
        判断是否继续穿透（单个查询版本，用于兼容）
        
        Args:
            shareholder_info: 股东信息字典
            depth: 当前层级
            max_depth: 最大层级
            company_code: 股东公司代码（8位），用于判断是否为国资
            
        Returns:
            如果应该继续穿透返回True，否则返回False
        """
        # 判断是否为国资（如果需要）
        is_state_owned = False
        if company_code:
            is_state_owned = self.is_state_owned(company_code)
        
        return self.should_penetrate_with_state_check(shareholder_info, depth, max_depth, is_state_owned)
    
    def should_penetrate_with_state_check(self, shareholder_info: Dict[str, Any], depth: int, max_depth: int, 
                                         is_state_owned: bool = False) -> bool:
        """
        判断是否继续穿透（使用已查询的国资结果）
        
        Args:
            shareholder_info: 股东信息字典
            depth: 当前层级
            max_depth: 最大层级
            is_state_owned: 是否为国资控制主体（已查询的结果）
            
        Returns:
            如果应该继续穿透返回True，否则返回False
        """
        # 1. 达到最大层数
        if depth >= max_depth:
            return False
        
        shareholder_type = shareholder_info.get('shareholder_type', '')
        if not shareholder_type:
            return False
        
        # 2. 股东类型为"自然人"或包含"个人"
        if '自然人' in shareholder_type or '个人' in shareholder_type:
            return False
        
        # 3. 股东类型包含"基金"且为"LP"（有限合伙人）
        if '基金' in shareholder_type and 'LP' in shareholder_type:
            return False
        
        # 4. 股东类型包含"通道"
        if '通道' in shareholder_type:
            return False
        
        # 5. 判断是否为国资控制主体（使用传入的结果，避免重复查询）
        if is_state_owned:
            return False
        
        # 6. 其他企业法人继续穿透
        return True
    
    def penetrate_equity_batch(self, root_company_code: str, root_company_name: str, 
                              max_depth: int = 6) -> Dict[str, Any]:
        """
        按层级批量查询股权穿透（优化版本，减少数据库查询次数）
        
        Args:
            root_company_code: 根公司代码
            root_company_name: 根公司名称
            max_depth: 最大穿透层数
            
        Returns:
            树状结构节点字典
        """
        # 初始化根节点
        root_node = {
            "company_code": root_company_code,
            "company_name": root_company_name,
            "shareholder_type": "",
            "equity_ratio": 100.0,
            "equity_amount": 0.0,
            "depth": 0,
            "should_penetrate": True,
            "is_state_owned": False,
            "children": []
        }
        
        # 用于存储每个层级的节点信息
        # key: (company_code, parent_code), value: node_info
        nodes_by_code = {root_company_code: root_node}
        
        # 用于存储每个层级的公司代码列表，按层级组织
        # level -> list of (company_code, company_name, parent_code, equity_ratio, shareholder_type, equity_amount)
        level_companies = {
            0: [(root_company_code, root_company_name, None, 100.0, "", 0.0)]
        }
        
        # 已访问的公司集合（防止循环）
        # 注意：根节点需要查询，所以不在初始化时添加到visited
        visited = set()
        
        # 按层级遍历
        for current_depth in range(max_depth):
            next_level_companies = []
            
            # 收集当前层级所有需要查询的公司代码
            current_level_codes = []
            current_level_info = {}  # code -> (name, parent_code, equity_ratio, shareholder_type, equity_amount)
            
            for company_code, company_name, parent_code, equity_ratio, shareholder_type, equity_amount in level_companies.get(current_depth, []):
                # 根节点（depth=0）总是需要查询，其他节点需要检查是否已访问（防止循环）
                if current_depth == 0 or company_code not in visited:
                    current_level_codes.append(company_code)
                    current_level_info[company_code] = (company_name, parent_code, equity_ratio, shareholder_type, equity_amount)
            
            if not current_level_codes:
                break
            
            # 批量查询当前层级所有公司的股东信息
            print(f"查询第{current_depth + 1}层，共{len(current_level_codes)}家公司...")
            shareholders_dict = self.get_shareholders_batch(current_level_codes)
            
            # 批量查询当前层级所有公司是否为国资（只查询8位代码）
            codes_8_for_state_check = []
            code_mapping = {}  # 8位代码 -> 原始代码列表
            for code in current_level_codes:
                if code and len(code) >= 8:
                    code_8 = code[:8] if len(code) > 8 else code
                    codes_8_for_state_check.append(code_8)
                    if code_8 not in code_mapping:
                        code_mapping[code_8] = []
                    code_mapping[code_8].append(code)
            
            state_owned_dict = {}
            if codes_8_for_state_check:
                state_owned_8 = self.is_state_owned_batch(codes_8_for_state_check)
                # 将8位代码的结果映射回原始代码
                for code_8, is_state in state_owned_8.items():
                    for orig_code in code_mapping.get(code_8, []):
                        state_owned_dict[orig_code] = is_state
            
            # 第一遍：收集所有股东的8位代码，用于批量查询国资信息
            all_shareholder_codes_8 = set()
            for company_code in current_level_codes:
                shareholders = shareholders_dict.get(company_code, [])
                for shareholder in shareholders:
                    shareholder_code_8 = shareholder.get('shareholder_code_8')
                    if shareholder_code_8:
                        all_shareholder_codes_8.add(shareholder_code_8)
            
            # 批量查询所有股东的国资信息
            shareholder_state_owned = {}
            if all_shareholder_codes_8:
                shareholder_state_owned_8 = self.is_state_owned_batch(list(all_shareholder_codes_8))
                shareholder_state_owned = shareholder_state_owned_8
            
            # 第二遍：处理每个公司的股东信息
            for company_code in current_level_codes:
                company_name, parent_code, equity_ratio, shareholder_type, equity_amount = current_level_info[company_code]
                # 查询完股东信息后，添加到visited集合（防止循环）
                visited.add(company_code)
                
                # 获取该公司的股东列表
                shareholders = shareholders_dict.get(company_code, [])
                
                # 获取或创建当前节点
                if company_code not in nodes_by_code:
                    node = {
                        "company_code": company_code,
                        "company_name": company_name,
                        "shareholder_type": shareholder_type,
                        "equity_ratio": equity_ratio,
                        "equity_amount": equity_amount,
                        "depth": current_depth + 1,
                        "should_penetrate": False,
                        "is_state_owned": state_owned_dict.get(company_code, False),
                        "children": []
                    }
                    nodes_by_code[company_code] = node
                else:
                    node = nodes_by_code[company_code]
                
                # 如果没有股东信息，标记为叶子节点
                if not shareholders:
                    node["should_penetrate"] = False
                    continue
                
                # 处理每个股东
                for shareholder in shareholders:
                    shareholder_code_8 = shareholder.get('shareholder_code_8')
                    shareholder_code_10 = shareholder.get('shareholder_code_10')
                    shareholder_name = shareholder.get('shareholder_name', '')
                    shareholder_type = shareholder.get('shareholder_type', '')
                    sh_equity_ratio = shareholder.get('equity_ratio', 0.0)
                    sh_equity_amount = shareholder.get('equity_amount', 0.0)
                    
                    # 优先使用8位代码，如果没有则使用10位代码
                    target_code = shareholder_code_8 if shareholder_code_8 else shareholder_code_10
                    next_depth = current_depth + 1
                    
                    # 判断是否继续穿透和是否为国资
                    should_penetrate = False
                    child_is_state_owned = False
                    
                    if target_code:
                        # 有公司代码的股东，正常判断是否穿透
                        # 先检查是否为国资（使用批量查询结果，避免重复查询）
                        is_state_owned_for_penetrate = shareholder_state_owned.get(shareholder_code_8, False) if shareholder_code_8 else False
                        child_is_state_owned = is_state_owned_for_penetrate
                        # 判断是否继续穿透（传入是否为国资的结果，避免在函数内部再次查询）
                        should_penetrate = self.should_penetrate_with_state_check(
                            shareholder,
                            next_depth,
                            max_depth,
                            is_state_owned_for_penetrate
                        )
                        
                        # 检查循环引用
                        if target_code in visited:
                            # 创建循环引用节点
                            circular_node = {
                                "company_code": target_code,
                                "company_name": shareholder_name,
                                "shareholder_type": shareholder_type,
                                "equity_ratio": sh_equity_ratio,
                                "equity_amount": sh_equity_amount,
                                "depth": next_depth,
                                "should_penetrate": False,
                                "is_state_owned": False,
                                "is_circular": True,
                                "children": []
                            }
                            node["children"].append(circular_node)
                            continue
                    else:
                        # 没有公司代码的股东（如自然人），不继续穿透
                        target_code = f"NO_CODE_{shareholder_name}_{sh_equity_ratio}"  # 使用名称和比例作为唯一标识
                        should_penetrate = False
                        child_is_state_owned = False
                    
                    # 创建子节点
                    child_node = {
                        "company_code": target_code,
                        "company_name": shareholder_name,
                        "shareholder_type": shareholder_type,
                        "equity_ratio": sh_equity_ratio,
                        "equity_amount": sh_equity_amount,
                        "depth": next_depth,
                        "should_penetrate": should_penetrate,
                        "is_state_owned": child_is_state_owned,
                        "children": []
                    }
                    node["children"].append(child_node)
                    
                    # 如果需要继续穿透，添加到下一层级的查询列表
                    if should_penetrate:
                        next_level_companies.append((
                            target_code,
                            shareholder_name,
                            company_code,
                            sh_equity_ratio,
                            shareholder_type,
                            sh_equity_amount
                        ))
                        nodes_by_code[target_code] = child_node
                
                # 标记当前节点是否需要穿透
                node["should_penetrate"] = len(node["children"]) > 0
            
            # 设置下一层级
            if next_level_companies:
                level_companies[current_depth + 1] = next_level_companies
            else:
                break
        
        return root_node
    
    def penetrate_equity(self, company_code: str, company_name: str, depth: int, 
                         max_depth: int, visited: Set[str], parent_ratio: float = 100.0) -> Dict[str, Any]:
        """
        递归查询股权穿透
        
        Args:
            company_code: 公司代码（优先使用8位，如果没有则用10位）
            company_name: 公司名称
            depth: 当前层级
            max_depth: 最大层级
            visited: 已访问的公司代码集合（防止循环）
            parent_ratio: 父节点持股比例（用于计算累计比例）
            
        Returns:
            树状结构节点字典
        """
        # 防止循环引用
        if company_code in visited:
            return {
                "company_code": company_code,
                "company_name": company_name,
                "shareholder_type": "",
                "equity_ratio": 0.0,
                "equity_amount": 0.0,
                "depth": depth,
                "should_penetrate": False,
                "is_state_owned": False,
                "is_circular": True,
                "children": []
            }
        
        visited.add(company_code)
        
        # 查询股东信息
        shareholders = self.get_shareholders(company_code)
        
        # 构建节点
        node = {
            "company_code": company_code,
            "company_name": company_name,
            "shareholder_type": "",
            "equity_ratio": parent_ratio,
            "equity_amount": 0.0,
            "depth": depth,
            "should_penetrate": False,
            "is_state_owned": False,
            "children": []
        }
        
        # 如果是根节点（depth=0），不需要判断是否穿透
        if depth == 0:
            node["should_penetrate"] = True
        else:
            # 判断当前节点是否为国资
            code_8 = company_code if len(company_code) == 8 else company_code[:8] if len(company_code) >= 8 else company_code
            node["is_state_owned"] = self.is_state_owned(code_8)
        
        # 如果没有股东信息，返回叶子节点
        if not shareholders:
            visited.remove(company_code)
            return node
        
        # 遍历股东，递归查询
        for shareholder in shareholders:
            shareholder_code_8 = shareholder.get('shareholder_code_8')
            shareholder_code_10 = shareholder.get('shareholder_code_10')
            shareholder_name = shareholder.get('shareholder_name', '')
            shareholder_type = shareholder.get('shareholder_type', '')
            equity_ratio = shareholder.get('equity_ratio', 0.0)
            equity_amount = shareholder.get('equity_amount', 0.0)
            
            # 优先使用8位代码，如果没有则使用10位代码
            target_code = shareholder_code_8 if shareholder_code_8 else shareholder_code_10
            
            if not target_code:
                continue
            
            # 判断是否继续穿透
            should_penetrate = self.should_penetrate(
                shareholder, 
                depth + 1, 
                max_depth,
                shareholder_code_8
            )
            
            # 构建子节点
            child_node = {
                "company_code": target_code,
                "company_name": shareholder_name,
                "shareholder_type": shareholder_type,
                "equity_ratio": equity_ratio,
                "equity_amount": equity_amount,
                "depth": depth + 1,
                "should_penetrate": should_penetrate,
                "is_state_owned": False,
                "children": []
            }
            
            # 判断子节点是否为国资
            if shareholder_code_8:
                child_node["is_state_owned"] = self.is_state_owned(shareholder_code_8)
            
            # 如果需要继续穿透，递归查询
            if should_penetrate:
                # 使用当前visited的副本，这样不同分支可以独立查询，但仍能检测同一路径上的循环
                child_visited = visited.copy()
                child_result = self.penetrate_equity(
                    target_code,
                    shareholder_name,
                    depth + 1,
                    max_depth,
                    child_visited,
                    equity_ratio
                )
                # 将递归查询的结果合并到子节点
                if child_result:
                    child_node["children"] = child_result.get("children", [])
                    # 如果递归结果标记为循环引用，也标记子节点
                    if child_result.get("is_circular", False):
                        child_node["is_circular"] = True
            
            node["children"].append(child_node)
        
        visited.remove(company_code)
        return node
    
    def format_tree_text(self, node: Dict[str, Any], prefix: str = "", is_last: bool = True) -> str:
        """
        格式化树状结构为文本输出
        
        Args:
            node: 节点字典
            prefix: 前缀字符串
            is_last: 是否为最后一个节点
            
        Returns:
            格式化后的文本字符串
        """
        # 构建节点显示信息
        equity_ratio = node.get('equity_ratio', 0.0)
        shareholder_type = node.get('shareholder_type', '')
        should_penetrate = node.get('should_penetrate', False)
        is_state_owned = node.get('is_state_owned', False)
        is_circular = node.get('is_circular', False)
        
        # 节点名称和比例
        if node.get('depth', 0) == 0:
            # 根节点
            line = f"{node.get('company_name', '')} (100%)"
        else:
            line = f"{node.get('company_name', '')} ({equity_ratio:.2f}%)"
        
        # 添加股东类型
        if shareholder_type:
            line += f" [{shareholder_type}]"
        
        # 添加状态标识
        if is_circular:
            line += " [循环引用]"
        elif is_state_owned:
            line += " [国资控制主体-终点]"
        elif not should_penetrate and node.get('depth', 0) > 0:
            line += " [终点]"
        elif should_penetrate:
            line += " [继续穿透]"
        
        # 构建输出
        result = prefix + line + "\n"
        
        # 处理子节点
        children = node.get('children', [])
        if children:
            for i, child in enumerate(children):
                is_last_child = (i == len(children) - 1)
                if is_last:
                    child_prefix = prefix + "   "
                else:
                    child_prefix = prefix + "│  "
                
                if is_last_child:
                    child_prefix += "└─ "
                else:
                    child_prefix += "├─ "
                
                result += self.format_tree_text(child, child_prefix, is_last_child)
        
        return result
    
    def query(self, company_name: str, max_depth: int = 6, output_format: str = 'text') -> Optional[Dict[str, Any]]:
        """
        执行股权穿透查询
        
        Args:
            company_name: 目标公司名称
            max_depth: 最大穿透层数
            output_format: 输出格式 ('text' 或 'json')
            
        Returns:
            查询结果（根据输出格式返回文本或JSON）
        """
        # 查询公司代码
        company_info = self.get_company_code(company_name)
        if not company_info:
            print(f"未找到公司: {company_name}")
            return None
        
        company_code = company_info.get('ITCODE') or company_info.get('ITCODE2')
        company_name_found = company_info.get('ITNAME', company_name)
        
        if not company_code:
            print(f"未找到公司代码: {company_name}")
            return None
        
        print(f"开始查询: {company_name_found} (代码: {company_code})")
        print(f"最大穿透层数: {max_depth}")
        print("使用批量查询模式（优化数据库压力）\n")
        
        # 执行批量查询（优化版本）
        result_tree = self.penetrate_equity_batch(
            company_code,
            company_name_found,
            max_depth=max_depth
        )
        
        # 根据输出格式返回结果
        if output_format.lower() == 'json':
            return json.dumps(result_tree, ensure_ascii=False, indent=2)
        else:
            return self.format_tree_text(result_tree)


def load_db_config_from_mcp() -> Dict[str, Any]:
    """
    从MCP配置读取数据库配置
    优先从环境变量读取，如果没有则使用默认值（从mcp.json配置）
    """
    # 优先从环境变量读取
    config = {
        'host': os.getenv('MYSQL_HOST', '10.99.20.31'),
        'port': int(os.getenv('MYSQL_PORT', '13306')),
        'database': os.getenv('MYSQL_DATABASE', 'fcdb'),
        'user': os.getenv('MYSQL_USER', 'dzh_ai_r'),
        'password': os.getenv('MYSQL_PASSWORD', 'r@adxAxqq23cBGP3')
    }
    
    # 尝试从mcp.json读取（如果存在）
    mcp_json_path = os.path.expanduser('~/.cursor/mcp.json')
    if os.path.exists(mcp_json_path):
        try:
            with open(mcp_json_path, 'r', encoding='utf-8') as f:
                mcp_config = json.load(f)
                if 'mcpServers' in mcp_config and 'mysql' in mcp_config['mcpServers']:
                    mysql_config = mcp_config['mcpServers']['mysql']
                    if 'env' in mysql_config:
                        env = mysql_config['env']
                        config['host'] = env.get('MYSQL_HOST', config['host'])
                        config['port'] = int(env.get('MYSQL_PORT', config['port']))
                        config['database'] = env.get('MYSQL_DATABASE', config['database'])
                        config['user'] = env.get('MYSQL_USER', config['user'])
                        config['password'] = env.get('MYSQL_PASSWORD', config['password'])
        except Exception as e:
            print(f"读取mcp.json配置失败，使用默认配置: {e}")
    
    return config


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='股权穿透查询工具')
    parser.add_argument('--company', '-c', type=str, required=True, help='目标公司名称')
    parser.add_argument('--max-depth', '-d', type=int, default=6, help='最大穿透层数（默认6）')
    parser.add_argument('--output', '-o', type=str, default='text', choices=['text', 'json'], 
                       help='输出格式：text（文本）或json（JSON）')
    
    args = parser.parse_args()
    
    # 加载数据库配置
    db_config = load_db_config_from_mcp()
    
    # 创建查询实例
    ep = EquityPenetration(
        host=db_config['host'],
        port=db_config['port'],
        database=db_config['database'],
        user=db_config['user'],
        password=db_config['password']
    )
    
    # 连接数据库
    if not ep.connect():
        return
    
    try:
        # 执行查询
        result = ep.query(
            company_name=args.company,
            max_depth=args.max_depth,
            output_format=args.output
        )
        
        if result:
            print(result)
        else:
            print("查询失败")
    finally:
        # 关闭连接
        ep.close()


if __name__ == '__main__':
    main()
