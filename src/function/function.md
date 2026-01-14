# Function预定义函数清单

## 概述

本文档列出了所有可用的取数function，每个function都有唯一的code，可以通过code调用。参考skills的思想，每个function都是独立的、可复用的数据获取单元。

## 使用方式

### 通过Registry调用

```python
import json
from importlib import import_module

# 加载registry
with open('function/function_registry.json', 'r', encoding='utf-8') as f:
    registry = json.load(f)

# 通过code获取function信息
function_info = registry['functions'].get('CW000001')
if function_info:
    # 动态导入模块
    module = import_module(function_info['module_path'])
    func = getattr(module, function_info['function_name'])
    
    # 调用function
    result = func(company_name='万华化学集团股份有限公司')
```

### 直接导入调用

```python
from function.financial_analysis import CW000001

result = CW000001(company_name='万华化学集团股份有限公司')
```

## Function实现方式

根据取数逻辑的难易程度、性能、效率、可复用性，function采用两种实现方式：

1. **SQL方式**：简单查询，直接通过SQL完成，性能高
2. **Python code+SQL方式**：复杂逻辑，需要Python处理分支、计算、多步查询等

## Function列表

<!-- 以下内容由AI agent自动生成，请勿手动编辑 -->

### 财务基础分析_利润表
- **Code**: `CW000001`
- **名称**：一般企业利润表(新准则产品表)
- **功能**：查询一般企业利润表数据，包括近3年年报和最新一期半年报
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含利润表字段

---

### 财务基础分析_财务附注受限资产
- **Code**: `CW000010`
- **名称**：财务附注-一般增减变动（附注明细类型：受限资产）
- **功能**：查询财务附注-一般增减变动数据，附注明细类型为受限资产，取最新一期年报或半年报
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含财务附注字段

---

### 财务基础分析_衍生财务指标流动比率
- **Code**: `CW000008`
- **名称**：衍生财务指标（产品表）- 流动比率、速动比率等
- **功能**：查询衍生财务指标数据，包括流动比率、速动比率、EBITDA利息覆盖倍数、现金短债比等
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含衍生财务指标字段

---

### 财务基础分析_资产负债表
- **Code**: `CW000003`
- **名称**：一般企业资产负债表(新准则产品表)
- **功能**：查询一般企业资产负债表数据，包括近3年年报和最新一期半年报
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含资产负债表字段

---

### 财务基础分析_衍生财务指标资产负债率
- **Code**: `CW000009`
- **名称**：衍生财务指标（产品表）- 资产负债率等
- **功能**：查询衍生财务指标数据，包括资产负债率等
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含衍生财务指标字段

---

### 财务基础分析_跨表计算
- **Code**: `CW000011`
- **名称**：跨表计算
- **功能**：跨表计算经营性业务利润，需要从利润表和资产负债表等多个表获取数据
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含跨表计算字段

---

### 财务基础分析_公告目录文件
- **Code**: `CW000006`
- **名称**：公告目录文件表
- **功能**：查询公告目录文件，获取年报和半年报的PDF链接，用于后续解析非经常性损益调整项
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含公告文件链接等信息

---

### 财务基础分析_资产负债表资产
- **Code**: `CW000004`
- **名称**：一般企业资产负债表(新准则产品表) - 资产相关字段
- **功能**：查询一般企业资产负债表数据（资产相关字段），包括近3年年报和最新一期半年报
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含资产负债表资产相关字段

---

### 财务基础分析_衍生财务指标
- **Code**: `CW000007`
- **名称**：衍生财务指标（产品表）
- **功能**：查询衍生财务指标数据，包括EBITDA、EBIT、总资产收益率等
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含衍生财务指标字段

---

### 财务基础分析_现金流量表
- **Code**: `CW000002`
- **名称**：一般企业现金流量表(新准则产品表)
- **功能**：查询一般企业现金流量表数据，包括近3年年报和最新一期半年报
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含现金流量表字段

---

### 财务基础分析_对外担保
- **Code**: `CW000005`
- **名称**：公司对外担保（累计表）
- **功能**：查询公司对外担保数据，取最新的一条数据
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，通常只有一条记录

---

### 审计情况_审计报告
- **Code**: `SJ000001`
- **名称**：审计报告
- **功能**：查询审计报告数据，包括近3年的审计报告
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含审计报告字段

---

### 审计情况_违规当事人
- **Code**: `SJ000002`
- **名称**：违规当事人表
- **功能**：查询违规当事人数据，基于审计报告中的注册会计师信息
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含违规当事人字段

---

### 企业概述_前十大股东名册
- **Code**: `QD000001`
- **名称**：前十大股东名册
- **功能**：查询指定公司在最新一期报告期下的A股股东名单明细，并按持股比例从高到低排序输出
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含股东信息字段（信息发布日期、报告期截止日期、股东名称、股东代码、持股数量、持股比例、股东股权性质、股东机构类型、股东排名、数据来源、市场类型、公司ID、公司名称），按持股比例从高到低排序

---

### 股权_第一大一致行动组
- **Code**: `GD000001`
- **名称**：第一大一致行动组
- **功能**：在目标公司最新一期股东快照中，识别并输出是否存在一致行动组；若存在，则进一步输出每个一致行动组的成员列表与合并持股比例，并提供组内成员的明细证据字段
- **实现方式**：python_sql
- **参数**：
  - `company_name` (str, required): 公司名称
- **返回值**：List[Dict] - 查询结果列表，包含：
  - 如果不存在一致行动组：返回包含has_act_concert_group=0的单个字典，包含group_cnt_total、group_cnt_member_ge_2、公司ID、公司名称、最新报告期
  - 如果存在一致行动组：返回包含判断结果、组层摘要和成员明细的列表
    - 判断结果：has_act_concert_group=1、group_cnt_total、group_cnt_member_ge_2、公司ID、公司名称、最新报告期、result_type='判断结果'
    - 组层摘要：组号、成员数、合并持股比例、成员列表、公司ID、公司名称、最新报告期、result_type='组层摘要'
    - 成员明细：组号、股东排名、股东名称、股东代码、持股比例、持股数量、关系说明字段、关系组、公司ID、公司名称、最新报告期、result_type='成员明细'

---
