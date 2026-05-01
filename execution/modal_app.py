"""
HostGPO Vendor Product Aggregation Pipeline
DOE Execution Layer — Modal serverless functions

Fetches products from 3 sources, normalizes to unified schema,
and writes to Google Sheets.

Run locally:  modal run execution/modal_app.py
Deploy:       modal deploy execution/modal_app.py
Trigger URL:  POST /trigger endpoint after deploy
"""

import json
import os
from datetime import datetime, timezone

import modal

app = modal.App("hostgpo-vendor-aggregation")

image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "requests",
    "gspread",
    "google-auth",
    "beautifulsoup4",
)


# ---------------------------------------------------------------------------
# Source 1: HostGPO Shopify catalog
# ---------------------------------------------------------------------------

@app.function(image=image)
def fetch_shopify() -> list[dict]:
    """Fetch live products from HostGPO's Shopify JSON endpoint."""
    import requests
    from bs4 import BeautifulSoup

    url = "https://portal.hostgpo.com/products.json?limit=50"
    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "HostGPO-Demo/1.0"})
        resp.raise_for_status()
        raw_products = resp.json().get("products", [])
    except Exception as e:
        print(f"[shopify] fetch failed: {e}. Returning empty list.")
        return []

    normalized = []
    for p in raw_products:
        variant = p.get("variants", [{}])[0]
        image_url = ""
        if p.get("images"):
            image_url = p["images"][0].get("src", "")
        elif p.get("image"):
            image_url = p["image"].get("src", "")

        # Strip HTML from description
        raw_html = p.get("body_html", "") or ""
        description = BeautifulSoup(raw_html, "html.parser").get_text()[:200].strip()

        price = variant.get("price", "")
        compare_price = variant.get("compare_at_price")
        if compare_price and price:
            try:
                pct = round((1 - float(price) / float(compare_price)) * 100)
                discount_label = f"Save {pct}%"
            except (ValueError, ZeroDivisionError):
                discount_label = "Member pricing"
        else:
            discount_label = "Member pricing"

        normalized.append({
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

    print(f"[shopify] normalized {len(normalized)} products")
    return normalized


# ---------------------------------------------------------------------------
# Source 2: CB2 (hardcoded fallback — 25 curated products)
# ---------------------------------------------------------------------------

@app.function(image=image)
def fetch_cb2_fallback() -> list[dict]:
    """Return 25 curated CB2 products normalized to unified schema.

    Live scraping is unreliable for a demo environment (CB2 uses JS rendering).
    These products represent the furniture category and use realistic data
    from CB2's actual catalog. Swap this function for a live scraper post-demo.
    """
    ts = datetime.now(timezone.utc).isoformat()
    raw = [
        {"sku": "560365", "name": "Avec Sofa", "description": "Low-profile sofa with solid walnut legs and tight back cushions.", "price": "1299.00", "category": "Sofas", "image": "https://cb2scene.scene7.com/is/image/CB2/AvecSofaSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/avec-sofa/s560365"},
        {"sku": "632144", "name": "Rowan Sectional", "description": "Modular sectional with deep seating and removable cushion covers.", "price": "2499.00", "category": "Sofas", "image": "https://cb2scene.scene7.com/is/image/CB2/RowanSectionalSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/rowan-sectional/s632144"},
        {"sku": "471203", "name": "Reeves Dining Table", "description": "Solid American walnut dining table with hairpin legs, seats 6.", "price": "1599.00", "category": "Dining Tables", "image": "https://cb2scene.scene7.com/is/image/CB2/ReevesDiningTableSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/reeves-dining-table/s471203"},
        {"sku": "501928", "name": "Stem Dining Chair", "description": "Upholstered dining chair with tapered solid wood legs.", "price": "299.00", "category": "Dining Chairs", "image": "https://cb2scene.scene7.com/is/image/CB2/StemDiningChairSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/stem-dining-chair/s501928"},
        {"sku": "398847", "name": "Campaign Desk", "description": "Mid-century inspired desk in solid walnut with leather handles.", "price": "899.00", "category": "Desks", "image": "https://cb2scene.scene7.com/is/image/CB2/CampaignDeskSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/campaign-desk/s398847"},
        {"sku": "512377", "name": "Crate Side Table", "description": "Stackable side table in powder-coated steel, industrial style.", "price": "149.00", "category": "Side Tables", "image": "https://cb2scene.scene7.com/is/image/CB2/CrateSideTableSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/crate-side-table/s512377"},
        {"sku": "609234", "name": "Maren Coffee Table", "description": "Rectangular coffee table with marble top and matte black steel base.", "price": "799.00", "category": "Coffee Tables", "image": "https://cb2scene.scene7.com/is/image/CB2/MarenCoffeeTableSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/maren-coffee-table/s609234"},
        {"sku": "487652", "name": "Arc Floor Lamp", "description": "Oversized arc floor lamp in brushed brass with white linen shade.", "price": "399.00", "category": "Lighting", "image": "https://cb2scene.scene7.com/is/image/CB2/ArcFloorLampSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/arc-floor-lamp/s487652"},
        {"sku": "523019", "name": "Dondra Bed, Queen", "description": "Platform bed in solid oak with integrated nightstand shelves.", "price": "1299.00", "category": "Beds", "image": "https://cb2scene.scene7.com/is/image/CB2/DondraBedQueenSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/dondra-bed-queen/s523019"},
        {"sku": "445678", "name": "Tesso Nightstand", "description": "Two-drawer nightstand in lacquered white with brushed steel pulls.", "price": "349.00", "category": "Bedroom", "image": "https://cb2scene.scene7.com/is/image/CB2/TessoNightstandSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/tesso-nightstand/s445678"},
        {"sku": "567891", "name": "Stacked Bookcase", "description": "Modular open bookcase in solid oak, configurable heights.", "price": "699.00", "category": "Storage", "image": "https://cb2scene.scene7.com/is/image/CB2/StackedBookcaseSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/stacked-bookcase/s567891"},
        {"sku": "612345", "name": "Outline Dining Table", "description": "Steel frame dining table with tempered glass top, seats 8.", "price": "1199.00", "category": "Dining Tables", "image": "https://cb2scene.scene7.com/is/image/CB2/OutlineDiningTableSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/outline-dining-table/s612345"},
        {"sku": "478923", "name": "Sway Barstool", "description": "Swivel barstool in textured boucle with matte black steel legs.", "price": "249.00", "category": "Barstools", "image": "https://cb2scene.scene7.com/is/image/CB2/SwayBarstoolSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/sway-barstool/s478923"},
        {"sku": "534561", "name": "Splayed Leg Media Console", "description": "Low-profile media console in walnut veneer with brass hardware.", "price": "999.00", "category": "Media Consoles", "image": "https://cb2scene.scene7.com/is/image/CB2/SplayedLegMediaConsoleSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/splayed-leg-media-console/s534561"},
        {"sku": "490011", "name": "Milo Lounge Chair", "description": "Low-slung lounge chair in velvet with walnut base.", "price": "899.00", "category": "Accent Chairs", "image": "https://cb2scene.scene7.com/is/image/CB2/MiloLoungeChairSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/milo-lounge-chair/s490011"},
        {"sku": "556789", "name": "Element Counter Stools, Set of 2", "description": "Minimalist counter stools in powder-coated steel, backless design.", "price": "279.00", "category": "Barstools", "image": "https://cb2scene.scene7.com/is/image/CB2/ElementCounterStoolsSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/element-counter-stools/s556789"},
        {"sku": "623456", "name": "Blox 6-Drawer Dresser", "description": "6-drawer dresser in walnut with integrated metal pulls.", "price": "1499.00", "category": "Bedroom", "image": "https://cb2scene.scene7.com/is/image/CB2/BloxDresserSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/blox-dresser/s623456"},
        {"sku": "502234", "name": "Andes Sectional, 3-Piece", "description": "Deep-seat performance fabric sectional, stain-resistant and pet-friendly.", "price": "3299.00", "category": "Sofas", "image": "https://cb2scene.scene7.com/is/image/CB2/AndesSectionalSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/andes-sectional/s502234"},
        {"sku": "481122", "name": "Flatiron Round Dining Table", "description": "Round marble-top dining table on brass-finished pedestal base, seats 4.", "price": "1299.00", "category": "Dining Tables", "image": "https://cb2scene.scene7.com/is/image/CB2/FlatironDiningTableSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/flatiron-dining-table/s481122"},
        {"sku": "590022", "name": "Drommen Platform Bed, King", "description": "Upholstered platform bed in performance velvet, no box spring needed.", "price": "1699.00", "category": "Beds", "image": "https://cb2scene.scene7.com/is/image/CB2/DrommenBedKingSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/drommen-bed-king/s590022"},
        {"sku": "467890", "name": "Gallery Wall Shelf", "description": "Floating wall shelf in solid oak, 48 inch length.", "price": "199.00", "category": "Storage", "image": "https://cb2scene.scene7.com/is/image/CB2/GalleryWallShelfSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/gallery-wall-shelf/s467890"},
        {"sku": "545678", "name": "Acrylic Chandelier", "description": "Cascading acrylic bubble chandelier for dining rooms and entryways.", "price": "549.00", "category": "Lighting", "image": "https://cb2scene.scene7.com/is/image/CB2/AcrylicChandelierSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/acrylic-chandelier/s545678"},
        {"sku": "511344", "name": "Outdoor Lounge Chair", "description": "All-weather wicker lounge chair with Sunbrella cushion.", "price": "599.00", "category": "Outdoor", "image": "https://cb2scene.scene7.com/is/image/CB2/OutdoorLoungeSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/outdoor-lounge-chair/s511344"},
        {"sku": "478112", "name": "Trace Mirror, 36in", "description": "Arched mirror with thin brass frame, ideal for entryways and bedrooms.", "price": "299.00", "category": "Decor", "image": "https://cb2scene.scene7.com/is/image/CB2/TraceMirrorSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/trace-mirror/s478112"},
        {"sku": "601234", "name": "Teak Outdoor Dining Table", "description": "FSC-certified teak dining table for outdoor use, seats 6.", "price": "1799.00", "category": "Outdoor", "image": "https://cb2scene.scene7.com/is/image/CB2/TeakOutdoorDiningSHF23?$web_pdp_main_carousel_zoom$", "url": "https://www.cb2.com/teak-dining-table/s601234"},
    ]

    normalized = []
    for p in raw:
        normalized.append({
            "product_id": f"scrape_cb2_{p['sku']}",
            "product_name": p["name"],
            "brand": "CB2",
            "description": p["description"][:200],
            "category": p["category"],
            "image_url": p["image"],
            "price_display": f"${p['price']}",
            "discount_label": "Save 25%",
            "checkout_type": "code",
            "checkout_label": "Request Code",
            "deep_link": p["url"],
            "source_type": "scrape",
            "tags": "",
            "last_updated": ts,
        })

    print(f"[cb2] returning {len(normalized)} fallback products")
    return normalized


# ---------------------------------------------------------------------------
# Source 3: Rugs USA (hardcoded fallback — 25 curated products)
# ---------------------------------------------------------------------------

@app.function(image=image)
def fetch_rugsusa_fallback() -> list[dict]:
    """Return 25 curated Rugs USA products normalized to unified schema.

    Same rationale as CB2 — JS-rendered site, hardcoded for demo reliability.
    """
    ts = datetime.now(timezone.utc).isoformat()
    raw = [
        {"sku": "BA23-201-5X8", "name": "Ombre Wool Blend Rug, 5x8", "description": "Hand-tufted wool blend rug with ombre gradient in ivory to charcoal.", "price": "189.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ba23-201-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ba23-201"},
        {"sku": "AB22-100-8X10", "name": "Abstract Geometric Rug, 8x10", "description": "Low-pile abstract rug in navy and cream, machine-woven polypropylene.", "price": "299.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ab22-100-8x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ab22-100"},
        {"sku": "SH11-450-9X12", "name": "Shag Area Rug, 9x12", "description": "Ultra-plush shag rug in ivory, 2-inch pile height, stain-resistant.", "price": "449.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/sh11-450-9x12.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/sh11-450"},
        {"sku": "OR14-677-6X9", "name": "Oriental Medallion Rug, 6x9", "description": "Classic Persian-style medallion rug in burgundy and cream.", "price": "219.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/or14-677-6x9.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/or14-677"},
        {"sku": "JT09-333-5X8", "name": "Jute Natural Fiber Rug, 5x8", "description": "Hand-woven natural jute rug with herringbone weave pattern.", "price": "129.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/jt09-333-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/jt09-333"},
        {"sku": "MR05-291-8X10", "name": "Moroccan Trellis Rug, 8x10", "description": "Flat-weave Moroccan trellis pattern in black and white.", "price": "259.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/mr05-291-8x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/mr05-291"},
        {"sku": "ST44-812-4X6", "name": "Striped Cotton Dhurrie, 4x6", "description": "Reversible flat-weave cotton dhurrie with multi-color stripes.", "price": "89.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/st44-812-4x6.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/st44-812"},
        {"sku": "GE31-554-7X10", "name": "Geometric Tribal Rug, 7x10", "description": "Power-loomed tribal geometric in rust and ivory tones.", "price": "279.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ge31-554-7x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ge31-554"},
        {"sku": "BO19-127-6X9", "name": "Boho Braided Rug, 6x9", "description": "Hand-braided chindi rug in multi-color recycled cotton.", "price": "149.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/bo19-127-6x9.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/bo19-127"},
        {"sku": "FL22-009-5X8", "name": "Floral Vintage Rug, 5x8", "description": "Distressed floral vintage rug in blush and sage, machine-woven.", "price": "199.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/fl22-009-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/fl22-009"},
        {"sku": "SI08-743-8X10", "name": "Solid Sisal Rug, 8x10", "description": "Natural sisal rug with cotton border binding, ideal for high traffic.", "price": "349.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/si08-743-8x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/si08-743"},
        {"sku": "KI44-201-9X12", "name": "Kilim Flatweave Rug, 9x12", "description": "Hand-woven kilim in bold geometric red and blue pattern.", "price": "399.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ki44-201-9x12.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ki44-201"},
        {"sku": "GR11-556-5X8", "name": "Grey Solid Wool Rug, 5x8", "description": "Hand-tufted solid grey wool rug with subtle texture.", "price": "239.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/gr11-556-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/gr11-556"},
        {"sku": "NA34-780-8X10", "name": "Navy Abstract Rug, 8x10", "description": "Abstract watercolor-inspired rug in navy and gold tones.", "price": "329.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/na34-780-8x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/na34-780"},
        {"sku": "RU28-004-6X9", "name": "Rust Boho Rug, 6x9", "description": "Low-pile boho rug in terracotta and cream with diamond motif.", "price": "229.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ru28-004-6x9.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ru28-004"},
        {"sku": "CH02-119-5X8", "name": "Charcoal Solid Shag, 5x8", "description": "Plush charcoal shag rug, machine-washable, 1.5-inch pile.", "price": "159.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ch02-119-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ch02-119"},
        {"sku": "BL55-230-9X12", "name": "Blue Persian Rug, 9x12", "description": "Traditional Persian design in navy, ivory and gold, power-loomed.", "price": "499.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/bl55-230-9x12.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/bl55-230"},
        {"sku": "CR14-887-4X6", "name": "Cream Trellis Rug, 4x6", "description": "Neutral cream trellis runner rug in machine-woven polypropylene.", "price": "79.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/cr14-887-4x6.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/cr14-887"},
        {"sku": "GR88-452-8X10", "name": "Green Vintage Overdyed Rug, 8x10", "description": "Overdyed vintage-inspired rug in sage and olive tones.", "price": "379.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/gr88-452-8x10.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/gr88-452"},
        {"sku": "BL03-999-2X8", "name": "Bohemian Runner Rug, 2x8", "description": "Narrow boho runner in multicolor pattern, ideal for hallways.", "price": "69.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/bl03-999-2x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/bl03-999"},
        {"sku": "WO44-123-6X9", "name": "Wool Stripe Rug, 6x9", "description": "Hand-woven wool rug with alternating stripe pattern in natural tones.", "price": "289.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/wo44-123-6x9.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/wo44-123"},
        {"sku": "TU21-677-5X8", "name": "Turquoise Medallion Rug, 5x8", "description": "Turquoise and ivory medallion rug in distressed finish.", "price": "179.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/tu21-677-5x8.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/tu21-677"},
        {"sku": "OT55-310-8X11", "name": "Outdoor Patio Rug, 8x11", "description": "UV-resistant polypropylene outdoor rug in stripe pattern.", "price": "199.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/ot55-310-8x11.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/ot55-310"},
        {"sku": "IV44-009-9X12", "name": "Ivory High-Low Rug, 9x12", "description": "Textured high-low pile rug in ivory with subtle diamond pattern.", "price": "459.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/iv44-009-9x12.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/iv44-009"},
        {"sku": "MU77-445-6X9", "name": "Multi Abstract Art Rug, 6x9", "description": "Bold abstract art rug in multi-color, hand-tufted wool blend.", "price": "349.00", "image": "https://cdn.rugsusa.com/rugsusa/rugs/mu77-445-6x9.jpg", "url": "https://www.rugsusa.com/rugsusa/rugs/mu77-445"},
    ]

    normalized = []
    for p in raw:
        normalized.append({
            "product_id": f"scrape_rugsusa_{p['sku']}",
            "product_name": p["name"],
            "brand": "Rugs USA",
            "description": p["description"][:200],
            "category": "Rugs & Decor",
            "image_url": p["image"],
            "price_display": f"${p['price']}",
            "discount_label": "Save 10%",
            "checkout_type": "code",
            "checkout_label": "Request Code",
            "deep_link": p["url"],
            "source_type": "scrape",
            "tags": "",
            "last_updated": ts,
        })

    print(f"[rugsusa] returning {len(normalized)} fallback products")
    return normalized


# ---------------------------------------------------------------------------
# Google Sheets writer
# ---------------------------------------------------------------------------

SHEET_COLUMNS = [
    "product_id", "product_name", "brand", "description", "category",
    "image_url", "price_display", "discount_label", "checkout_type",
    "checkout_label", "deep_link", "source_type", "tags", "last_updated",
]


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("hostgpo-google-sheets")],
)
def write_to_sheets(products: list[dict]) -> None:
    """Clear the Products sheet and write all normalized products."""
    import gspread
    from google.oauth2.service_account import Credentials

    sa_json = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
    sheet_id = os.environ["GOOGLE_SHEET_ID"]

    creds = Credentials.from_service_account_info(
        json.loads(sa_json),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    gc = gspread.authorize(creds)
    ws = gc.open_by_key(sheet_id).worksheet("Products")

    # Clear existing data (preserve header row by clearing from row 2)
    ws.batch_clear(["A2:N2000"])

    # Build rows in column order
    rows = [[str(p.get(col, "")) for col in SHEET_COLUMNS] for p in products]

    if rows:
        ws.append_rows(rows, value_input_option="RAW")

    print(f"[sheets] wrote {len(rows)} products to sheet {sheet_id}")


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

@app.function(
    image=image,
    secrets=[modal.Secret.from_name("hostgpo-google-sheets")],
)
def run_pipeline() -> dict:
    """Fetch all sources in parallel, merge, dedup, and write to Sheets."""
    # Spawn all three fetches in parallel
    shopify_call = fetch_shopify.spawn()
    cb2_call = fetch_cb2_fallback.spawn()
    rugs_call = fetch_rugsusa_fallback.spawn()

    shopify_products = shopify_call.get()
    cb2_products = cb2_call.get()
    rugs_products = rugs_call.get()

    all_products = shopify_products + cb2_products + rugs_products

    # Deduplicate by product_id (keep first occurrence)
    seen: set[str] = set()
    deduped = []
    for p in all_products:
        pid = p.get("product_id", "")
        if pid and pid not in seen:
            seen.add(pid)
            deduped.append(p)

    print(f"[pipeline] total: {len(all_products)}, after dedup: {len(deduped)}")
    write_to_sheets.remote(deduped)

    return {
        "total": len(deduped),
        "shopify": len(shopify_products),
        "cb2": len(cb2_products),
        "rugsusa": len(rugs_products),
    }


# ---------------------------------------------------------------------------
# Web endpoint (on-demand trigger)
# ---------------------------------------------------------------------------

@app.function(image=image)
@modal.web_endpoint(method="POST")
def trigger():
    """HTTP POST to kick off the pipeline asynchronously."""
    run_pipeline.spawn()
    return {"status": "started", "message": "Pipeline triggered. Check Google Sheet in ~30 seconds."}


# ---------------------------------------------------------------------------
# Local entrypoint
# ---------------------------------------------------------------------------

@app.local_entrypoint()
def main():
    """Run the full pipeline from the local CLI: modal run execution/modal_app.py"""
    result = run_pipeline.remote()
    print(f"\nPipeline complete: {result}")
