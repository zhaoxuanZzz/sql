# test_batch_functions.py 使用示例

## 功能说明

`test_batch_functions.py` 是一个批量测试脚本，可以从测试样本名单文件读取多个公司，对指定的function code或某个目录下的所有function进行测试，并生成汇总的markdown报告。

## 基本用法

### 1. 测试所有function，使用测试样本名单中的所有公司

```bash
python src/test/test_batch_functions.py 测试样本名单
```

这会：
- 读取`测试样本名单`文件中的所有公司
- 测试所有已注册的function
- 生成汇总的markdown报告

### 2. 测试指定的function code

```bash
# 测试单个function code
python src/test/test_batch_functions.py 测试样本名单 --codes CW000001

# 测试多个function code（用空格分隔）
python src/test/test_batch_functions.py 测试样本名单 --codes CW000001 CW000002 CW000003
```

### 3. 按sheet_name筛选function

```bash
# 测试"6.1 财务基础分析"sheet下的所有function
python src/test/test_batch_functions.py 测试样本名单 --sheet "6.1 财务基础分析"

# 测试"6.3 审计情况"sheet下的所有function
python src/test/test_batch_functions.py 测试样本名单 --sheet "6.3 审计情况"
```

### 4. 按目录筛选function

```bash
# 测试financial_analysis目录下的所有function
python src/test/test_batch_functions.py 测试样本名单 --directory financial_analysis

# 测试audit_status目录下的所有function
python src/test/test_batch_functions.py 测试样本名单 --directory audit_status
```

### 5. 不保存Markdown报告

```bash
python src/test/test_batch_functions.py 测试样本名单 --no-md
```

## 测试样本名单文件格式

测试样本名单文件是一个文本文件，每行一个公司名称，支持空行和以`#`开头的注释行：

```
# 这是注释行，会被忽略
五矿新能源材料(湖南)股份有限公司
中伟新材料股份有限公司
浙江华友钴业股份有限公司

# 空行也会被忽略
格林美股份有限公司
```

## 输出说明

### 控制台输出

脚本会在控制台实时显示测试进度：

```
================================================================================
加载测试样本名单: 测试样本名单
共 29 个公司
================================================================================

================================================================================
测试配置:
  按sheet_name筛选: 6.1 财务基础分析
  共 11 个function需要测试
================================================================================

[1/29] 测试公司: 五矿新能源材料(湖南)股份有限公司
================================================================================
测试Sheet: 6.1 财务基础分析 (11 个function)
  [1/11] CW000001: 一般企业利润表(新准则产品表)
    ✅ 成功 - 返回 5 条记录 (耗时: 0.36秒)
  [2/11] CW000002: 一般企业现金流量表(新准则产品表)
    ✅ 成功 - 返回 9 条记录 (耗时: 0.35秒)
  ...
```

### Markdown报告

脚本会在 `src/test/output/` 目录下生成markdown报告，文件名格式为：
```
test_batch_{公司数量}companies_{function数量}functions{筛选条件}_{时间戳}.md
```

报告包含：
1. **测试配置信息**：测试时间、公司数量、function数量、筛选条件
2. **每个公司的详细测试结果**：
   - 按Sheet分组显示
   - 每个function的测试状态、记录数、耗时
   - 查询结果表格（成功时）
3. **测试总结**：
   - 总体统计（成功/空结果/失败数量）
   - 按公司统计的成功率表格
   - 按Function统计的成功率表格

## 常见使用场景

### 场景1：测试某个sheet下的所有function

```bash
# 测试财务基础分析相关的所有function
python src/test/test_batch_functions.py 测试样本名单 --sheet "6.1 财务基础分析"
```

### 场景2：测试特定的几个function

```bash
# 只测试利润表和现金流量表
python src/test/test_batch_functions.py 测试样本名单 --codes CW000001 CW000002
```

### 场景3：快速验证所有function是否正常工作

```bash
# 使用少量公司快速测试所有function
# 先创建一个小的测试样本名单文件（如test_sample_small.txt），包含2-3个公司
python src/test/test_batch_functions.py test_sample_small.txt
```

## 注意事项

1. **数据库连接**：确保数据库连接配置正确
2. **公司名称**：测试样本名单中的公司名称必须是数据库中存在的完整公司名称
3. **执行时间**：批量测试可能需要较长时间，特别是测试大量公司和function时
4. **空结果**：某些function可能返回空结果，这可能是正常情况（如公司没有相关数据）
5. **文件路径**：测试样本名单文件路径可以是相对路径或绝对路径

## 与现有测试脚本的区别

| 脚本 | 测试范围 | 公司数量 | 输出格式 |
| --- | --- | --- | --- |
| `test_all_functions.py` | 所有function | 1个公司 | 单个公司的详细报告 |
| `test_single_function.py` | 单个function | 1个公司 | 单个function的详细结果 |
| `test_batch_functions.py` | 指定function或目录 | 多个公司 | 汇总报告（所有公司的结果） |
