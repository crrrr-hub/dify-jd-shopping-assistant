-- =============================================================
-- 京东问京言 —— 后端服务 建表脚本
-- 数据库：difyshop   字符集：utf8mb4   排序规则：utf8mb4_unicode_ci
-- =============================================================

CREATE DATABASE IF NOT EXISTS `difyshop`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `difyshop`;

-- -------------------------------------------------------------
-- 表1：category 商品分类
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `category` (
  `id`   INT         NOT NULL AUTO_INCREMENT COMMENT '分类ID',
  `name` VARCHAR(50) NOT NULL                COMMENT '分类名称',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品分类';

-- -------------------------------------------------------------
-- 表2：product 商品
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `product` (
  `id`          INT           NOT NULL AUTO_INCREMENT COMMENT '商品ID',
  `category_id` INT           NOT NULL                COMMENT '所属分类ID',
  `title`       VARCHAR(200)  NOT NULL                COMMENT '商品标题',
  `brand`       VARCHAR(50)   DEFAULT NULL            COMMENT '品牌',
  `price`       DECIMAL(10,2) NOT NULL                COMMENT '价格',
  `image`       VARCHAR(300)  DEFAULT NULL            COMMENT '主图URL（远程地址）',
  `description` TEXT                                  COMMENT '商品详情',
  `sales`       INT           DEFAULT 0               COMMENT '销量',
  `attrs`       JSON          DEFAULT NULL            COMMENT '动态参数',
  `status`      TINYINT       DEFAULT 1               COMMENT '1上架 0下架',
  `created_at`  DATETIME      DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_category_id` (`category_id`),
  KEY `idx_brand` (`brand`),
  KEY `idx_price` (`price`),
  KEY `idx_sales` (`sales`),
  KEY `idx_status_sales` (`status`, `sales`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品表';

-- -------------------------------------------------------------
-- 可选：中期优化（标题 ngram 全文索引 + 常用 JSON 参数虚拟列）
-- 数据量超过 1 万后可手动执行，提升模糊匹配性能
-- -------------------------------------------------------------
-- ALTER TABLE `product` ADD FULLTEXT INDEX `ft_title` (`title`) WITH PARSER ngram;
-- ALTER TABLE `product`
--   ADD COLUMN `v_ram` VARCHAR(50) GENERATED ALWAYS AS (JSON_UNQUOTE(JSON_EXTRACT(`attrs`, '$.ram'))) STORED,
--   ADD INDEX `idx_v_ram` (`v_ram`);
