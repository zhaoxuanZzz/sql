#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试所有已注册的function
"""
import sys
from pathlib import Path
import json
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from function import get_function


def dict_to_markdown_table(data: List[Dict[str, Any]], max_rows: int = None) -> str:
    """
    将字典列表转换为Markdown表格格式
    
    参数:
        data: 字典列表
        max_rows: 最大显示行数，None表示显示所有
    
    返回:
        Markdown格式的表格字符串
    """
    if not data:
        return "| 说明 |\n|------|\n| 无数据 |\n"
    
    # 获取所有列名（从第一条记录中获取所有键）
    columns = list(data[0].keys())
    
    # 限制显示行数
    display_data = data[:max_rows] if max_rows else data
    
    # 生成表头
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    
    # 生成数据行
    rows = []
    for row in display_data:
        # 处理每个字段的值，将None转换为空字符串，长文本进行截断
        values = []
        for col in columns:
            value = row.get(col)
            if value is None:
                values.append("")
            else:
                # 将值转换为字符串，如果太长则截断
                str_value = str(value)
                if len(str_value) > 100:
                    str_value = str_value[:97] + "..."
                # 转义Markdown特殊字符
                str_value = str_value.replace("|", "\\|").replace("\n", " ")
                values.append(str_value)
        rows.append("| " + " | ".join(values) + " |")
    
    # 组合表格
    table = "\n".join([header, separator] + rows)
    
    # 如果数据被截断，添加提示
    if max_rows and len(data) > max_rows:
        table += f"\n\n*注：仅显示前 {max_rows} 条记录，共 {len(data)} 条记录*"
    
    return table


def test_all_functions(test_company: str = "万华化学集团股份有限公司", save_to_md: bool = True) -> Dict[str, Any]:
    """
    测试所有已注册的function
    
    参数:
        test_company: 测试用的公司名称
        save_to_md: 是否将结果保存到Markdown文档
    
    返回:
        Dict: 测试结果统计
    """
    # 加载registry
    registry_path = project_root / "function" / "function_registry.json"
    with open(registry_path, 'r', encoding='utf-8') as f:
        registry = json.load(f)
    
    functions = registry.get('functions', {})
    
    print("=" * 80)
    print(f"开始测试所有function - 测试公司: {test_company}")
    print(f"共 {len(functions)} 个function需要测试")
    print("=" * 80)
    print()
    
    results = {
        'total': len(functions),
        'success': 0,
        'failed': 0,
        'empty': 0,
        'errors': [],
        'test_company': test_company,
        'details': []  # 存储每个function的详细结果
    }
    
    # 用于生成Markdown文档的内容
    md_content = []
    md_content.append(f"# Function测试报告")
    md_content.append("")
    md_content.append(f"**测试公司**: {test_company}")
    md_content.append(f"**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md_content.append("")
    
    # 按sheet_name分组测试
    by_sheet = {}
    for code, func_info in functions.items():
        sheet_name = func_info.get('sheet_name', '未知')
        if sheet_name not in by_sheet:
            by_sheet[sheet_name] = []
        by_sheet[sheet_name].append((code, func_info))
    
    # 按sheet分组测试
    for sheet_name, func_list in sorted(by_sheet.items()):
        print(f"\n{'=' * 80}")
        print(f"测试Sheet: {sheet_name} ({len(func_list)} 个function)")
        print('=' * 80)
        
        # Markdown: 添加Sheet标题
        md_content.append(f"## {sheet_name} ({len(func_list)} 个function)")
        md_content.append("")
        
        for idx, (code, func_info) in enumerate(func_list, 1):
            func_name = func_info.get('name', code)
            print(f"\n[{idx}/{len(func_list)}] 测试: {code}")
            print(f"  名称: {func_name}")
            print(f"  描述: {func_info.get('description', '无')}")
            print("-" * 80)
            
            # Markdown: 添加function标题
            md_content.append(f"### {code}")
            md_content.append("")
            md_content.append(f"**名称**: {func_name}")
            md_content.append(f"**描述**: {func_info.get('description', '无')}")
            md_content.append("")
            
            try:
                # 从registry获取function
                func = get_function(code)
                
                if func is None:
                    print(f"  [FAIL] 无法从Registry获取function: {code}")
                    results['failed'] += 1
                    results['errors'].append({
                        'code': code,
                        'error': '无法从Registry获取function'
                    })
                    md_content.append("**状态**: ❌ 失败 - 无法从Registry获取function")
                    md_content.append("")
                    continue
                
                # 执行function
                start_time = datetime.now()
                result = func(test_company)
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                if result is None:
                    print(f"  [FAIL] Function返回None")
                    results['failed'] += 1
                    results['errors'].append({
                        'code': code,
                        'error': 'Function返回None'
                    })
                    md_content.append("**状态**: ❌ 失败 - Function返回None")
                    md_content.append("")
                elif len(result) == 0:
                    print(f"  [WARN] 查询返回空结果 (耗时: {duration:.2f}秒)")
                    print(f"         可能原因: 1) 公司名称不存在 2) 没有符合条件的数据")
                    results['empty'] += 1
                    md_content.append(f"**状态**: ⚠️ 空结果 (耗时: {duration:.2f}秒)")
                    md_content.append("")
                    md_content.append("**可能原因**: 1) 公司名称不存在 2) 没有符合条件的数据")
                    md_content.append("")
                    md_content.append("#### 查询结果")
                    md_content.append("")
                    md_content.append("| 说明 |")
                    md_content.append("|------|")
                    md_content.append("| 无数据 |")
                    md_content.append("")
                else:
                    print(f"  [OK] 查询成功，返回 {len(result)} 条记录 (耗时: {duration:.2f}秒)")
                    
                    # 显示所有数据
                    print(f"         数据预览（前5条）:")
                    if len(result) > 0:
                        # 获取所有列名
                        columns = list(result[0].keys())
                        print(f"         列名: {', '.join(columns)}")
                        
                        # 显示前5条数据的关键信息
                        for i, row in enumerate(result[:5], 1):
                            print(f"         第{i}条: ", end="")
                            key_info = []
                            for col in columns[:5]:  # 只显示前5列
                                value = row.get(col)
                                if value is not None:
                                    str_value = str(value)
                                    if len(str_value) > 30:
                                        str_value = str_value[:27] + "..."
                                    key_info.append(f"{col}={str_value}")
                            print(" | ".join(key_info))
                        
                        if len(result) > 5:
                            print(f"         ... 还有 {len(result) - 5} 条记录")
                    
                    results['success'] += 1
                    
                    # Markdown: 添加完整数据表格
                    md_content.append(f"**状态**: ✅ 成功 - 返回 {len(result)} 条记录 (耗时: {duration:.2f}秒)")
                    md_content.append("")
                    md_content.append("#### 查询结果")
                    md_content.append("")
                    md_content.append(dict_to_markdown_table(result))
                    md_content.append("")
                    
                    # 保存详细结果
                    results['details'].append({
                        'code': code,
                        'name': func_name,
                        'sheet_name': sheet_name,
                        'status': 'success',
                        'record_count': len(result),
                        'duration': duration,
                        'data': result
                    })
                    
            except Exception as e:
                print(f"  [ERROR] 测试失败: {str(e)}")
                import traceback
                error_detail = traceback.format_exc()
                print(f"         错误详情:\n{error_detail}")
                results['failed'] += 1
                results['errors'].append({
                    'code': code,
                    'error': str(e),
                    'traceback': error_detail
                })
                md_content.append(f"**状态**: ❌ 失败")
                md_content.append("")
                md_content.append(f"**错误**: {str(e)}")
                md_content.append("")
                md_content.append("```")
                md_content.append(error_detail)
                md_content.append("```")
                md_content.append("")
    
    # 打印总结
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    print(f"总function数: {results['total']}")
    print(f"成功: {results['success']} (返回数据)")
    print(f"空结果: {results['empty']} (返回空列表，可能是正常情况)")
    print(f"失败: {results['failed']}")
    
    if results['errors']:
        print(f"\n失败的function:")
        for error in results['errors']:
            print(f"  - {error['code']}: {error['error']}")
    
    # 生成Markdown总结部分
    md_content.append("---")
    md_content.append("")
    md_content.append("## 测试总结")
    md_content.append("")
    md_content.append("### 测试统计")
    md_content.append("")
    md_content.append(f"- **总function数**: {results['total']}")
    md_content.append(f"- **成功**: {results['success']} 个function返回数据 ✅")
    md_content.append(f"- **空结果**: {results['empty']} 个function返回空结果（可能是正常情况）⚠️")
    md_content.append(f"- **失败**: {results['failed']} 个function执行失败")
    md_content.append("")
    
    if results['errors']:
        md_content.append("### 失败的function")
        md_content.append("")
        for error in results['errors']:
            md_content.append(f"- **{error['code']}**: {error['error']}")
        md_content.append("")
    
    # 保存Markdown文档
    if save_to_md:
        output_dir = project_root / "test" / "output"
        output_dir.mkdir(exist_ok=True)
        
        # 生成文件名（使用时间戳避免覆盖）
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_company = test_company.replace('/', '_').replace('\\', '_')
        md_filename = output_dir / f"test_report_{safe_company}_{timestamp}.md"
        
        # 写入文件
        with open(md_filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(md_content))
        
        print(f"\n测试报告已保存到: {md_filename}")
        results['md_file'] = str(md_filename)
    
    return results


if __name__ == '__main__':
    # 默认测试公司
    test_company = "万华化学集团股份有限公司"
    
    # 如果命令行提供了公司名称，使用命令行参数
    if len(sys.argv) > 1:
        test_company = sys.argv[1]
    
    test_all_functions(test_company)
