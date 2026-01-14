#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通用Excel取数标签解析脚本
解析Excel文件，提取数据标签信息并生成JSON
"""
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

try:
    import openpyxl
except ImportError:
    print("错误：需要安装openpyxl库")
    print("请运行: pip install openpyxl 或 uv add openpyxl")
    exit(1)


def safe_str(value: Any) -> Optional[str]:
    """安全转换为字符串"""
    if value is None:
        return None
    return str(value).strip() if str(value).strip() else None


def parse_excel_file(excel_path: str) -> Dict[str, Any]:
    """
    解析Excel文件，提取数据标签信息
    
    Args:
        excel_path: Excel文件路径
        
    Returns:
        包含所有sheet解析结果的字典
    """
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    result = {}
    
    for sheet_name in wb.sheetnames:
        print(f"\n正在解析Sheet: {sheet_name}")
        ws = wb[sheet_name]
        
        # 读取表头
        headers = [safe_str(cell.value) for cell in ws[1]]
        print(f"表头: {headers}")
        
        # 确定关键列的索引
        try:
            tag_col_idx = headers.index('数据标签')
            table_col_idx = headers.index('数据表')
            logic_col_idx = headers.index('取数逻辑')
            field_col_idx = headers.index('输出字段')
            field_logic_col_idx = headers.index('输出字段逻辑')
            table_source_col_idx = headers.index('数据表来源')
        except ValueError as e:
            print(f"警告：Sheet {sheet_name} 缺少必要的列: {e}")
            # 尝试使用索引（根据之前观察到的结构）
            if len(headers) >= 11:
                tag_col_idx = 5  # 数据标签
                table_col_idx = 6  # 数据表
                logic_col_idx = 7  # 取数逻辑
                field_col_idx = 8  # 输出字段
                field_logic_col_idx = 9  # 输出字段逻辑
                table_source_col_idx = 10  # 数据表来源
            else:
                print(f"跳过Sheet: {sheet_name}，列数不足")
                continue
        
        tags = []
        current_tag = None
        
        # 从第2行开始读取数据
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
            # 获取各列的值
            tag_value = safe_str(row[tag_col_idx].value) if tag_col_idx < len(row) else None
            table_value = safe_str(row[table_col_idx].value) if table_col_idx < len(row) else None
            logic_value = safe_str(row[logic_col_idx].value) if logic_col_idx < len(row) else None
            field_value = safe_str(row[field_col_idx].value) if field_col_idx < len(row) else None
            field_logic_value = safe_str(row[field_logic_col_idx].value) if field_logic_col_idx < len(row) else None
            table_source_value = safe_str(row[table_source_col_idx].value) if table_source_col_idx < len(row) else None
            
            # 如果数据标签列有值，说明是新标签的开始
            if tag_value:
                # 保存上一个标签（如果有）
                if current_tag:
                    tags.append(current_tag)
                
                # 创建新标签
                tables = []
                if table_value:
                    # 数据表可能用换行符分隔
                    tables = [t.strip() for t in table_value.split('\n') if t.strip()]
                
                current_tag = {
                    "tag_name": tag_value,
                    "tables": tables,
                    "logic": logic_value or "",
                    "fields": []
                }
                print(f"  发现数据标签: {tag_value}")
            
            # 如果当前有标签，且输出字段列有值，说明是字段信息
            if current_tag and field_value:
                field_info = {
                    "field_name": field_value,
                    "field_logic": field_logic_value or "",
                    "table_source": table_source_value or ""
                }
                current_tag["fields"].append(field_info)
        
        # 保存最后一个标签
        if current_tag:
            tags.append(current_tag)
        
        result[sheet_name] = {
            "sheet_name": sheet_name,
            "tags": tags
        }
        
        print(f"  Sheet {sheet_name} 共解析出 {len(tags)} 个数据标签")
    
    return result


def main():
    """主函数"""
    # 获取项目根目录
    project_root = Path(__file__).parent.parent
    
    # 支持命令行参数指定Excel文件路径
    if len(sys.argv) > 1:
        excel_path = Path(sys.argv[1])
        if not excel_path.is_absolute():
            excel_path = project_root / excel_path
    else:
        # 默认使用取数标签目录下的第一个xlsx文件
        tags_dir = project_root / "取数标签"
        xlsx_files = list(tags_dir.glob("*.xlsx"))
        if not xlsx_files:
            print(f"错误：在 {tags_dir} 目录下找不到Excel文件")
            print("用法: python script/parse_excel_tags.py [Excel文件路径]")
            return
        excel_path = xlsx_files[0]
        print(f"未指定文件路径，使用默认文件: {excel_path}")
    
    if not excel_path.exists():
        print(f"错误：找不到Excel文件: {excel_path}")
        return
    
    print(f"开始解析Excel文件: {excel_path}")
    
    # 解析Excel
    result = parse_excel_file(str(excel_path))
    
    # 保存为JSON，文件名基于Excel文件名
    output_dir = project_root / "output"
    output_dir.mkdir(exist_ok=True)
    
    # 生成输出文件名：去掉扩展名，添加_tags.json后缀
    excel_stem = excel_path.stem
    output_file = output_dir / f"{excel_stem}_tags.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n解析完成！结果已保存到: {output_file}")
    
    # 打印统计信息
    total_tags = sum(len(data["tags"]) for data in result.values())
    print(f"\n统计信息:")
    print(f"  - Sheet数量: {len(result)}")
    print(f"  - 数据标签总数: {total_tags}")
    for sheet_name, data in result.items():
        print(f"  - {sheet_name}: {len(data['tags'])} 个标签")
    
    # 返回输出文件路径，供后续使用
    return str(output_file)


if __name__ == "__main__":
    main()
