"use client";

const CHECKOUT_OPTIONS = [
  { value: "all",       label: "All Products",   activeClasses: "bg-white text-gray-900 shadow-sm" },
  { value: "shop_now",  label: "Shop Now",        activeClasses: "bg-emerald-600 text-white shadow-sm" },
  { value: "code",      label: "Request Code",    activeClasses: "bg-orange-500 text-white shadow-sm" },
  { value: "account",   label: "Create Account",  activeClasses: "bg-red-500 text-white shadow-sm" },
];

interface FilterBarProps {
  checkoutFilter: string;
  onCheckoutChange: (value: string) => void;
  categoryFilter: string;
  onCategoryChange: (value: string) => void;
  categories: string[];
  resultCount: number;
  totalCount: number;
}

export function FilterBar({
  checkoutFilter,
  onCheckoutChange,
  categoryFilter,
  onCategoryChange,
  categories,
  resultCount,
  totalCount,
}: FilterBarProps) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      {/* Checkout type segmented control */}
      <div className="flex bg-gray-100 rounded-xl p-1 gap-1">
        {CHECKOUT_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onCheckoutChange(opt.value)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-150 whitespace-nowrap ${
              checkoutFilter === opt.value
                ? opt.activeClasses
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Category dropdown */}
      <select
        value={categoryFilter}
        onChange={(e) => onCategoryChange(e.target.value)}
        className="px-3 py-2 rounded-xl border border-gray-200 text-sm text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="all">All Categories</option>
        {categories.map((cat) => (
          <option key={cat} value={cat}>
            {cat}
          </option>
        ))}
      </select>

      {/* Result count */}
      <span className="text-sm text-gray-500 ml-auto">
        {resultCount === totalCount
          ? `${totalCount} products`
          : `${resultCount} of ${totalCount} products`}
      </span>
    </div>
  );
}
