-- ============================================
-- 取数标签：企业上市情况获取
-- ============================================
-- 功能说明：
-- 若目标公司为上市公司，获取目标公司的上市时间、交易市场、上市板块、证券代码、最新市值
-- 
-- 输出格式：
-- 【企业上市情况】公司于【上市日期】在【交易市场】【上市板块】上市，证券代码 【证券代码】，最新市值【市值】亿元。
-- 注：上市日期展示格式为：XXXX-XX-XX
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
StockInfo AS (
    -- 查询股票基本信息
    SELECT 
        sk.LISTDATE AS 上市日期,
        sk.EXCHANGE AS 交易市场代码,
        CASE sk.EXCHANGE
            WHEN '001002' THEN '上海证券交易所'
            WHEN '001003' THEN '深圳证券交易所'
            WHEN '001066' THEN '北京证券交易所'
            ELSE sk.EXCHANGE
        END AS 交易市场,
        sk.BOARD AS 上市板块,
        sk.SYMBOL AS 证券码,
        CASE sk.EXCHANGE
            WHEN '001002' THEN '.SH'
            WHEN '001003' THEN '.SZ'
            WHEN '001066' THEN '.BJ'
            ELSE ''
        END AS 证券代码后缀,
        sk.SECODE AS 证券内码
    FROM fcdb.tq_sk_basicinfo sk
    INNER JOIN CompanyBase cb ON sk.COMPCODE = cb.ITCODE
    WHERE sk.ISVALID = 1
        AND sk.LISTSTATUS = '1'
        AND sk.EXCHANGE != '001004'  -- 去除枚举键为001004的数据
    LIMIT 1
),
LatestMarketCap AS (
    -- 查询最新市值（TRADEDATE降序，取最新一条）
    SELECT 
        TOTMKTCAP AS 市值万元
    FROM fcdb.tq_qt_skdailyprice
    WHERE SECODE = (SELECT 证券内码 FROM StockInfo)
        AND ISVALID = 1
    ORDER BY TRADEDATE DESC
    LIMIT 1
)
SELECT 
    si.上市日期,
    si.交易市场,
    si.上市板块,
    CONCAT(si.证券码, si.证券代码后缀) AS 证券代码,
    ROUND(COALESCE(lmc.市值万元, 0) / 10000, 2) AS 市值亿元
FROM StockInfo si
LEFT JOIN LatestMarketCap lmc ON 1=1;
