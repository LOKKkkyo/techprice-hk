"""
TechPrice HK 合法 API / 聯盟數據定期更新程式 (Worker)
支援模式：
1. Taobao Open Platform / 阿里媽媽官方 API (填入 App Key / Secret 後啟用)
2. 合法合作商戶 / 聯盟數據 Feed (CSV 或 JSON Data Feed)
3. 本地乾跑測試 (--dry-run)

設計原則：唔會做未授權爬蟲，全部透過官方 API 或獲授權嘅 Feed 寫入資料庫。
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime
from typing import List, Dict
import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from main import SessionLocal, Product, PriceSnapshot  # noqa: E402


def fetch_from_affiliate_json(feed_url: str) -> List[Dict]:
    """
    從獲授權嘅聯盟數據 Feed (JSON API) 讀取報價。
    預期格式: [{"product_id": "...", "retailer_code": "yoho", "price": 3450, "warranty_type": "official", "note": "", "source_url": ""}]
    """
    if not feed_url:
        return []
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(feed_url)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, list) else data.get("items", [])


def fetch_from_taobao_api() -> List[Dict]:
    """
    淘寶開放平台 / 阿里媽媽 API 接駁位。
    申請開通後於 .env 設定 TAOBAO_APP_KEY、TAOBAO_APP_SECRET、TAOBAO_ADZONE_ID。
    """
    app_key = os.getenv("TAOBAO_APP_KEY", "")
    app_secret = os.getenv("TAOBAO_APP_SECRET", "")
    if not (app_key and app_secret):
        print("[INFO] 未設定 TAOBAO_APP_KEY / TAOBAO_APP_SECRET，跳過淘寶 API 同步。")
        return []
    # TODO: 依阿里媽媽 SDK 簽名規範呼叫 taobao.tbk.dg.material.optional.upgrade
    return []


def fetch_from_csv_feed(csv_path: str) -> List[Dict]:
    """讀取本地或下載好嘅商戶報價 CSV 檔。"""
    if not csv_path or not os.path.exists(csv_path):
        return []
    rows = []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("product_id") and row.get("price"):
                rows.append({
                    "product_id": row["product_id"].strip(),
                    "retailer_code": row.get("retailer_code", "price").strip(),
                    "price": float(row["price"]),
                    "warranty_type": row.get("warranty_type", "official").strip(),
                    "note": row.get("note", "").strip(),
                    "source_url": row.get("source_url", "").strip(),
                })
    return rows


def save_snapshots(records: List[Dict], dry_run: bool = False) -> int:
    if not records:
        print("[INFO] 冇新報價需要寫入。")
        return 0
    if dry_run:
        print(f"[DRY-RUN] 預覽 {len(records)} 筆報價：", json.dumps(records[:5], ensure_ascii=False))
        return len(records)

    db = SessionLocal()
    saved = 0
    try:
        valid_ids = {p.id for p in db.query(Product.id).all()}
        for r in records:
            if r["product_id"] not in valid_ids:
                print(f"[SKIP] 未知 product_id: {r['product_id']}")
                continue
            db.add(PriceSnapshot(
                product_id=r["product_id"],
                retailer_code=r["retailer_code"],
                price=float(r["price"]),
                warranty_type=r.get("warranty_type", "official"),
                note=r.get("note", ""),
                source_url=r.get("source_url", ""),
                recorded_at=datetime.utcnow(),
            ))
            saved += 1
        db.commit()
        print(f"[OK] 已寫入 {saved} 筆新報價快照。")
        return saved
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="TechPrice HK 定期價格同步程式")
    parser.add_argument("--dry-run", action="store_true", help="只預覽唔寫入資料庫")
    parser.add_argument("--csv", default=os.getenv("PRICE_FEED_CSV", ""), help="本地 CSV Feed 路徑")
    parser.add_argument("--json-url", default=os.getenv("AFFILIATE_JSON_URL", ""), help="聯盟 JSON Feed URL")
    args = parser.parse_args()

    all_records = []
    all_records.extend(fetch_from_affiliate_json(args.json_url))
    all_records.extend(fetch_from_taobao_api())
    all_records.extend(fetch_from_csv_feed(args.csv))

    save_snapshots(all_records, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
