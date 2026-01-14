-- ============================================
-- 取数标签：企业属性获取
-- ============================================
-- 功能说明：
-- 获取目标公司企业注册日期、成立时长、企业属性、是否上市的截面信息
-- 
-- 输出格式：
-- 【企业属性】公司成立于【注册日期】，至今约【成立时长】年；为【企业属性】属性的【是否上市】。
-- 注：注册日期展示格式为：XXXX-XX-XX
-- 
-- 参数说明：
-- :company_name - 用户入参的公司名称
-- ============================================

WITH CompanyBase AS (
    -- 查询公司基本信息，获取ITCODE和注册日期
    SELECT 
        ITCODE,
        CR0001_002 AS 注册日期,
        YEAR(CR0001_002) AS 注册年份
    FROM fcdb.tcr0001_v2
    WHERE ITNAME = :company_name
        AND FLAG IN (0, 2)
    LIMIT 1
),
CompanyOrgType AS (
    -- 查询企业属性
    SELECT 
        ot.ORGTYPECODE,
        CASE ot.ORGTYPECODE
            WHEN 'A01' THEN '央企'
            WHEN 'A02' THEN '地方国企'
            WHEN 'A03' THEN '其他国企'
            WHEN 'A04' THEN '民营企业'
            WHEN 'A05' THEN '集体企业'
            WHEN 'A06' THEN '外资企业'
            WHEN 'A07' THEN '中外合资企业'
            ELSE ot.ORGTYPECODE
        END AS 企业属性
    FROM fcdb.tq_comp_orgtype ot
    INNER JOIN CompanyBase cb ON ot.COMPCODE = cb.ITCODE
    WHERE ot.ISVALID = 1
    LIMIT 1
),
CompanyListStatus AS (
    -- 查询是否上市（根据取数逻辑，使用TQ_COMP_INFO表的ISLIST字段）
    SELECT 
        CASE 
            WHEN ci.ISLIST = 1 THEN '上市公司'
            ELSE '非上市公司'
        END AS 是否上市
    FROM fcdb.tq_comp_info ci
    INNER JOIN CompanyBase cb ON ci.COMPCODE = cb.ITCODE
    WHERE ci.ISVALID = 1
    LIMIT 1
)
SELECT 
    cb.注册日期,
    YEAR(CURDATE()) - cb.注册年份 AS 成立时长,
    COALESCE(cot.企业属性, '未知') AS 企业属性,
    COALESCE(cls.是否上市, '非上市公司') AS 是否上市
FROM CompanyBase cb
LEFT JOIN CompanyOrgType cot ON 1=1
LEFT JOIN CompanyListStatus cls ON 1=1;
