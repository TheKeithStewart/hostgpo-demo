"use client";

import { useProducts } from "./hooks/useProducts";
import { SearchBar } from "./components/SearchBar";
import { FilterBar } from "./components/FilterBar";
import { ProductCard } from "./components/ProductCard";

function SkeletonCard() {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden animate-pulse">
      <div className="h-48 bg-gray-200" />
      <div className="p-4 flex flex-col gap-3">
        <div className="h-3 bg-gray-200 rounded w-1/3" />
        <div className="h-4 bg-gray-200 rounded w-3/4" />
        <div className="h-3 bg-gray-200 rounded w-full" />
        <div className="h-3 bg-gray-200 rounded w-2/3" />
        <div className="flex gap-2 pt-2">
          <div className="h-5 bg-gray-200 rounded-full w-20" />
          <div className="h-5 bg-gray-200 rounded-full w-16 ml-auto" />
        </div>
      </div>
    </div>
  );
}

export default function Home() {
  const {
    products,
    loading,
    error,
    totalCount,
    categories,
    search,
    setSearch,
    checkoutFilter,
    setCheckoutFilter,
    categoryFilter,
    setCategoryFilter,
    clearFilters,
  } = useProducts();

  const hasActiveFilters = search || checkoutFilter !== "all" || categoryFilter !== "all";

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div>
            <span className="text-xl font-bold text-gray-900">HostGPO</span>
            <span className="ml-2 text-sm text-gray-500">Unified Product Catalog</span>
          </div>
          {!loading && (
            <span className="text-sm text-gray-400">
              {totalCount} products · 3 vendors
            </span>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col gap-6">
        {/* Search */}
        <SearchBar value={search} onChange={setSearch} />

        {/* Filters */}
        {!loading && !error && (
          <FilterBar
            checkoutFilter={checkoutFilter}
            onCheckoutChange={setCheckoutFilter}
            categoryFilter={categoryFilter}
            onCategoryChange={setCategoryFilter}
            categories={categories}
            resultCount={products.length}
            totalCount={totalCount}
          />
        )}

        {/* Error state */}
        {error && (
          <div className="text-center py-16">
            <p className="text-gray-500 text-sm">
              Could not load products.{" "}
              <span className="font-mono text-xs text-red-500">{error}</span>
            </p>
          </div>
        )}

        {/* Loading state */}
        {loading && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
            {Array.from({ length: 12 }).map((_, i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
        )}

        {/* Product grid */}
        {!loading && !error && products.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
            {products.map((product) => (
              <ProductCard key={product.product_id} product={product} />
            ))}
          </div>
        )}

        {/* Empty state */}
        {!loading && !error && products.length === 0 && (
          <div className="text-center py-20">
            <p className="text-gray-400 text-lg mb-2">No products match your filters</p>
            {hasActiveFilters && (
              <button
                onClick={clearFilters}
                className="text-sm text-blue-600 hover:underline"
              >
                Clear all filters
              </button>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
