# 从Excel生成可执行Function

## 任务描述

从Excel取数标签文件生成可执行的Python function，每个function都有唯一的function code，统一注册到配置项中，通过code调用。完全依靠AI agent的理解能力动态生成，禁止使用模板或硬编码规则。

## 核心约束

**生成Function必须完全依靠AI agent的理解能力，禁止使用模板、脚本或硬编码规则。**

- **禁止使用模板**：每个数据标签的function都是独特的，必须根据 `logic` 字段动态生成
- **必须仔细理解**：逐字阅读 `logic` 字段，理解所有业务逻辑
- **必须动态实现**：所有业务逻辑必须根据 `logic` 动态实现，不能硬编码
- **智能选择实现方式**：根据取数逻辑的难易程度、性能、效率、可复用性，选择SQL方式或Python code+SQL方式

## 处理流程

### 第一步：解析Excel文件生成JSON（保持不变）

**使用脚本**：`common/parse_excel_tags.py`

**操作步骤**：
1. 检查依赖：确认`pyproject.toml`中包含`openpyxl>=3.1.0`
2. 运行脚本：
   ```bash
   python common/parse_excel_tags.py "取数标签/{Excel文件名}.xlsx"
   ```
3. 验证输出：检查`output/{Excel文件名}_tags.json`是否生成成功

**JSON结构**：
```json
{
  "{sheet_name}": {
    "sheet_name": "{sheet_name}",
    "tags": [
      {
        "tag_name": "{数据标签名称}",
        "tables": ["表1", "表2"],
        "logic": "完整的取数逻辑说明...",
        "fields": [
          {
            "field_name": "字段中文名",
            "field_logic": "字段逻辑或字段名",
            "table_source": "数据表来源"
          }
        ]
      }
    ]
  }
}
```

### 第二步：分析取数逻辑并选择实现方式（核心决策）

**对每个数据标签，AI agent需要评估并选择实现方式：**

#### 评估维度

1. **难易程度**：
   - 简单：单一表查询、基础筛选条件 → **SQL方式**
   - 复杂：多表关联、复杂计算、条件分支、循环处理 → **Python code+SQL方式**

2. **性能**：
   - 高性能：SQL可以高效执行，利用数据库索引 → **SQL方式**
   - 需要复杂处理：需要多次查询、中间结果处理 → **Python code+SQL方式**

3. **效率**：
   - 直接查询：一次SQL即可完成 → **SQL方式**
   - 分步处理：需要多步骤、条件判断、数据转换 → **Python code+SQL方式**

4. **可复用性**：
   - 通用查询：逻辑固定，参数化即可 → **SQL方式**
   - 业务逻辑复杂：需要动态计算、条件分支 → **Python code+SQL方式**

#### 实现方式选择标准

**选择SQL方式的条件**：
- 逻辑简单，主要是数据查询和基础计算
- 可以一次性通过SQL完成所有逻辑
- 性能要求高，需要利用数据库索引
- 无复杂的分支逻辑或循环处理

**选择Python code+SQL方式的条件**：
- 逻辑复杂，包含多个条件分支（如"情况一"、"情况二"）
- 需要动态计算日期范围（如N-1年、N-2年等）
- 需要多次查询或分步处理
- 需要复杂的数据转换或格式化
- 包含循环逻辑或递归处理

### 第三步：生成Function代码

**对每个数据标签**：

1. **仔细阅读 `logic` 字段**：
   - 逐字理解所有业务逻辑、筛选条件、计算规则
   - 理解表关联方式、时间范围、状态过滤等
   - 理解日期计算逻辑（如N-1年、N-2年等，必须动态计算）
   - 识别所有条件分支和特殊情况

2. **查询表结构**：
   - 读取 `表结构说明/fcdb.sql` 确认字段名和索引
   - 不要假设字段名，必须验证

3. **生成Function Code**：
   - 格式：`{英文首字母2位}{6位数字}`
   - 规则：
     - 前2位：sheet_name和tag_name的英文首字母缩写（如：财务基础分析+利润表 → CW）
     - 后6位：从000001开始递增的数字
   - 示例：`CW000001`（财务基础分析利润表）、`QY000001`（企业概述照面信息）
   - 确保唯一性：检查`function/function_registry.json`避免重复

4. **生成Function实现**：
   - 根据选择的实现方式生成代码
   - 严格遵守Python代码规范（PEP 8）
   - 文件命名、函数命名、变量命名必须规范

5. **保存Function文件**：
   - 目录：`function/{sheet_name}/`（sheet_name使用中文，目录名保持原样）
   - 命名：`{function_code}.py`（文件名使用function code，如`CW000001.py`）
   - 格式：包含完整的函数定义、文档字符串、类型注解
   - 代码规范：
     - 函数名：使用function code作为函数名（如`def CW000001(...)`）
     - 变量名：使用英文，遵循snake_case命名规范
     - 中文内容：仅在文档字符串、注释、返回数据的key中使用
     - 导入语句：按标准库、第三方库、本地库顺序排列
     - 类型注解：所有函数参数和返回值必须有类型注解

6. **注册Function到配置**：
   - 文件：`function/function_registry.json`
   - 格式：
   ```json
   {
     "{function_code}": {
       "code": "{function_code}",
       "name": "{tag_name}",
       "description": "{功能说明}",
       "sheet_name": "{sheet_name}",
       "implementation_type": "sql" | "python_sql",
       "module_path": "function.{sheet_name}.{function_code}",
       "function_name": "{function_code}",
       "parameters": {
         "company_name": {
           "type": "str",
           "required": true,
           "description": "公司名称"
         }
       },
       "return_type": "List[Dict]",
       "logic": "{完整的logic字段内容}"
     }
   }
   ```

7. **更新Function文档**：
   - 文件：`function/function.md`
   - 格式：参考skills的思想，说明每个function的用途、参数、返回值

## Function生成要点

### 1. 理解业务逻辑

- **完全根据 `logic` 字段**：所有筛选条件、计算逻辑都必须从 `logic` 中理解
- **禁止假设**：不要假设业务规则，必须从 `logic` 中理解
- **禁止遗漏**：`logic` 中提到的所有条件都必须实现

### 2. 性能优化

- **使用索引字段**：查询表结构确认索引，确保WHERE条件使用索引字段
- **避免全表扫描**：先通过索引字段获取主键，再关联其他表
- **验证执行计划**：生成SQL后使用 `mcp_mysql_get_query_plan` 验证
- **批量查询**：如果Python方式需要多次查询，考虑批量查询优化

### 3. 字段处理

- **字段名映射**：从 `field_logic` 提取字段名，查询表结构确认
- **计算字段**：理解计算逻辑，处理NULL值和分母为0的情况
- **中文别名**：使用 `field_name` 作为SELECT的别名或返回字典的key

### 4. 代码规范（严格遵守）

- **文件命名**：使用function code，如`CW000001.py`
- **函数命名**：使用function code作为函数名，如`def CW000001(...)`
- **变量命名**：使用英文，遵循snake_case规范（如`company_info`、`report_years`）
- **中文使用**：仅在文档字符串、注释、返回数据的key中使用中文
- **类型注解**：所有函数参数和返回值必须有完整的类型注解
- **文档字符串**：包含功能说明、参数说明、返回值说明、取数逻辑
- **导入规范**：按标准库、第三方库、本地库顺序排列，使用绝对导入
- **错误处理**：处理异常情况（如公司不存在、数据为空等）
- **代码复用**：提取公共逻辑到工具函数（如`get_company_code`）
- **代码格式**：遵循PEP 8规范，使用4个空格缩进

**代码示例**：
```python
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
功能说明文档
"""
from datetime import datetime
from typing import List, Dict, Any
from common.db_utils import execute_query
from common.company_utils import get_company_code


def CW000001(company_name: str, **kwargs) -> List[Dict[str, Any]]:
    """
    功能说明：查询利润表数据
    
    参数：
        company_name: 公司名称
    
    返回：
        List[Dict]: 查询结果列表
    """
    company_info = get_company_code(company_name)
    if not company_info:
        return []
    
    compcode = company_info['COMPCODE']
    current_year = datetime.now().year
    
    # SQL查询...
    return results
```

## Function注册规范

### Function Code命名规则

- 格式：`{英文首字母2位}{6位数字}`
- 规则：
  - 前2位：sheet_name和tag_name的英文首字母缩写
  - 后6位：从000001开始递增的数字
  - 确保唯一性：检查registry避免重复
- 示例：
  - `CW000001`（财务基础分析+利润表）
  - `QY000001`（企业概述+照面信息）
  - `CW000002`（财务基础分析+资产负债表）

### Function Registry结构

```json
{
  "{function_code}": {
    "code": "CW000001",
    "name": "数据标签名称",
    "description": "功能说明",
    "sheet_name": "所属Sheet名称",
    "implementation_type": "sql | python_sql",
    "module_path": "function.{sheet_name}.{function_code}",
    "function_name": "{function_code}",
    "parameters": {
      "company_name": {
        "type": "str",
        "required": true,
        "description": "公司名称"
      }
    },
    "return_type": "List[Dict]",
    "logic": "完整取数逻辑"
  }
}
```

## 注意事项

1. **代码规范**：严格遵守Python代码规范，文件命名、函数命名、变量命名必须规范
2. **表名和字段名**：查询表结构文件确认，不要假设
3. **NULL处理**：计算字段必须处理NULL值和分母为0的情况
4. **索引验证**：生成SQL后验证索引使用情况
5. **测试验证**：使用测试公司验证function执行结果
6. **代码复用**：检查已有function，避免重复实现
7. **唯一性**：确保function code在registry中唯一

## 快速开始

**只需提供Excel文件路径**，AI agent会自动：
1. 运行 `common/parse_excel_tags.py` 解析Excel生成JSON
2. 分析每个数据标签，选择实现方式（SQL或Python code+SQL）
3. 生成function代码（严格遵守代码规范）并保存到`function/{sheet_name}/`目录
4. 注册function到`function/function_registry.json`
5. 更新`function/function.md`文档
