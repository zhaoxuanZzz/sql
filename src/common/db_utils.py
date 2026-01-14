#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通用数据库查询工具函数
提供统一的数据库连接和查询接口
"""
import os
import json
from typing import Dict, List, Any, Optional, Tuple, Union
try:
    import pymysql
    from pymysql.cursors import DictCursor
except ImportError:
    pymysql = None
    DictCursor = None


def load_db_config() -> Dict[str, Any]:
    """
    从环境变量或配置文件读取数据库配置
    
    Returns:
        数据库配置字典
    """
    # 优先从环境变量读取
    config = {
        'host': os.getenv('MYSQL_HOST', '10.99.20.31'),
        'port': int(os.getenv('MYSQL_PORT', '13306')),
        'database': os.getenv('MYSQL_DATABASE', 'fcdb'),
        'user': os.getenv('MYSQL_USER', 'dzh_ai_r'),
        'password': os.getenv('MYSQL_PASSWORD', 'r@adxAxqq23cBGP3'),
        'charset': 'utf8mb4'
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


def execute_query(sql: str, params: Optional[Union[Tuple, Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """
    执行SQL查询
    
    Args:
        sql: SQL查询语句，可以使用%s作为占位符
        params: 查询参数，可以是元组或字典
        
    Returns:
        查询结果列表，每个元素是一个字典
    """
    if pymysql is None:
        raise ImportError("需要安装pymysql库: pip install pymysql")
    
    config = load_db_config()
    
    try:
        connection = pymysql.connect(
            host=config['host'],
            port=config['port'],
            database=config['database'],
            user=config['user'],
            password=config['password'],
            charset=config['charset'],
            cursorclass=DictCursor
        )
        
        with connection.cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            results = cursor.fetchall()
            return list(results) if results else []
    except Exception as e:
        print(f"执行SQL查询失败: {e}")
        print(f"SQL: {sql}")
        print(f"参数: {params}")
        return []
    finally:
        if 'connection' in locals():
            connection.close()
