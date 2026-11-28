-- =====================================================================
-- 家用电器及电子产品在线零售分析 —— 数据仓库建表脚本
-- 模型：星型模型（1 事实表 + 3 维度表）
--   fact_sales   销售明细事实表（订单行粒度，1 行 = 1 件商品）
--   dim_product  商品维度（含品类、品牌）
--   dim_category 品类维度（三级层次）
--   dim_date     日期维度
-- =====================================================================

CREATE DATABASE IF NOT EXISTS ec_retail
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE ec_retail;

DROP VIEW  IF EXISTS v_sales;
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------------
-- 维度表：品类（category_code 形如 electronics.smartphone，拆三级）
-- ---------------------------------------------------------------------
CREATE TABLE dim_category (
  category_id   BIGINT       NOT NULL COMMENT '品类ID',
  category_code VARCHAR(120) NOT NULL COMMENT '品类编码，点号分隔三级',
  l1            VARCHAR(40)  NOT NULL COMMENT '一级品类',
  l2            VARCHAR(60)  DEFAULT NULL COMMENT '二级品类',
  l3            VARCHAR(60)  DEFAULT NULL COMMENT '三级品类',
  PRIMARY KEY (category_id),
  KEY idx_cc (category_code)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT '品类维度表';

-- ---------------------------------------------------------------------
-- 维度表：商品（一个 SKU 一行，冗余品类层级便于取数）
-- ---------------------------------------------------------------------
CREATE TABLE dim_product (
  product_id    BIGINT      NOT NULL COMMENT '商品ID',
  category_id   BIGINT      DEFAULT NULL COMMENT '品类ID',
  category_code VARCHAR(120) NOT NULL DEFAULT 'unknown',
  l1            VARCHAR(40)  NOT NULL DEFAULT 'unknown',
  l2            VARCHAR(60)  DEFAULT NULL,
  l3            VARCHAR(60)  DEFAULT NULL,
  brand         VARCHAR(80)  NOT NULL DEFAULT 'unknown',
  n_records     INT          DEFAULT 0 COMMENT '累计售出件数',
  avg_price     DECIMAL(12,2) DEFAULT NULL COMMENT '件均价',
  first_sale    DATETIME     DEFAULT NULL,
  last_sale     DATETIME     DEFAULT NULL,
  PRIMARY KEY (product_id),
  KEY idx_brand (brand),
  KEY idx_cat (category_id),
  KEY idx_l1 (l1)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT '商品维度表';

-- ---------------------------------------------------------------------
-- 维度表：日期
-- ---------------------------------------------------------------------
CREATE TABLE dim_date (
  date_key     DATE     NOT NULL,
  year         SMALLINT NOT NULL,
  month        TINYINT  NOT NULL,
  month_name   VARCHAR(10) NOT NULL,
  day          TINYINT  NOT NULL,
  weekday_num  TINYINT  NOT NULL COMMENT '1=周一 ... 7=周日',
  weekday_name VARCHAR(6) NOT NULL,
  is_weekend   TINYINT  NOT NULL,
  week_of_year TINYINT  NOT NULL,
  PRIMARY KEY (date_key)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT '日期维度表';

-- ---------------------------------------------------------------------
-- 事实表：销售明细（先建无二级索引版本，导入完成后再建索引以提速）
-- ---------------------------------------------------------------------
CREATE TABLE fact_sales (
  id          BIGINT      NOT NULL AUTO_INCREMENT,
  order_id    BIGINT      NOT NULL COMMENT '订单ID',
  product_id  BIGINT      NOT NULL COMMENT '商品ID',
  category_id BIGINT      DEFAULT NULL COMMENT '品类ID（可为空：源数据缺失）',
  event_time  DATETIME    NOT NULL COMMENT '下单时间（北京时间）',
  date_key    DATE        NOT NULL,
  hour        TINYINT     NOT NULL COMMENT '下单小时 0-23',
  price       DECIMAL(12,2) NOT NULL COMMENT '成交单价',
  user_id     BIGINT      DEFAULT NULL COMMENT '用户ID（大量缺失）',
  PRIMARY KEY (id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT '销售明细事实表';

-- ---------------------------------------------------------------------
-- 宽表视图：事实 + 三维度，供分析取数使用
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_sales AS
SELECT f.id,
       f.order_id,
       f.product_id,
       f.event_time,
       f.date_key,
       f.hour,
       f.price,
       f.user_id,
       p.brand,
       p.category_code,
       p.l1,
       p.l2,
       p.l3,
       d.year,
       d.month,
       d.month_name,
       d.weekday_num,
       d.weekday_name,
       d.is_weekend
FROM fact_sales f
LEFT JOIN dim_product  p ON f.product_id  = p.product_id
LEFT JOIN dim_category c ON f.category_id = c.category_id
LEFT JOIN dim_date     d ON f.date_key    = d.date_key;
