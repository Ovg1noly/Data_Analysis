-- =====================================================================
-- 家用电器及电子产品在线零售 —— 多维指标取数 SQL
-- 数据源：ec_retail（fact_sales 事实表 + dim_product / dim_category / dim_date）
-- 说明：-- >>> 后的标识用于脚本分块执行与结果导出
--       总量类指标统一用 CTE 预先聚合，避免标量子查询逐行重复扫描
-- =====================================================================

-- >>> q01_monthly_trend
-- 【Q1】月度经营趋势：GMV、订单量、销量、客单价、件单价、环比
-- 口径：GMV = SUM(price)（1 行明细 = 1 件商品）；客单价 = GMV / 订单数
WITH m AS (
    SELECT d.month,
           MAX(d.month_name)               AS month_name,
           COUNT(*)                        AS items,
           COUNT(DISTINCT f.order_id)      AS orders,
           COUNT(DISTINCT f.product_id)    AS sku_cnt,
           COUNT(DISTINCT f.date_key)      AS days,
           SUM(f.price)                    AS gmv
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.month
)
SELECT month,
       month_name                                   AS 月份,
       items                                        AS 销量件数,
       orders                                       AS 订单数,
       ROUND(gmv, 2)                                AS GMV,
       ROUND(gmv / orders, 2)                       AS 客单价,
       ROUND(gmv / items, 2)                        AS 件单价,
       ROUND(gmv / days, 2)                         AS 日均GMV,
       items                                        AS 记录数,
       sku_cnt                                      AS 动销SKU数,
       ROUND((gmv - LAG(gmv) OVER (ORDER BY month))
             / LAG(gmv) OVER (ORDER BY month) * 100, 2) AS GMV环比百分比,
       ROUND((orders - LAG(orders) OVER (ORDER BY month))
             / LAG(orders) OVER (ORDER BY month) * 100, 2) AS 订单环比百分比
FROM m
ORDER BY month;

-- >>> q02_daily_trend
-- 【Q2】日粒度 GMV 与订单量（用于趋势图与大促识别）
SELECT f.date_key                                  AS 日期,
       MAX(d.weekday_name)                         AS 星期,
       COUNT(*)                                    AS 销量件数,
       COUNT(DISTINCT f.order_id)                  AS 订单数,
       ROUND(SUM(f.price), 2)                      AS GMV,
       ROUND(SUM(f.price) / COUNT(DISTINCT f.order_id), 2) AS 客单价
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY f.date_key
ORDER BY f.date_key;

-- >>> q03_category_l1
-- 【Q3】一级品类表现：规模、结构占比、单价水平
WITH agg AS (
    SELECT p.l1,
           COUNT(*)                     AS items,
           COUNT(DISTINCT f.order_id)   AS orders,
           COUNT(DISTINCT f.product_id) AS sku_cnt,
           SUM(f.price)                 AS gmv
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.l1
), tot AS (SELECT SUM(gmv) AS g FROM agg)
SELECT a.l1                                        AS 一级品类,
       a.items                                     AS 销量件数,
       a.orders                                    AS 订单数,
       a.sku_cnt                                   AS 动销SKU数,
       ROUND(a.gmv, 2)                             AS GMV,
       ROUND(a.gmv / t.g * 100, 2)                 AS GMV占比百分比,
       ROUND(a.gmv / a.items, 2)                   AS 件单价,
       ROUND(a.gmv / a.orders, 2)                  AS 单均金额
FROM agg a CROSS JOIN tot t
ORDER BY a.gmv DESC;

-- >>> q04_category_l2
-- 【Q4】二级品类 Top20（剔除未分类，聚焦主力细分市场）
WITH agg AS (
    SELECT p.l1, p.l2, COUNT(*) AS items, SUM(f.price) AS gmv
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE p.l1 <> 'unknown' AND p.l2 IS NOT NULL AND p.l2 <> ''
    GROUP BY p.l1, p.l2
), tot AS (SELECT SUM(gmv) AS g FROM agg)
SELECT CONCAT(a.l1, '.', a.l2)                     AS 二级品类,
       a.items                                     AS 销量件数,
       ROUND(a.gmv, 2)                             AS GMV,
       ROUND(a.gmv / a.items, 2)                   AS 件单价,
       ROUND(a.gmv / t.g * 100, 2)                 AS GMV占比百分比
FROM agg a CROSS JOIN tot t
ORDER BY a.gmv DESC
LIMIT 20;

-- >>> q05_brand_top
-- 【Q5】品牌 Top20：销售额、销量、均价、SKU 覆盖与份额
WITH agg AS (
    SELECT p.brand,
           COUNT(*)                     AS items,
           COUNT(DISTINCT f.product_id) AS sku_cnt,
           SUM(f.price)                 AS gmv
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE p.brand <> 'unknown'
    GROUP BY p.brand
), tot AS (SELECT SUM(gmv) AS g FROM agg)
SELECT a.brand                                     AS 品牌,
       a.items                                     AS 销量件数,
       a.sku_cnt                                   AS 动销SKU数,
       ROUND(a.gmv, 2)                             AS GMV,
       ROUND(a.gmv / a.items, 2)                   AS 件单价,
       ROUND(a.gmv / t.g * 100, 2)                 AS GMV占比百分比
FROM agg a CROSS JOIN tot t
ORDER BY a.gmv DESC
LIMIT 20;

-- >>> q06_brand_concentration
-- 【Q6】品牌集中度：CR5 / CR10 / CR20 与长尾结构
WITH b AS (
    SELECT p.brand, SUM(f.price) AS gmv,
           ROW_NUMBER() OVER (ORDER BY SUM(f.price) DESC) AS rn
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE p.brand <> 'unknown'
    GROUP BY p.brand
), tot AS (SELECT SUM(gmv) AS g FROM b)
SELECT COUNT(*)                                    AS 有效品牌数,
       ROUND(SUM(CASE WHEN rn <= 5  THEN gmv ELSE 0 END) / MAX(t.g) * 100, 2)  AS CR5,
       ROUND(SUM(CASE WHEN rn <= 10 THEN gmv ELSE 0 END) / MAX(t.g) * 100, 2)  AS CR10,
       ROUND(SUM(CASE WHEN rn <= 20 THEN gmv ELSE 0 END) / MAX(t.g) * 100, 2)  AS CR20,
       ROUND(SUM(CASE WHEN rn > 20  THEN gmv ELSE 0 END) / MAX(t.g) * 100, 2)  AS 长尾品牌占比
FROM b CROSS JOIN tot t;

-- >>> q07_price_band
-- 【Q7】价格带结构：件数、订单、GMV 贡献
WITH t AS (
    SELECT CASE
             WHEN price < 50    THEN '1. 50元以下'
             WHEN price < 100   THEN '2. 50-100元'
             WHEN price < 300   THEN '3. 100-300元'
             WHEN price < 500   THEN '4. 300-500元'
             WHEN price < 1000  THEN '5. 500-1000元'
             WHEN price < 2000  THEN '6. 1000-2000元'
             WHEN price < 5000  THEN '7. 2000-5000元'
             ELSE                    '8. 5000元以上'
           END AS band,
           COUNT(*)                   AS items,
           COUNT(DISTINCT order_id)   AS orders,
           SUM(price)                 AS gmv,
           AVG(price)                 AS avg_p
    FROM fact_sales
    GROUP BY band
), tot AS (SELECT SUM(items) AS i, SUM(gmv) AS g FROM t)
SELECT t.band                                      AS 价格带,
       t.items                                     AS 销量件数,
       t.orders                                    AS 订单数,
       ROUND(t.gmv, 2)                             AS GMV,
       ROUND(t.gmv / o.g * 100, 2)                 AS GMV占比百分比,
       ROUND(t.items / o.i * 100, 2)               AS 件数占比百分比,
       ROUND(t.avg_p, 2)                           AS 件单价
FROM t CROSS JOIN tot o
ORDER BY t.band;

-- >>> q08_hourly
-- 【Q8】下单时段分布（北京时间）：订单、GMV 与日均单量
WITH t AS (
    SELECT hour,
           COUNT(*)                 AS items,
           COUNT(DISTINCT order_id) AS orders,
           COUNT(DISTINCT date_key) AS days,
           SUM(price)               AS gmv
    FROM fact_sales
    GROUP BY hour
)
SELECT hour                                        AS 小时,
       items                                       AS 销量件数,
       orders                                      AS 订单数,
       ROUND(gmv, 2)                               AS GMV,
       ROUND(orders / days, 1)                     AS 日均订单数
FROM t
ORDER BY hour;

-- >>> q09_weekday_hour
-- 【Q9】星期 × 小时下单热力（供热力图使用）
SELECT d.weekday_num                               AS 星期序号,
       MAX(d.weekday_name)                         AS 星期,
       f.hour                                      AS 小时,
       COUNT(DISTINCT f.order_id)                  AS 订单数
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.weekday_num, f.hour
ORDER BY d.weekday_num, f.hour;

-- >>> q10_weekday
-- 【Q10】星期效应：工作日 vs 周末
SELECT d.weekday_num                               AS 星期序号,
       MAX(d.weekday_name)                         AS 星期,
       COUNT(DISTINCT f.date_key)                  AS 天数,
       ROUND(SUM(f.price) / COUNT(DISTINCT f.date_key), 2) AS 日均GMV,
       ROUND(COUNT(DISTINCT f.order_id) / COUNT(DISTINCT f.date_key), 1) AS 日均订单数,
       ROUND(SUM(f.price) / COUNT(DISTINCT f.order_id), 2) AS 客单价
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.weekday_num
ORDER BY d.weekday_num;

-- >>> q11_category_month_matrix
-- 【Q11】一级品类 × 月份 GMV 矩阵（透视表数据源）
SELECT p.l1                                        AS 一级品类,
       d.month                                     AS 月份,
       ROUND(SUM(f.price), 2)                      AS GMV
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
JOIN dim_date d    ON f.date_key   = d.date_key
GROUP BY p.l1, d.month
ORDER BY p.l1, d.month;

-- >>> q12_brand_category_matrix
-- 【Q12】Top10 品牌 × 一级品类 GMV（品牌战线诊断）
WITH tb AS (
    SELECT p.brand
    FROM fact_sales f JOIN dim_product p ON f.product_id = p.product_id
    WHERE p.brand <> 'unknown'
    GROUP BY p.brand ORDER BY SUM(f.price) DESC LIMIT 10
)
SELECT p.brand                                     AS 品牌,
       p.l1                                        AS 一级品类,
       ROUND(SUM(f.price), 2)                      AS GMV
FROM tb
JOIN dim_product p  ON p.brand = tb.brand
JOIN fact_sales f   ON f.product_id = p.product_id
GROUP BY p.brand, p.l1
ORDER BY p.brand, GMV DESC;

-- >>> q13_order_size
-- 【Q13】订单件数分布（购物篮规模）
WITH t AS (
    SELECT order_id, COUNT(*) AS items FROM fact_sales GROUP BY order_id
), agg AS (
    SELECT items, COUNT(*) AS orders FROM t GROUP BY items
), tot AS (SELECT SUM(orders) AS o FROM agg)
SELECT a.items                                     AS 订单件数,
       a.orders                                    AS 订单数,
       ROUND(a.orders / tt.o * 100, 2)              AS 订单占比百分比
FROM agg a CROSS JOIN tot tt
WHERE a.items <= 10
ORDER BY a.items;

-- >>> q14_order_value_dist
-- 【Q14】订单金额分档（客单价结构）
WITH t AS (
    SELECT order_id, SUM(price) AS amt FROM fact_sales GROUP BY order_id
), agg AS (
    SELECT CASE
             WHEN amt < 100   THEN '1. <100元'
             WHEN amt < 300   THEN '2. 100-300元'
             WHEN amt < 500   THEN '3. 300-500元'
             WHEN amt < 1000  THEN '4. 500-1000元'
             WHEN amt < 2000  THEN '5. 1000-2000元'
             WHEN amt < 5000  THEN '6. 2000-5000元'
             ELSE                  '7. >=5000元'
           END AS band,
           COUNT(*) AS orders, SUM(amt) AS gmv, AVG(amt) AS avg_amt
    FROM t GROUP BY band
), tot AS (SELECT SUM(orders) AS o FROM agg)
SELECT a.band                                      AS 订单金额档,
       a.orders                                    AS 订单数,
       ROUND(a.orders / tt.o * 100, 2)              AS 订单占比百分比,
       ROUND(a.gmv, 2)                             AS GMV,
       ROUND(a.avg_amt, 2)                         AS 档内均值
FROM agg a CROSS JOIN tot tt
ORDER BY a.band;

-- >>> q15_user_repeat
-- 【Q15】用户复购结构（样本：有 user_id 的记录，约占全量 1/4）
WITH t AS (
    SELECT user_id, COUNT(DISTINCT order_id) AS ord
    FROM fact_sales WHERE user_id IS NOT NULL GROUP BY user_id
), agg AS (
    SELECT ord, COUNT(*) AS users FROM t GROUP BY ord
), tot AS (SELECT SUM(users) AS u FROM agg)
SELECT a.ord                                       AS 购买订单数,
       a.users                                     AS 用户数,
       ROUND(a.users / tt.u * 100, 2)               AS 用户占比百分比
FROM agg a CROSS JOIN tot tt
WHERE a.ord <= 15
ORDER BY a.ord;

-- >>> q16_user_summary
-- 【Q16】用户价值分层汇总：复购率、人均订单、人均消费
WITH t AS (
    SELECT user_id, COUNT(DISTINCT order_id) AS ord, SUM(price) AS gmv
    FROM fact_sales WHERE user_id IS NOT NULL GROUP BY user_id
)
SELECT COUNT(*)                                    AS 有ID用户数,
       ROUND(AVG(ord), 2)                          AS 人均订单数,
       ROUND(AVG(gmv), 2)                          AS 人均消费额,
       ROUND(SUM(CASE WHEN ord >= 2 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS 复购率百分比,
       ROUND(SUM(CASE WHEN ord >= 5 THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS 高频用户占比百分比
FROM t;

-- >>> q17_top_products
-- 【Q17】畅销单品 Top20（销量榜）
SELECT f.product_id                                AS 商品ID,
       MAX(p.brand)                                AS 品牌,
       MAX(p.category_code)                        AS 品类编码,
       COUNT(*)                                    AS 销量件数,
       ROUND(SUM(f.price), 2)                      AS GMV,
       ROUND(AVG(f.price), 2)                      AS 件均价
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY f.product_id
ORDER BY 销量件数 DESC, GMV DESC
LIMIT 20;

-- >>> q18_month_category_share
-- 【Q18】各月品类结构占比（%），用于结构漂移分析
WITH m AS (
    SELECT d.month, p.l1, SUM(f.price) AS gmv
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    JOIN dim_date d    ON f.date_key   = d.date_key
    GROUP BY d.month, p.l1
)
SELECT l1                                          AS 一级品类,
       month                                       AS 月份,
       ROUND(gmv, 2)                               AS GMV,
       ROUND(gmv / SUM(gmv) OVER (PARTITION BY month) * 100, 2) AS 当月份额百分比
FROM m
ORDER BY 一级品类, 月份;

-- >>> q19_promo_days
-- 【Q19】大促日对比：618 / 99 / 双11 与平日基线
WITH t AS (
    SELECT CASE
             WHEN date_key BETWEEN '2020-06-16' AND '2020-06-20' THEN '1. 6.18大促(6.16-6.20)'
             WHEN date_key BETWEEN '2020-09-07' AND '2020-09-11' THEN '2. 9.9大促(9.7-9.11)'
             WHEN date_key BETWEEN '2020-11-09' AND '2020-11-13' THEN '3. 双11(11.9-11.13)'
             WHEN date_key BETWEEN '2020-05-01' AND '2020-05-05' THEN '4. 五一(5.1-5.5)'
             WHEN date_key BETWEEN '2020-10-01' AND '2020-10-03' THEN '5. 国庆(10.1-10.3)'
             ELSE '6. 平日'
           END AS seg,
           COUNT(DISTINCT date_key) AS days,
           SUM(price)               AS gmv,
           COUNT(DISTINCT order_id) AS orders
    FROM fact_sales
    GROUP BY seg
)
SELECT seg                                         AS 时段类型,
       days                                        AS 天数,
       ROUND(gmv, 2)                               AS GMV,
       ROUND(gmv / days, 2)                        AS 日均GMV,
       ROUND(orders / days, 1)                     AS 日均订单数,
       ROUND(gmv / orders, 2)                      AS 客单价
FROM t
ORDER BY 日均GMV DESC;

-- >>> q20_unknown_quality
-- 【Q20】数据质量核查：未分类体量与结构
WITH agg AS (
    SELECT CASE WHEN p.l1 = 'unknown' THEN '品类缺失' ELSE '品类完整' END AS grp,
           COUNT(*) AS recs, SUM(f.price) AS gmv, AVG(f.price) AS avg_p
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY grp
), tot AS (SELECT SUM(recs) AS r, SUM(gmv) AS g FROM agg)
SELECT a.grp                                       AS 分组,
       a.recs                                      AS 记录数,
       ROUND(a.recs / t.r * 100, 2)                AS 记录占比百分比,
       ROUND(a.gmv, 2)                             AS GMV,
       ROUND(a.gmv / t.g * 100, 2)                 AS GMV占比百分比,
       ROUND(a.avg_p, 2)                           AS 件单价
FROM agg a CROSS JOIN tot t;

-- >>> q21_category_price_matrix
-- 【Q21】一级品类 × 价格带 GMV 矩阵（品类价格结构诊断）
WITH t AS (
    SELECT p.l1,
           CASE
             WHEN f.price < 50   THEN '1. <50'
             WHEN f.price < 100  THEN '2. 50-100'
             WHEN f.price < 300  THEN '3. 100-300'
             WHEN f.price < 500  THEN '4. 300-500'
             WHEN f.price < 1000 THEN '5. 500-1000'
             WHEN f.price < 2000 THEN '6. 1000-2000'
             ELSE                     '7. >=2000'
           END AS band,
           SUM(f.price) AS gmv
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.l1, band
)
SELECT l1 AS 一级品类, band AS 价格带, ROUND(gmv, 2) AS GMV,
       ROUND(gmv / SUM(gmv) OVER (PARTITION BY l1) * 100, 2) AS 品类内占比百分比
FROM t
ORDER BY 一级品类, 价格带;
