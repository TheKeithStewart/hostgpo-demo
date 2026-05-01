"use client";

import { useState } from "react";
import type { Product } from "../types/product";
import { CouponModal } from "./CouponModal";

function generateDemoCode(brand: string): string {
  const prefix = brand.replace(/\s+/g, "").toUpperCase().slice(0, 5);
  const num = Array.from(brand).reduce((acc, c) => acc + c.charCodeAt(0), 0) % 9000 + 1000;
  return `HGPO-${prefix}-${num}`;
}

const CHECKOUT_BADGE: Record<string, { label: string; badgeClasses: string; linkClasses: string }> = {
  shop_now: { label: "Shop Now",      badgeClasses: "bg-emerald-100 text-emerald-800", linkClasses: "text-emerald-700 hover:text-emerald-900" },
  code:     { label: "Request Code",  badgeClasses: "bg-orange-100 text-orange-800",   linkClasses: "text-orange-700 hover:text-orange-900" },
  account:  { label: "Create Account",badgeClasses: "bg-red-100 text-red-800",         linkClasses: "text-red-700 hover:text-red-900" },
  form:     { label: "Submit Order",  badgeClasses: "bg-purple-100 text-purple-800",   linkClasses: "text-purple-700 hover:text-purple-900" },
};

const SOURCE_LABEL: Record<string, string> = {
  shopify: "HostGPO Portal",
  scrape: "Web Catalog",
  affiliate_feed: "Affiliate",
  curated: "Curated",
};

function VendorInitial({ brand }: { brand: string }) {
  const initial = brand.charAt(0).toUpperCase();
  const colors = [
    "bg-slate-200 text-slate-700",
    "bg-blue-100 text-blue-700",
    "bg-violet-100 text-violet-700",
    "bg-amber-100 text-amber-700",
    "bg-rose-100 text-rose-700",
  ];
  const colorClass = colors[brand.charCodeAt(0) % colors.length];
  return (
    <div className={`w-full h-full flex items-center justify-center text-3xl font-semibold ${colorClass}`}>
      {initial}
    </div>
  );
}

export function ProductCard({ product }: { product: Product }) {
  const [imgError, setImgError] = useState(false);
  const [showCoupon, setShowCoupon] = useState(false);
  const badge = CHECKOUT_BADGE[product.checkout_type] ?? CHECKOUT_BADGE.code;
  const sourceLabel = SOURCE_LABEL[product.source_type] ?? product.source_type;

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden flex flex-col hover:shadow-md transition-shadow duration-200">
      {/* Image */}
      <div className="h-48 bg-gray-50 overflow-hidden flex-shrink-0">
        {product.image_url && !imgError ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={product.image_url}
            alt={product.product_name}
            className="w-full h-full object-cover"
            onError={() => setImgError(true)}
          />
        ) : (
          <VendorInitial brand={product.brand} />
        )}
      </div>

      {/* Body */}
      <div className="p-4 flex flex-col gap-2 flex-1">
        {/* Brand + Source */}
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-medium text-gray-500 uppercase tracking-wide truncate">
            {product.brand}
          </span>
          <span className="text-xs text-gray-400 whitespace-nowrap">{sourceLabel}</span>
        </div>

        {/* Product name */}
        <h3 className="text-sm font-semibold text-gray-900 leading-snug line-clamp-2">
          {product.product_name}
        </h3>

        {/* Description */}
        {product.description && (
          <p className="text-xs text-gray-500 line-clamp-2 leading-relaxed">
            {product.description}
          </p>
        )}

        {/* Price + Discount */}
        <div className="flex items-center gap-2 mt-auto pt-2">
          <span className="text-sm font-semibold text-gray-900">{product.price_display}</span>
          {product.discount_label && (
            <span className="text-xs font-medium bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
              {product.discount_label}
            </span>
          )}
        </div>

        {/* Checkout badge + CTA */}
        <div className="flex items-center justify-between gap-2 pt-1 border-t border-gray-50">
          <span className={`text-xs font-medium px-2 py-1 rounded-full ${badge.badgeClasses}`}>
            {badge.label}
          </span>
          {product.checkout_type === "code" ? (
            <button
              onClick={() => setShowCoupon(true)}
              className={`text-xs font-medium hover:underline whitespace-nowrap ${badge.linkClasses}`}
            >
              {product.checkout_label} →
            </button>
          ) : (
            <a
              href={product.deep_link}
              target="_blank"
              rel="noopener noreferrer"
              className={`text-xs font-medium hover:underline whitespace-nowrap ${badge.linkClasses}`}
            >
              {product.checkout_label} →
            </a>
          )}
        </div>
      </div>

      {showCoupon && (
        <CouponModal
          couponCode={generateDemoCode(product.brand)}
          vendorName={product.brand}
          productName={product.product_name}
          deepLink={product.deep_link}
          onClose={() => setShowCoupon(false)}
        />
      )}
    </div>
  );
}
