#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
批量测试function - 支持从测试样本名单读取多个公司，测试指定的function code或目录下所有function
"""
import sys
from pathlib import Path
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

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


def load_company_list(file_path: str) -> List[str]:
    """
    从文件中读取公司名单（每行一个公司名）
    
    参数:
        file_path: 文件路径
    
    返回:
        公司名称列表
    """
    company_list = []
    file_path_obj = Path(file_path)
    
    if not file_path_obj.exists():
        raise FileNotFoundError(f"测试样本名单文件不存在: {file_path}")
    
    with open(file_path_obj, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):  # 忽略空行和注释行
                company_list.append(line)
    
    return company_list


def filter_functions(
    registry: Dict[str, Any],
    function_codes: Optional[List[str]] = None,
    sheet_name: Optional[str] = None,
    directory: Optional[str] = None
) -> Dict[str, Dict[str, Any]]:
    """
    根据条件筛选function
    
    参数:
        registry: function注册表
        function_codes: 指定的function code列表
        sheet_name: 按sheet_name筛选
        directory: 按目录路径筛选（如"financial_analysis"）
    
    返回:
        筛选后的function字典
    """
    all_functions = registry.get('functions', {})
    
    if function_codes:
        # 指定了function code，只返回这些code对应的function
        filtered = {}
        for code in function_codes:
            if code in all_functions:
                filtered[code] = all_functions[code]
            else:
                print(f"[WARN] Function code '{code}' 不存在于注册表中")
        return filtered
    
    if sheet_name:
        # 按sheet_name筛选
        filtered = {}
        for code, func_info in all_functions.items():
            if func_info.get('sheet_name') == sheet_name:
                filtered[code] = func_info
        return filtered
    
    if directory:
        # 按目录路径筛选（通过module_path判断）
        filtered = {}
        for code, func_info in all_functions.items():
            module_path = func_info.get('module_path', '')
            # module_path格式: function.financial_analysis.CW000001
            # 提取目录部分: financial_analysis
            parts = module_path.split('.')
            if len(parts) >= 2 and parts[1] == directory:
                filtered[code] = func_info
        return filtered
    
    # 如果没有指定任何筛选条件，返回所有function
    return all_functions


def test_single_function_for_company(
    function_code: str,
    func_info: Dict[str, Any],
    company_name: str
) -> Dict[str, Any]:
    """
    对单个公司测试单个function
    
    参数:
        function_code: function代码
        func_info: function信息
        company_name: 公司名称
    
    返回:
        测试结果字典
    """
    result = {
        'function_code': function_code,
        'function_name': func_info.get('name', function_code),
        'company_name': company_name,
        'status': 'unknown',
        'record_count': 0,
        'duration': 0.0,
        'error': None,
        'data': None
    }
    
    try:
        # 获取function
        func = get_function(function_code)
        
        if func is None:
            result['status'] = 'failed'
            result['error'] = '无法从Registry获取function'
            return result
        
        # 执行function
        start_time = datetime.now()
        data = func(company_name)
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        result['duration'] = duration
        
        if data is None:
            result['status'] = 'failed'
            result['error'] = 'Function返回None'
        elif len(data) == 0:
            result['status'] = 'empty'
            result['record_count'] = 0
        else:
            result['status'] = 'success'
            result['record_count'] = len(data)
            result['data'] = data
        
    except Exception as e:
        result['status'] = 'failed'
        result['error'] = str(e)
        import traceback
        result['traceback'] = traceback.format_exc()
    
    return result


def test_batch_functions(
    company_list_file: str,
    function_codes: Optional[List[str]] = None,
    sheet_name: Optional[str] = None,
    directory: Optional[str] = None,
    save_to_md: bool = True
) -> Dict[str, Any]:
    """
    批量测试function
    
    参数:
        company_list_file: 测试样本名单文件路径
        function_codes: 指定的function code列表（可选，如果指定则只测试这些code）
        sheet_name: 按sheet_name筛选function（可选）
        directory: 按目录路径筛选function（可选，如"financial_analysis"）
        save_to_md: 是否将结果保存到Markdown文档
    
    返回:
        测试结果统计
    """
    # 加载公司名单
    print("=" * 80)
    print(f"加载测试样本名单: {company_list_file}")
    company_list = load_company_list(company_list_file)
    print(f"共 {len(company_list)} 个公司")
    print("=" * 80)
    print()
    
    # 加载registry
    registry_path = project_root / "function" / "function_registry.json"
    with open(registry_path, 'r', encoding='utf-8') as f:
        registry = json.load(f)
    
    # 筛选function
    functions = filter_functions(registry, function_codes, sheet_name, directory)
    
    if not functions:
        print("[ERROR] 没有找到符合条件的function")
        return {}
    
    print("=" * 80)
    print(f"测试配置:")
    if function_codes:
        print(f"  指定function codes: {', '.join(function_codes)}")
    elif sheet_name:
        print(f"  按sheet_name筛选: {sheet_name}")
    elif directory:
        print(f"  按目录筛选: {directory}")
    else:
        print(f"  测试所有function")
    print(f"  共 {len(functions)} 个function需要测试")
    print("=" * 80)
    print()
    
    # 统计结果
    summary = {
        'total_companies': len(company_list),
        'total_functions': len(functions),
        'total_tests': len(company_list) * len(functions),
        'success': 0,
        'failed': 0,
        'empty': 0,
        'test_results': []  # 存储所有测试结果
    }
    
    # 生成Markdown内容
    md_content = []
    md_content.append("# Function批量测试报告")
    md_content.append("")
    md_content.append(f"**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md_content.append(f"**测试样本数量**: {len(company_list)} 个公司")
    md_content.append(f"**测试function数量**: {len(functions)} 个function")
    md_content.append("")
    
    if function_codes:
        md_content.append(f"**指定function codes**: {', '.join(function_codes)}")
    elif sheet_name:
        md_content.append(f"**按sheet_name筛选**: {sheet_name}")
    elif directory:
        md_content.append(f"**按目录筛选**: {directory}")
    md_content.append("")
    
    # 按sheet_name分组测试
    by_sheet = {}
    for code, func_info in functions.items():
        sheet = func_info.get('sheet_name', '未知')
        if sheet not in by_sheet:
            by_sheet[sheet] = []
        by_sheet[sheet].append((code, func_info))
    
    # 对每个公司进行测试
    for company_idx, company_name in enumerate(company_list, 1):
        print(f"\n{'=' * 80}")
        print(f"[{company_idx}/{len(company_list)}] 测试公司: {company_name}")
        print('=' * 80)
        
        # Markdown: 添加公司标题
        md_content.append(f"## {company_name}")
        md_content.append("")
        
        # 按sheet分组测试
        for sheet_name_group, func_list in sorted(by_sheet.items()):
            print(f"\n测试Sheet: {sheet_name_group} ({len(func_list)} 个function)")
            
            # Markdown: 添加Sheet标题
            md_content.append(f"### {sheet_name_group} ({len(func_list)} 个function)")
            md_content.append("")
            
            for func_idx, (code, func_info) in enumerate(func_list, 1):
                func_name = func_info.get('name', code)
                print(f"  [{func_idx}/{len(func_list)}] {code}: {func_name}")
                
                # 执行测试
                test_result = test_single_function_for_company(code, func_info, company_name)
                summary['test_results'].append(test_result)
                
                # 更新统计
                if test_result['status'] == 'success':
                    summary['success'] += 1
                    print(f"    ✅ 成功 - 返回 {test_result['record_count']} 条记录 (耗时: {test_result['duration']:.2f}秒)")
                elif test_result['status'] == 'empty':
                    summary['empty'] += 1
                    print(f"    ⚠️  空结果 (耗时: {test_result['duration']:.2f}秒)")
                else:
                    summary['failed'] += 1
                    print(f"    ❌ 失败 - {test_result['error']}")
                
                # Markdown: 添加function测试结果
                md_content.append(f"#### {code}")
                md_content.append("")
                md_content.append(f"**名称**: {func_name}")
                md_content.append(f"**描述**: {func_info.get('description', '无')}")
                md_content.append("")
                
                if test_result['status'] == 'success':
                    md_content.append(f"**状态**: ✅ 成功 - 返回 {test_result['record_count']} 条记录 (耗时: {test_result['duration']:.2f}秒)")
                    md_content.append("")
                    md_content.append("#### 查询结果")
                    md_content.append("")
                    md_content.append(dict_to_markdown_table(test_result['data']))
                    md_content.append("")
                elif test_result['status'] == 'empty':
                    md_content.append(f"**状态**: ⚠️ 空结果 (耗时: {test_result['duration']:.2f}秒)")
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
                    md_content.append(f"**状态**: ❌ 失败")
                    md_content.append("")
                    md_content.append(f"**错误**: {test_result['error']}")
                    md_content.append("")
                    if 'traceback' in test_result:
                        md_content.append("```")
                        md_content.append(test_result['traceback'])
                        md_content.append("```")
                        md_content.append("")
        
        md_content.append("---")
        md_content.append("")
    
    # 生成汇总统计
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    print(f"总测试数: {summary['total_tests']}")
    print(f"成功: {summary['success']} (返回数据)")
    print(f"空结果: {summary['empty']} (返回空列表，可能是正常情况)")
    print(f"失败: {summary['failed']}")
    
    # Markdown: 添加汇总统计
    md_content.append("## 测试总结")
    md_content.append("")
    md_content.append("### 测试统计")
    md_content.append("")
    md_content.append(f"- **总测试数**: {summary['total_tests']} (公司数 × function数)")
    md_content.append(f"- **成功**: {summary['success']} 个测试返回数据 ✅")
    md_content.append(f"- **空结果**: {summary['empty']} 个测试返回空结果（可能是正常情况）⚠️")
    md_content.append(f"- **失败**: {summary['failed']} 个测试执行失败 ❌")
    md_content.append("")
    
    # 按公司统计成功率
    md_content.append("### 按公司统计")
    md_content.append("")
    md_content.append("| 公司名称 | 成功 | 空结果 | 失败 | 成功率 |")
    md_content.append("| --- | --- | --- | --- | --- |")
    
    for company_name in company_list:
        company_results = [r for r in summary['test_results'] if r['company_name'] == company_name]
        success_count = sum(1 for r in company_results if r['status'] == 'success')
        empty_count = sum(1 for r in company_results if r['status'] == 'empty')
        failed_count = sum(1 for r in company_results if r['status'] == 'failed')
        total_count = len(company_results)
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        md_content.append(f"| {company_name} | {success_count} | {empty_count} | {failed_count} | {success_rate:.1f}% |")
    
    md_content.append("")
    
    # 按function统计成功率
    md_content.append("### 按Function统计")
    md_content.append("")
    md_content.append("| Function Code | Function名称 | 成功 | 空结果 | 失败 | 成功率 |")
    md_content.append("| --- | --- | --- | --- | --- | --- |")
    
    for code, func_info in functions.items():
        func_results = [r for r in summary['test_results'] if r['function_code'] == code]
        success_count = sum(1 for r in func_results if r['status'] == 'success')
        empty_count = sum(1 for r in func_results if r['status'] == 'empty')
        failed_count = sum(1 for r in func_results if r['status'] == 'failed')
        total_count = len(func_results)
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        func_name = func_info.get('name', code)
        md_content.append(f"| {code} | {func_name} | {success_count} | {empty_count} | {failed_count} | {success_rate:.1f}% |")
    
    md_content.append("")
    
    # 保存Markdown文档
    if save_to_md:
        output_dir = project_root / "test" / "output"
        output_dir.mkdir(exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filter_desc = ""
        if function_codes:
            filter_desc = "_codes_" + "_".join(function_codes[:3])  # 只取前3个code
        elif sheet_name:
            filter_desc = "_sheet_" + sheet_name.replace(" ", "_").replace(".", "_")
        elif directory:
            filter_desc = "_dir_" + directory
        
        md_filename = output_dir / f"test_batch_{len(company_list)}companies_{len(functions)}functions{filter_desc}_{timestamp}.md"
        
        # 写入文件
        with open(md_filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(md_content))
        
        print(f"\n测试报告已保存到: {md_filename}")
        summary['md_file'] = str(md_filename)
    
    return summary


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='批量测试function')
    parser.add_argument('company_list_file', help='测试样本名单文件路径')
    parser.add_argument('--codes', nargs='+', help='指定的function code列表（多个用空格分隔）')
    parser.add_argument('--sheet', help='按sheet_name筛选function')
    parser.add_argument('--directory', help='按目录路径筛选function（如financial_analysis）')
    parser.add_argument('--no-md', action='store_true', help='不保存Markdown报告')
    
    args = parser.parse_args()
    
    test_batch_functions(
        company_list_file=args.company_list_file,
        function_codes=args.codes,
        sheet_name=args.sheet,
        directory=args.directory,
        save_to_md=not args.no_md
    )
