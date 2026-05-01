export interface Product {
  product_id: string;
  product_name: string;
  brand: string;
  description: string;
  category: string;
  image_url: string;
  price_display: string;
  discount_label: string;
  checkout_type: "shop_now" | "code" | "account" | "form";
  checkout_label: string;
  deep_link: string;
  source_type: "shopify" | "scrape" | "affiliate_feed" | "curated";
  tags: string;
  last_updated: string;
}
