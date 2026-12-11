#!/usr/bin/env python3
"""依 JAN 條碼為購物帳本抓「候選圖」，在你自己的電腦上執行。

用法：
    pip install playwright && playwright install chromium
    python3 tools/fetch-product-images.py            # 抓全部待補且有 JAN 的商品
    python3 tools/fetch-product-images.py p09-08     # 只抓指定商品

輸出（不會動 products.json 與既有圖片）：
    shopping/images/candidates/<id>.jpg
    shopping/data/image-candidates.json   # 來源網址、頁面標題，供人工比對

人工確認圖片和商品相符後，才把圖移到 shopping/images/products/，
並更新 products.json 的 image / image_status 與 image-manifest.json。
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent / "shopping"
PRODUCTS = ROOT / "data" / "products.json"
OUT_DIR = ROOT / "images" / "candidates"
OUT_JSON = ROOT / "data" / "image-candidates.json"

# 頁面網址含 JAN 的零售商頁，依序嘗試；{jan} 為 13 位條碼
SOURCES = [
    "https://www.e-fujiyakuhin.jp/smp/item/{jan}.html",
    "https://netshop.create-sd.co.jp/shop/g/g{jan}/",
    "https://sundrug-online.com/en/products/{jan}",
]
JAN_RE = re.compile(r"^(45|49)\d{11}$")  # 日本 JAN；UNIQLO 的 2000 開頭是店內碼，不適用


def og_image(page):
    return page.evaluate(
        """() => {
            const m = document.querySelector('meta[property="og:image"]');
            return m ? m.content : null;
        }"""
    )


def main():
    only = set(sys.argv[1:])
    products = json.loads(PRODUCTS.read_text(encoding="utf-8"))
    todo = [
        p for p in products
        if p.get("image") is None
        and (not only or p["id"] in only)
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results, skipped = [], []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(locale="ja-JP")
        page = ctx.new_page()
        for p in todo:
            jan = str(p.get("code") or "")
            if not JAN_RE.match(jan):
                skipped.append({"id": p["id"], "name": p["name"], "reason": "無 JAN，需手動或用品名找"})
                continue
            hit = None
            for tpl in SOURCES:
                url = tpl.format(jan=jan)
                try:
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    if not resp or resp.status != 200:
                        continue
                    img = og_image(page)
                    if not img or img.startswith("data:"):
                        continue
                    body = ctx.request.get(img, timeout=20000)
                    if not body.ok:
                        continue
                    ext = ".png" if "png" in body.headers.get("content-type", "") else ".jpg"
                    path = OUT_DIR / f"{p['id']}{ext}"
                    path.write_bytes(body.body())
                    hit = {
                        "id": p["id"], "name": p["name"], "jan": jan,
                        "file": str(path.relative_to(ROOT)),
                        "source_page": url, "image_url": img, "page_title": page.title(),
                    }
                    break
                except Exception as e:  # 單一來源失敗就換下一個
                    print(f"  {p['id']} {url} 失敗：{e}")
            if hit:
                results.append(hit)
                print(f"OK   {p['id']} {p['name']}")
            else:
                skipped.append({"id": p["id"], "name": p["name"], "reason": "三個來源都沒找到圖"})
                print(f"MISS {p['id']} {p['name']}")
        browser.close()

    OUT_JSON.write_text(
        json.dumps({"candidates": results, "unresolved": skipped}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n候選 {len(results)} 張、未找到 {len(skipped)} 項 → {OUT_JSON}")


if __name__ == "__main__":
    main()
