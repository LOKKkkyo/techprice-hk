# TechPrice HK（科格價）全端後台起步包

呢個起步包包含：
- `schema.sql`：PostgreSQL / Supabase 資料庫結構（`products`、`retailers`、`price_snapshots`、`price_alerts`）。
- `backend/main.py`：FastAPI 後台伺服器（支援本地 SQLite 免安裝測試，或直接駁 Supabase PostgreSQL）。
- `worker/sync_prices.py`：合法 API / 聯盟數據 Feed 定期更新程式（已預留淘寶開放平台 API、JSON Feed 同 CSV Feed 接駁位）。
- `.github/workflows/sync_prices.yml`：免費 GitHub Actions 定時排程（每 6 小時自動更新一次）。
- `.env.example`：環境變數設定範本。

## 1. 本地快速測試（2 分鐘）
```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```
打開瀏覽器前往 `http://127.0.0.1:8000/docs` 即可試玩所有 API（`/api/products`、`/api/products/{id}/history`、`/api/alerts`）。

## 2. 正式上線部署流程
1. **資料庫**：註冊 [Supabase](https://supabase.com/)（免費版），建立專案後去 SQL Editor 貼上並執行 `schema.sql`。
2. **後台伺服器**：將此資料夾推上 GitHub，再連接 [Render](https://render.com/) 或 [Railway](https://railway.app/) 部署 `backend/main.py`，設定環境變數 `DATABASE_URL` 同 `ALLOWED_ORIGINS`。
3. **定期更新程式**：喺 GitHub Repo Settings → Secrets 加入 `DATABASE_URL` 及合法數據來源金鑰，GitHub Actions 就會每 6 小時自動行一次 `worker/sync_prices.py`。
4. **前端接駁**：將前端 `techprice_hk.html` 原本嘅 `BASE_PRODUCTS` 改為 `fetch("https://你的後台網址/api/products")`。

## 重要提醒：合法數據來源
豐澤、友和、Price.com.hk 並無免費公開即時報價 API，亦禁止未經授權嘅爬蟲抓取；建議優先接駁：
- **淘寶開放平台 / 阿里媽媽聯盟 API**（可合法取價及賺取分潤）
- **各商戶/聯盟網絡提供嘅官方 Data Feed**（如 CSV / JSON 商品目錄）
- **用戶投稿 + 人工審核報價**（配合現有「新增/匯入」功能）
