CREATE TABLE products (
  id INT AUTO_INCREMENT PRIMARY KEY,
  product_id VARCHAR(36) NOT NULL UNIQUE COMMENT '商品唯一ID',
  name VARCHAR(255) NOT NULL COMMENT '商品名称，如：红富士苹果',
  category VARCHAR(255) COMMENT '分类',
  description TEXT COMMENT '简述',
  details TEXT COMMENT '图文详情',
  product_images JSON COMMENT '图片',
  origin VARCHAR(255) COMMENT '产地',
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE fruit_skus (
  id INT AUTO_INCREMENT PRIMARY KEY,
  sku_id VARCHAR(36) NOT NULL UNIQUE COMMENT 'SKU唯一ID',
  product_id VARCHAR(36) NOT NULL COMMENT '逻辑关联SPU的product_id',
  weight VARCHAR(50) COMMENT '规格重量',
  packaging VARCHAR(100) COMMENT '包装方式',
  price DECIMAL(10, 2) NOT NULL COMMENT '价格',
  market_price DECIMAL(10, 2) DEFAULT 0 COMMENT '市场价',
  inventory INT DEFAULT 0 COMMENT '库存',
  spec JSON COMMENT '额外规格字段',
  shelf_life VARCHAR(50) COMMENT '保质期',
  origin VARCHAR(255) COMMENT '产地（覆盖SPU）',
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_product_id (product_id)  -- 推荐添加索引，加速查询
);
CREATE TABLE product_tags (
  id INT AUTO_INCREMENT PRIMARY KEY,
  tag_name VARCHAR(100) NOT NULL UNIQUE COMMENT '标签名，如：新品推荐',
  tag_status TINYINT DEFAULT 1 COMMENT '标签状态：0=关闭，1=开启',
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
CREATE TABLE product_tag_relation (
  id INT AUTO_INCREMENT PRIMARY KEY,
  product_id VARCHAR(36) NOT NULL COMMENT '逻辑关联商品ID',
  tag_id INT NOT NULL COMMENT '逻辑关联标签ID',
  sort_order INT DEFAULT 0 COMMENT '排序字段（可选）',
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_product (product_id),
  INDEX idx_tag (tag_id)
);