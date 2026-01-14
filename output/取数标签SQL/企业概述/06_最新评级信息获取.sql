-- ============================================
-- 取数标签：最新评级信息获取
-- ============================================
-- 功能说明：
-- 获取目标公司最新年份的主体评级信息
-- 
-- 输出格式：
-- 1. 若只有一个评级机构在最新年份给出评级（即不为空）：
--    【最新评级信息】【评级机构A】在【最新年份】年出具的主体评级为【最新年份评级】，评级展望为【最新年份评级展望】。
-- 
-- 2. 若有多个评级机构在最新年份给出评级，且在给出相同最新年份评级和相同最新年份评级展望：
--    【最新评级信息】【评级机构A】/【评级机构B】在【最新年份】年出具的主体评级均为【最新年份评级】，评级展望均为【最新年份评级展望】。
-- 
-- 3. 若有多个评级机构在最新年份给出评级（即不为空），且在给出相同最新年份评级和不同最新年份评级展望：
--    【最新评级信息】【评级机构A】/【评级机构B】在【最新年份】年出具的主体评级均为【最新年份评级】，评级展望分别为【最新年份评级展望A】、【最新年份评级展望B】。
-- 
-- 4. 若有多个评级机构在最新年份给出评级（即不为空），且在给出不同最新年份评级：
--    【最新评级信息】【评级机构A】在【最新年份】年出具的主体评级为【最新年份评级】；【评级机构B】在【最新年份】年出具的主体评级为【最新年份评级】
-- 
-- 注：若无评级数据，则输出【最新评级信息】无历史评级记录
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
LatestRating AS (
    -- 获取最新年份的评级数据
    SELECT 
        r.RATECOMNAME AS 评级机构,
        r.CREDITRATE AS 信用评级,
        r.EXPTRATING AS 评级展望,
        ROW_NUMBER() OVER (
            PARTITION BY r.RATECOMNAME
            ORDER BY r.PUBLISHDATE DESC
        ) AS rn
    FROM fcdb.tq_bd_creditrtissue r
    WHERE r.COMPCODE = (SELECT ITCODE FROM CompanyBase)
        AND r.RATETYPE = '1'
        AND r.ISVALID = 1
        AND YEAR(STR_TO_DATE(r.PUBLISHDATE, '%Y%m%d')) = (SELECT 最新年份 FROM LatestYear)
)
SELECT 
    ly.最新年份,
    lr.评级机构,
    lr.信用评级 AS 最新年份评级,
    lr.评级展望 AS 最新年份评级展望
FROM LatestYear ly
LEFT JOIN LatestRating lr ON lr.rn = 1
ORDER BY lr.评级机构;
