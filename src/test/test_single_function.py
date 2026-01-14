#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试单个function
"""
import sys
from pathlib import Path
import json
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from function import get_function


def test_single_function(function_code: str, company_name: str = "万华化学集团股份有限公司"):
    """
    测试单个function
    
    参数:
        function_code: function代码
        company_name: 公司名称
    """
    print("=" * 80)
    print(f"测试Function: {function_code}")
    print(f"测试公司: {company_name}")
    print("=" * 80)
    
    # 加载registry获取function信息
    registry_path = project_root / "function" / "function_registry.json"
    with open(registry_path, 'r', encoding='utf-8') as f:
        registry = json.load(f)
    
    func_info = registry.get('functions', {}).get(function_code)
    
    if not func_info:
        print(f"[ERROR] 未找到function: {function_code}")
        print(f"可用的function列表:")
        for code in sorted(registry.get('functions', {}).keys()):
            print(f"  - {code}")
        return
    
    print(f"\nFunction信息:")
    print(f"  名称: {func_info.get('name', 'N/A')}")
    print(f"  描述: {func_info.get('description', 'N/A')}")
    print(f"  Sheet: {func_info.get('sheet_name', 'N/A')}")
    print(f"  实现方式: {func_info.get('implementation_type', 'N/A')}")
    print()
    
    try:
        # 获取function
        func = get_function(function_code)
        
        if func is None:
            print(f"[ERROR] 无法从Registry获取function")
            return
        
        # 执行function
        print("执行function...")
        start_time = datetime.now()
        result = func(company_name)
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"\n执行耗时: {duration:.2f}秒")
        print("-" * 80)
        
        if result is None:
            print("[FAIL] Function返回None")
        elif len(result) == 0:
            print("[WARN] 查询返回空结果")
            print("可能的原因:")
            print("  1. 公司名称不存在或无效")
            print("  2. 数据库连接失败")
            print("  3. 没有符合条件的数据")
        else:
            print(f"[OK] 查询成功，返回 {len(result)} 条记录\n")
            
            # 显示所有记录的详细信息
            for i, row in enumerate(result, 1):
                print(f"记录 {i}:")
                print("-" * 80)
                for key, value in sorted(row.items()):
                    if value is not None:
                        if isinstance(value, (int, float)):
                            if abs(value) >= 1e8:
                                print(f"  {key}: {value/1e8:.2f} 亿元")
                            elif abs(value) >= 1e4:
                                print(f"  {key}: {value/1e4:.2f} 万元")
                            else:
                                print(f"  {key}: {value:.2f}")
                        else:
                            print(f"  {key}: {value}")
                    else:
                        print(f"  {key}: None")
                print()
            
            # 统计信息
            if len(result) > 0:
                print("统计信息:")
                print("-" * 80)
                
                # 按年度和报告期类型分组
                year_stats = {}
                for row in result:
                    year = row.get('会计年度', '未知')
                    report_type = row.get('报告期类型', '未知')
                    key = f"{year}年-{'年报' if report_type == '4' else '中报'}"
                    year_stats[key] = year_stats.get(key, 0) + 1
                
                for key, count in sorted(year_stats.items()):
                    print(f"  {key}: {count} 条记录")
                
    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python test_single_function.py <function_code> [company_name]")
        print("\n示例:")
        print("  python test_single_function.py 财务基础分析_利润表_01")
        print("  python test_single_function.py 财务基础分析_利润表_01 万华化学集团股份有限公司")
        sys.exit(1)
    
    function_code = sys.argv[1]
    company_name = sys.argv[2] if len(sys.argv) > 2 else "鲁西化工集团股份有限公司"
    function_code = "GQ000001"
    
    test_single_function(function_code, company_name)
