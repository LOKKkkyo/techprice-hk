-- TechPrice HK（科格價）PostgreSQL / Supabase 資料庫結構
-- 可直接貼入 Supabase SQL Editor 執行

CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  brand TEXT NOT NULL,
  category TEXT NOT NULL,
  specs TEXT DEFAULT '',
  rrp NUMERIC(10, 2) NOT NULL,
  search_key TEXT NOT NULL,
  best_window TEXT DEFAULT '雙11 / 618 / 聖誕',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS retailers (
  code TEXT PRIMARY KEY,         -- e.g. 'fortress', 'price', 'yoho', 'taobao', 'hktvmall'
  display_name TEXT NOT NULL,
  is_official BOOLEAN DEFAULT TRUE,
  search_url_template TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_snapshots (
  id BIGSERIAL PRIMARY KEY,
  product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  retailer_code TEXT NOT NULL REFERENCES retailers(code),
  price NUMERIC(10, 2) NOT NULL,
  currency TEXT DEFAULT 'HKD',
  warranty_type TEXT DEFAULT 'official', -- 'official' | 'parallel'
  note TEXT DEFAULT '',
  source_url TEXT DEFAULT '',
  recorded_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_snapshots_product_time
  ON price_snapshots(product_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS price_alerts (
  id BIGSERIAL PRIMARY KEY,
  product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  target_price NUMERIC(10, 2) NOT NULL,
  email TEXT NOT NULL,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 預設四大核心平台
INSERT INTO retailers (code, display_name, is_official, search_url_template) VALUES
  ('fortress', 'Fortress 豐澤', TRUE, 'https://www.fortress.com.hk/zh-hk/search?text={query}'),
  ('price', 'Price.com.hk', TRUE, 'https://www.price.com.hk/search.php?g=A&q={query}'),
  ('yoho', '友和 YOHO', TRUE, 'https://www.yohohongkong.com/zh-hk/search?q={query}'),
  ('taobao', '淘寶 Taobao', FALSE, 'https://s.taobao.com/search?q={query}')
ON CONFLICT (code) DO NOTHING;
