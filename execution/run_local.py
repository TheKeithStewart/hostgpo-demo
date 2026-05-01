"""
HostGPO Vendor Product Aggregation — Local Runner
Uses gws CLI for Google Sheets auth (no service account required).

Usage:
    python execution/run_local.py

Requirements:
    pip install requests beautifulsoup4
    gws CLI must be authenticated (run `gws auth login` if not)
"""

import json
import re
import subprocess
from datetime import datetime, timezone

import requests

SHEET_ID = "1jj7CTNyPkxf5ZaO85mtfrqIp96tDIiOBSuSyeF2zkVY"
SHEET_TAB = "Products"

SHEET_COLUMNS = [
    "product_id", "product_name", "brand", "description", "category",
    "image_url", "price_display", "discount_label", "checkout_type",
    "checkout_label", "deep_link", "source_type", "tags", "last_updated",
]

def photo_url(seed: str) -> str:
    """Return a stable, seed-based placeholder image from Picsum (real Unsplash-licensed photos)."""
    return f"https://picsum.photos/seed/{seed}/400/300"


def load_image_overrides() -> dict:
    """Read image URLs from the 'Image Collection' tab. Returns {product_name: image_url}."""
    try:
        result = gws(
            params={"spreadsheetId": SHEET_ID, "range": "Image Collection!B2:D100"},
            method_args=["sheets", "spreadsheets", "values", "get"],
        )
        overrides = {}
        for row in result.get("values", []):
            if len(row) >= 3 and row[2].strip():
                overrides[row[0].strip()] = row[2].strip()
        print(f"[images] loaded {len(overrides)} image overrides from sheet")
        return overrides
    except Exception as e:
        print(f"[images] could not load overrides: {e}")
        return {}


# ---------------------------------------------------------------------------
# Source 1: Shopify
# ---------------------------------------------------------------------------

SHOPIFY_LOCAL_FILE = "execution/shopify_products.json"


def strip_html(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html).strip()


def fetch_shopify() -> list[dict]:
    # Load from local file (downloaded from portal.hostgpo.com/products.json while logged in)
    try:
        with open(SHOPIFY_LOCAL_FILE) as f:
            data = json.load(f)
        raw = data.get("products", data) if isinstance(data, dict) else data
        print(f"[shopify] loaded {len(raw)} products from {SHOPIFY_LOCAL_FILE}")
    except FileNotFoundError:
        print(f"[shopify] {SHOPIFY_LOCAL_FILE} not found, trying live endpoint")
        try:
            resp = requests.get(
                "https://portal.hostgpo.com/products.json?limit=50",
                timeout=15,
                headers={"User-Agent": "HostGPO-Demo/1.0"},
            )
            resp.raise_for_status()
            raw = resp.json().get("products", [])
        except Exception as e:
            print(f"[shopify] fetch failed: {e}. Skipping.")
            return []

    out = []
    for p in raw:
        variant = p.get("variants", [{}])[0]
        image_url = ""
        if p.get("images"):
            image_url = p["images"][0].get("src", "")
        elif p.get("image"):
            image_url = p["image"].get("src", "")

        raw_html = p.get("body_html", "") or ""
        description = strip_html(raw_html)[:200].strip()

        price = variant.get("price", "")
        compare = variant.get("compare_at_price")
        if compare and price:
            try:
                pct = round((1 - float(price) / float(compare)) * 100)
                discount_label = f"Save {pct}%"
            except (ValueError, ZeroDivisionError):
                discount_label = "Member pricing"
        else:
            discount_label = "Member pricing"

        out.append({
            "product_id": f"shopify_hostgpo_{p['id']}",
            "product_name": p.get("title", ""),
            "brand": p.get("vendor", "HostGPO Partner"),
            "description": description,
            "category": p.get("product_type", "Uncategorized") or "Uncategorized",
            "image_url": image_url,
            "price_display": f"${price}" if price else "See product page",
            "discount_label": discount_label,
            "checkout_type": "shop_now",
            "checkout_label": "Shop Now",
            "deep_link": f"https://portal.hostgpo.com/products/{p.get('handle', '')}",
            "source_type": "shopify",
            "tags": ", ".join(p.get("tags", [])) if isinstance(p.get("tags"), list) else p.get("tags", ""),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        })

    print(f"[shopify] {len(out)} products")
    return out


# ---------------------------------------------------------------------------
# Source 2: CB2 fallback (25 curated products)
# ---------------------------------------------------------------------------

def fetch_cb2_fallback(image_overrides: dict = None) -> list[dict]:
    ts = datetime.now(timezone.utc).isoformat()
    if image_overrides is None:
        image_overrides = {}
    raw = [
        # Products confirmed working (images collected)
        {"sku": "440725", "name": "Aqua Virgo 72\" Walnut Dining Table", "description": "Solid American walnut rectangular dining table with hairpin legs, seats 6.", "price": "1599.00", "category": "Dining Tables", "url": "https://www.cb2.com/aqua-virgo-72-rectangular-walnut-wood-dining-table/s440725"},
        {"sku": "436214", "name": "Mane White Marble Arc Floor Lamp", "description": "Oversized arc floor lamp with white marble base, brass stem, and linen shade.", "price": "449.00", "category": "Lighting", "url": "https://www.cb2.com/mane-white-marble-arc-floor-lamp-with-linen-shade/s436214"},
        {"sku": "486286", "name": "Ventura White Oak Tall Bookcase", "description": "Open white oak bookcase by Lawson-Fenning with adjustable shelves.", "price": "799.00", "category": "Storage", "url": "https://www.cb2.com/ventura-white-oak-tall-bookcase-by-lawson-fenning/s486286"},
        {"sku": "443210", "name": "Segur Black Boucle Counter Stool", "description": "Textured boucle counter stool with matte black steel base, armless design.", "price": "249.00", "category": "Barstools", "url": "https://www.cb2.com/segur-black-boucle-counter-stool/s443210"},
        {"sku": "315476", "name": "Audre Brass Arched Wall Mirror 25x40", "description": "Unlacquered brass arched wall mirror, ideal for entryways and bedrooms.", "price": "349.00", "category": "Decor", "url": "https://www.cb2.com/audre-unlacquered-brass-arched-wall-mirror-25x40/s315476"},
        # New verified product URLs from search
        {"sku": "592866", "name": "Curvo 96.5\" White Performance Fabric Sofa", "description": "Deep-seat sofa in white performance fabric by goop, brushed steel legs.", "price": "2199.00", "category": "Sofas", "url": "https://www.cb2.com/curvo-96.5-white-performance-fabric-sofa-by-goop/s592866"},
        {"sku": "f33603", "name": "Arly Black All-Weather Rattan Dining Chair", "description": "All-weather rattan dining chair in black, indoor-outdoor use.", "price": "249.00", "category": "Dining Chairs", "url": "https://www.cb2.com/arly-black-all-weather-rattan-dining-chair/f33603"},
        {"sku": "637433", "name": "Canyon 51\" Oak Wood Storage Desk", "description": "Solid oak storage desk with drawers and open shelving, 51 inches wide.", "price": "999.00", "category": "Desks", "url": "https://www.cb2.com/canyon-51-oak-wood-storage-desk/s637433"},
        {"sku": "653021", "name": "Isla Dark Wood Upholstered Queen Platform Bed", "description": "Extended queen platform bed combining dark wood frame with warm white upholstered headboard.", "price": "1799.00", "category": "Beds", "url": "https://www.cb2.com/isla-dark-wood-and-warm-white-upholstered-extended-queen-platform-bed/s653021"},
        {"sku": "604188", "name": "Noelie Rattan Lounge Chair", "description": "Natural rattan lounge chair with white cushion, indoor-outdoor.", "price": "499.00", "category": "Accent Chairs", "url": "https://www.cb2.com/noelie-rattan-lounge-chair-with-white-cushion/s604188"},
        {"sku": "271272", "name": "Acapulco Black Outdoor Chair", "description": "Iconic egg-shaped outdoor patio chair in black powder-coated steel with woven seat.", "price": "299.00", "category": "Outdoor", "url": "https://www.cb2.com/acapulco-black-outdoor-chair/s271272"},
    ]
    out = [
        {
            "product_id": f"scrape_cb2_{p['sku']}",
            "product_name": p["name"],
            "brand": "CB2",
            "description": p["description"][:200],
            "category": p["category"],
            "image_url": image_overrides.get(p["name"]) or photo_url(f"cb2-{p['sku']}"),
            "price_display": f"${p['price']}",
            "discount_label": "Save 25%",
            "checkout_type": "code",
            "checkout_label": "Request Code",
            "deep_link": p["url"],
            "source_type": "scrape",
            "tags": "",
            "last_updated": ts,
        }
        for i, p in enumerate(raw)
    ]
    print(f"[cb2] {len(out)} products")
    return out


# ---------------------------------------------------------------------------
# Source 3: Rugs USA fallback (25 curated products)
# ---------------------------------------------------------------------------

def fetch_rugsusa_fallback(image_overrides: dict = None) -> list[dict]:
    ts = datetime.now(timezone.utc).isoformat()
    if image_overrides is None:
        image_overrides = {}
    raw = [
        {"sku": "arrel-speckled-woolblend-rug-verdant-green", "name": "Arrel Speckled Wool Blend Rug, Verdant Green", "description": "Speckled wool blend rug in verdant green with organic texture.", "price": "189.00", "url": "https://www.rugsusa.com/products/arrel-speckled-woolblend-rug-verdant-green"},
        {"sku": "tani-vintage-blocks-rug-navy", "name": "Tani Vintage Blocks Rug, Navy", "description": "Vintage-inspired block pattern rug in navy tones.", "price": "299.00", "url": "https://www.rugsusa.com/products/tani-vintage-blocks-rug-navy"},
        {"sku": "ellie-traverse-shag-rug-ivory", "name": "Ellie Traverse Shag Rug, Ivory", "description": "Ultra-plush traverse shag rug in ivory, soft and stain-resistant.", "price": "449.00", "url": "https://www.rugsusa.com/products/ellie-traverse-shag-rug-ivory"},
        {"sku": "fading-herati-medallion-rug-beige", "name": "Fading Herati Medallion Rug, Beige", "description": "Persian-style fading herati medallion in warm beige tones.", "price": "219.00", "url": "https://www.rugsusa.com/products/fading-herati-medallion-rug-beige"},
        {"sku": "handspun-jute-rug-natural", "name": "Handspun Jute Rug, Natural", "description": "100% natural handspun jute rug with organic texture, eco-friendly.", "price": "129.00", "url": "https://www.rugsusa.com/products/handspun-jute-rug-natural"},
        {"sku": "moroccan-diamond-pinstripes-tassel-rug-off-white", "name": "Moroccan Diamond Pinstripes Tassel Rug", "description": "Flat-weave Moroccan diamond pattern in off-white with tassel fringe.", "price": "259.00", "url": "https://www.rugsusa.com/products/moroccan-diamond-pinstripes-tassel-rug-off-white"},
        {"sku": "southwestern-abstract-fringed-rug-multicolor", "name": "Southwestern Abstract Fringed Rug", "description": "Power-loomed southwestern abstract rug in multicolor with fringe.", "price": "279.00", "url": "https://www.rugsusa.com/products/southwestern-abstract-fringed-rug-multicolor"},
        {"sku": "miller-fading-floral-rug-ivory", "name": "Miller Fading Floral Rug, Ivory", "description": "Distressed fading floral rug in ivory with vintage character.", "price": "199.00", "url": "https://www.rugsusa.com/products/miller-fading-floral-rug-ivory"},
        {"sku": "jute-braided-rug-natural", "name": "Jute Braided Rug, Natural", "description": "Hand-braided natural jute rug, reversible and durable.", "price": "149.00", "url": "https://www.rugsusa.com/products/jute-braided-rug-natural"},
        {"sku": "iris-textured-abstract-rug-blue", "name": "Iris Textured Abstract Rug, Blue", "description": "Textured abstract rug in blue tones with dimensional pile.", "price": "329.00", "url": "https://www.rugsusa.com/products/iris-textured-abstract-rug-blue"},
        {"sku": "faded-abstract-washable-rug-blue-grey", "name": "Faded Abstract Washable Rug, Blue-Grey", "description": "Washable abstract rug in faded blue-grey, spill-proof and easy-clean.", "price": "249.00", "url": "https://www.rugsusa.com/products/faded-abstract-washable-rug-blue-grey"},
        {"sku": "skye-modern-highlow-rug-ivory", "name": "Skye Modern High-Low Rug, Ivory", "description": "Modern high-low textured rug in ivory with subtle geometric relief.", "price": "459.00", "url": "https://www.rugsusa.com/products/skye-modern-highlow-rug-ivory"},
    ]
    out = [
        {
            "product_id": f"scrape_rugsusa_{p['sku']}",
            "product_name": p["name"],
            "brand": "Rugs USA",
            "description": p["description"][:200],
            "category": "Rugs & Decor",
            "image_url": image_overrides.get(p["name"]) or photo_url(f"rugsusa-{p['sku'].lower()}"),
            "price_display": f"${p['price']}",
            "discount_label": "Save 10%",
            "checkout_type": "code",
            "checkout_label": "Request Code",
            "deep_link": p["url"],
            "source_type": "scrape",
            "tags": "",
            "last_updated": ts,
        }
        for i, p in enumerate(raw)
    ]
    print(f"[rugsusa] {len(out)} products")
    return out


# ---------------------------------------------------------------------------
# Google Sheets writer via gws CLI
# ---------------------------------------------------------------------------

def gws(params: dict, body=None, method_args: list = []) -> dict:
    """Call gws CLI and return parsed JSON response."""
    cmd = ["gws"] + method_args + ["--params", json.dumps(params)]
    if body is not None:
        cmd += ["--json", json.dumps(body)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"gws error: {result.stderr.strip()}")
    output = result.stdout.strip()
    # gws prepends "Using keyring backend: keyring\n" — strip it
    lines = output.splitlines()
    json_start = next((i for i, l in enumerate(lines) if l.startswith("{")), 0)
    return json.loads("\n".join(lines[json_start:]))


def write_to_sheets(products: list[dict]) -> None:
    # Clear existing data rows (keep header in row 1)
    gws(
        params={"spreadsheetId": SHEET_ID, "range": f"{SHEET_TAB}!A2:N2000"},
        method_args=["sheets", "spreadsheets", "values", "clear"],
    )
    print(f"[sheets] cleared existing rows")

    if not products:
        print("[sheets] no products to write")
        return

    rows = [[str(p.get(col, "")) for col in SHEET_COLUMNS] for p in products]
    end_row = len(rows) + 1

    gws(
        params={
            "spreadsheetId": SHEET_ID,
            "range": f"{SHEET_TAB}!A2:N{end_row}",
            "valueInputOption": "RAW",
        },
        body={"values": rows},
        method_args=["sheets", "spreadsheets", "values", "update"],
    )
    print(f"[sheets] wrote {len(rows)} rows")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=== HostGPO Vendor Product Aggregation ===\n")

    image_overrides = load_image_overrides()
    shopify = fetch_shopify()
    cb2 = fetch_cb2_fallback(image_overrides)
    rugs = fetch_rugsusa_fallback(image_overrides)

    all_products = shopify + cb2 + rugs

    # Deduplicate by product_id
    seen: set[str] = set()
    deduped = []
    for p in all_products:
        pid = p.get("product_id", "")
        if pid and pid not in seen:
            seen.add(pid)
            deduped.append(p)

    print(f"\n[pipeline] total: {len(all_products)}, after dedup: {len(deduped)}")
    print(f"  shopify: {len(shopify)}, cb2: {len(cb2)}, rugsusa: {len(rugs)}\n")

    write_to_sheets(deduped)

    print(f"\nDone. {len(deduped)} products written to sheet.")
    print(f"Sheet: https://docs.google.com/spreadsheets/d/{SHEET_ID}")


if __name__ == "__main__":
    main()
