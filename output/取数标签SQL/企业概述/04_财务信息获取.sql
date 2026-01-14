-- ============================================
-- 取数标签：财务信息获取
-- ============================================
-- 功能说明：
-- 获取目标公司最新年报的财务信息：报告年份、营业收入、净利润、总资产
-- 
-- 输出格式：
-- 【财务信息】按【报告年份】年报口径，公司营业收入【营业收入】亿元，净利润【净利润】亿元，总资产【总资产】亿元。
-- 
-- 参数说明：
-- :company_name - 用户入参的公司名称
-- ============================================

WITH CompanyBase AS (
    -- 查询公司基本信息，获取ITCODE
    SELECT ITCODE
    FROM fcdb.tcr0001_v2
    WHERE ITNAME = :company_name
        AND FLAG IN (0, 2)
    LIMIT 1
),
LatestIncomeStatement AS (
    -- 查询最新利润表数据（REPORTYEAR降序，取最新一条）
    SELECT 
        REPORTYEAR AS 报告年份,
        BIZINCO AS 营业收入元,
        NETPROFIT AS 净利润元
    FROM fcdb.tq_fin_proincstatementnew
    WHERE COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND REPORTDATETYPE = '4'  -- 年报
        AND REPORTTYPE = '3'  -- 合并报表
        AND ISVALID = 1
    ORDER BY REPORTYEAR DESC
    LIMIT 1
),
LatestBalanceSheet AS (
    -- 查询最新资产负债表数据（REPORTYEAR降序，取最新一条）
    SELECT 
        TOTASSET AS 总资产元
    FROM fcdb.tq_fin_probalsheetnew
    WHERE COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND REPORTDATETYPE = '4'  -- 年报
        AND REPORTTYPE = '3'  -- 合并报表
        AND ISVALID = 1
    ORDER BY REPORTYEAR DESC
    LIMIT 1
)
SELECT 
    lis.报告年份,
    ROUND(COALESCE(lis.营业收入元, 0) / 100000000, 2) AS 营业收入亿元,
    ROUND(COALESCE(lis.净利润元, 0) / 100000000, 2) AS 净利润亿元,
    ROUND(COALESCE(lbs.总资产元, 0) / 100000000, 2) AS 总资产亿元
FROM LatestIncomeStatement lis
LEFT JOIN LatestBalanceSheet lbs ON 1=1;
