import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";

import CategoryOptions from "../components/common/CategoryOptions";
import MarketplaceProductCard from "../components/product/MarketplaceProductCard";
import { getCategories, getProducts } from "../services/businesses";
import type { Category, Product } from "../types/business";

const PAGE_SIZE = 24;

export default function ProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState(() => ({
    q: searchParams.get("q") ?? "",
    category_id: searchParams.get("category_id") ?? "",
  }));
  const [appliedFilters, setAppliedFilters] = useState(() => ({
    q: searchParams.get("q") ?? "",
    category_id: searchParams.get("category_id") ?? "",
  }));
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [categoryError, setCategoryError] = useState("");

  useEffect(() => {
    const nextFilters = {
      q: searchParams.get("q") ?? "",
      category_id: searchParams.get("category_id") ?? "",
    };
    setFilters((current) =>
      current.q === nextFilters.q &&
      current.category_id === nextFilters.category_id
        ? current
        : nextFilters,
    );
    setAppliedFilters((current) =>
      current.q === nextFilters.q &&
      current.category_id === nextFilters.category_id
        ? current
        : nextFilters,
    );
  }, [searchParams]);

  useEffect(() => {
    const controller = new AbortController();
    getCategories(controller.signal)
      .then(setCategories)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setCategoryError(
            reason instanceof Error ? reason.message : "Could not load categories.",
          );
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    getProducts(appliedFilters, 0, PAGE_SIZE, controller.signal)
      .then(setProducts)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Could not load products.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [appliedFilters]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextFilters = {
      q: filters.q.trim(),
      category_id: filters.category_id,
    };
    const params = new URLSearchParams();
    if (nextFilters.q) params.set("q", nextFilters.q);
    if (nextFilters.category_id) {
      params.set("category_id", nextFilters.category_id);
    }
    setSearchParams(params);
  }

  return (
    <main className="page-shell">
      <section className="search-page-heading">
        <p className="eyebrow">MARKETPLACE</p>
        <h1>Explore products</h1>
        <form className="search-panel" onSubmit={submit}>
          <label className="filter-field">
            <span>Product name</span>
            <input
              type="search"
              placeholder="Search products"
              value={filters.q}
              onChange={(event) => setFilters({ ...filters, q: event.target.value })}
            />
          </label>
          <label className="filter-field">
            <span>Category</span>
            <select
              value={filters.category_id}
              onChange={(event) =>
                setFilters({ ...filters, category_id: event.target.value })
              }
            >
              <option value="">All categories</option>
              <CategoryOptions categories={categories} />
            </select>
          </label>
          <button className="button button-primary search-button" type="submit">
            Search products
          </button>
        </form>
      </section>

      <section className="results-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">FROM VERIFIED BUSINESSES</p>
            <h2>Products</h2>
          </div>
          {!loading && !error && (
            <span className="muted-copy">{products.length} results</span>
          )}
        </div>
        {error && <p className="error-message" role="alert">{error}</p>}
        {categoryError && categoryError !== error && (
          <p className="inline-error" role="status">{categoryError}</p>
        )}
        {loading && <p className="status-message">Finding products…</p>}
        {!loading && !error && products.length === 0 && (
          <div className="empty-state">
            <h3>No matching products yet</h3>
            <p>Try a different product name or category.</p>
          </div>
        )}
        <div className="business-grid">
          {products.map((product) => (
            <MarketplaceProductCard
              categories={categories}
              key={product.id}
              product={product}
            />
          ))}
        </div>
      </section>
    </main>
  );
}
