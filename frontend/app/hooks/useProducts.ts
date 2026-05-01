"use client";

import { useState, useEffect, useMemo } from "react";
import Papa from "papaparse";
import type { Product } from "../types/product";

export function useProducts() {
  const [allProducts, setAllProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [checkoutFilter, setCheckoutFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");

  useEffect(() => {
    const csvUrl = process.env.NEXT_PUBLIC_SHEET_CSV_URL;
    if (!csvUrl) {
      setError("NEXT_PUBLIC_SHEET_CSV_URL is not set");
      setLoading(false);
      return;
    }

    fetch(csvUrl)
      .then((res) => {
        if (!res.ok) throw new Error(`Failed to fetch sheet: ${res.status}`);
        return res.text();
      })
      .then((text) => {
        const result = Papa.parse<Product>(text, {
          header: true,
          skipEmptyLines: true,
        });
        setAllProducts(result.data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const categories = useMemo(() => {
    const cats = new Set(allProducts.map((p) => p.category).filter(Boolean));
    return Array.from(cats).sort();
  }, [allProducts]);

  const products = useMemo(() => {
    const q = search.toLowerCase();
    return allProducts.filter((p) => {
      if (q && !`${p.product_name} ${p.brand} ${p.description}`.toLowerCase().includes(q)) {
        return false;
      }
      if (checkoutFilter !== "all" && p.checkout_type !== checkoutFilter) {
        return false;
      }
      if (categoryFilter !== "all" && p.category !== categoryFilter) {
        return false;
      }
      return true;
    });
  }, [allProducts, search, checkoutFilter, categoryFilter]);

  function clearFilters() {
    setSearch("");
    setCheckoutFilter("all");
    setCategoryFilter("all");
  }

  return {
    products,
    loading,
    error,
    totalCount: allProducts.length,
    categories,
    search,
    setSearch,
    checkoutFilter,
    setCheckoutFilter,
    categoryFilter,
    setCategoryFilter,
    clearFilters,
  };
}
