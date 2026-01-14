-- ============================================
-- 取数标签：评级机构历史评级信息
-- ============================================
-- 功能说明：
-- 获取目标公司近3年（最新年份、最新年份-1、最新年份-2）的评级信息
-- 包括：评级机构、各年份评级、评级展望、评级变动说明
-- 
-- 输出格式：
-- 评级机构 | 【最新年份】（最新）| 【最新年份-1】 | 【最新年份-2】 | 评级展望 | 评级变动说明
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
LatestYear AS (
    -- 获取最新年份（PUBLISHDATE降序，取最新一条的年份）
    SELECT 
        YEAR(STR_TO_DATE(MAX(PUBLISHDATE), '%Y%m%d')) AS 最新年份
    FROM fcdb.tq_bd_creditrtissue
    WHERE COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND RATETYPE = '1'  -- 主体评级
        AND ISVALID = 1
),
RatingAgencies AS (
    -- 获取在最新年份、最新年份-1、最新年份-2出具评级的评级机构
    SELECT DISTINCT
        RATECOMNAME AS 评级机构
    FROM fcdb.tq_bd_creditrtissue
    WHERE COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND RATETYPE = '1'
        AND ISVALID = 1
        AND YEAR(STR_TO_DATE(PUBLISHDATE, '%Y%m%d')) BETWEEN 
            (SELECT 最新年份 - 2 FROM LatestYear) AND 
            (SELECT 最新年份 FROM LatestYear)
),
RatingData AS (
    -- 获取各年份的评级数据
    SELECT 
        r.RATECOMNAME AS 评级机构,
        YEAR(STR_TO_DATE(r.PUBLISHDATE, '%Y%m%d')) AS 评级年份,
        r.CREDITRATE AS 信用评级,
        r.EXPTRATING AS 评级展望,
        ROW_NUMBER() OVER (
            PARTITION BY r.RATECOMNAME, YEAR(STR_TO_DATE(r.PUBLISHDATE, '%Y%m%d'))
            ORDER BY r.PUBLISHDATE DESC
        ) AS rn
    FROM fcdb.tq_bd_creditrtissue r
    WHERE r.COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND r.RATETYPE = '1'
        AND r.ISVALID = 1
        AND YEAR(STR_TO_DATE(r.PUBLISHDATE, '%Y%m%d')) BETWEEN 
            (SELECT 最新年份 - 2 FROM LatestYear) AND 
            (SELECT 最新年份 FROM LatestYear)
)
SELECT 
    ra.评级机构,
    ly.最新年份,
    ly.最新年份 - 1 AS 最新年份减1,
    ly.最新年份 - 2 AS 最新年份减2,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 AND rd.rn = 1 THEN rd.信用评级 END) AS 最新年份评级,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 1 AND rd.rn = 1 THEN rd.信用评级 END) AS 最新年份减1评级,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 2 AND rd.rn = 1 THEN rd.信用评级 END) AS 最新年份减2评级,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 AND rd.rn = 1 THEN rd.评级展望 END) AS 最新年份评级展望,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 1 AND rd.rn = 1 THEN rd.评级展望 END) AS 最新年份减1评级展望,
    MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 2 AND rd.rn = 1 THEN rd.评级展望 END) AS 最新年份减2评级展望,
    -- 评级变动说明（需要根据业务逻辑计算）
    CASE 
        WHEN MAX(CASE WHEN rd.评级年份 = ly.最新年份 AND rd.rn = 1 THEN rd.信用评级 END) = 
             MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 1 AND rd.rn = 1 THEN rd.信用评级 END) AND
             MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 1 AND rd.rn = 1 THEN rd.信用评级 END) = 
             MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 2 AND rd.rn = 1 THEN rd.信用评级 END) THEN '维持'
        WHEN MAX(CASE WHEN rd.评级年份 = ly.最新年份 AND rd.rn = 1 THEN rd.信用评级 END) = 
             MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 1 AND rd.rn = 1 THEN rd.信用评级 END) AND
             MAX(CASE WHEN rd.评级年份 = ly.最新年份 - 2 AND rd.rn = 1 THEN rd.信用评级 END) IS NULL THEN '维持'
        ELSE '评级变动'
    END AS 评级变动说明
FROM RatingAgencies ra
CROSS JOIN LatestYear ly
LEFT JOIN RatingData rd ON rd.评级机构 = ra.评级机构
GROUP BY ra.评级机构, ly.最新年份
ORDER BY ra.评级机构;
