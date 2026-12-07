import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import BusinessCard from "../components/business/BusinessCard";
import BusinessSearchForm from "../components/business/BusinessSearchForm";
import MarketplaceProductCard from "../components/product/MarketplaceProductCard";
import { getBusinesses, getCategories, getProducts } from "../services/businesses";
import type {
  Business,
  BusinessFilters,
  Category,
  Product,
} from "../types/business";

const PAGE_SIZE = 12;

function readFilters(params: URLSearchParams): BusinessFilters {
  return {
    q: params.get("q") ?? "",
    category_id: params.get("category_id") ?? "",
    state: params.get("state") ?? "",
    city: params.get("city") ?? "",
    location: params.get("location") ?? "",
  };
}

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState(() => readFilters(searchParams));
  const [categories, setCategories] = useState<Category[]>([]);
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [productsLoading, setProductsLoading] = useState(true);
  const [error, setError] = useState("");
  const [productsError, setProductsError] = useState("");
  const [categoryError, setCategoryError] = useState("");
  const [hasMore, setHasMore] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    getCategories(controller.signal)
      .then(setCategories)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setCategoryError(reason instanceof Error ? reason.message : "Could not load categories.");
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    setFilters(readFilters(searchParams));
    setOffset(0);
  }, [searchParams]);

  useEffect(() => {
    const controller = new AbortController();
    const appliedFilters = readFilters(searchParams);
    setLoading(true);
    setError("");
    if (offset === 0) {
      setBusinesses([]);
      setHasMore(false);
    }
    getBusinesses(appliedFilters, offset, PAGE_SIZE, controller.signal)
      .then((page) => {
        setBusinesses((current) =>
          offset === 0 ? page : [...current, ...page],
        );
        setHasMore(page.length === PAGE_SIZE);
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Could not search businesses.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [searchParams, offset]);

  useEffect(() => {
    const controller = new AbortController();
    setProductsLoading(true);
    setProductsError("");
    getProducts(
      {
        q: searchParams.get("q") ?? "",
        category_id: searchParams.get("category_id") ?? "",
      },
      0,
      PAGE_SIZE,
      controller.signal,
    )
      .then(setProducts)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setProductsError(
            reason instanceof Error
              ? reason.message
              : "Could not search products.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setProductsLoading(false);
      });
    return () => controller.abort();
  }, [searchParams]);

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const params = new URLSearchParams();
    if (filters.q.trim()) params.set("q", filters.q.trim());
    if (filters.category_id) params.set("category_id", filters.category_id);
    if (filters.state) params.set("state", filters.state);
    if (filters.city) params.set("city", filters.city);
    if (filters.location.trim()) params.set("location", filters.location.trim());
    setSearchParams(params);
    setOffset(0);
  }

  const productParams = new URLSearchParams();
  const productQuery = searchParams.get("q") ?? "";
  const productCategoryId = searchParams.get("category_id") ?? "";
  if (productQuery) productParams.set("q", productQuery);
  if (productCategoryId) productParams.set("category_id", productCategoryId);
  const productsUrl = `/products${productParams.size ? `?${productParams}` : ""}`;

  return (
    <main className="page-shell">
      <section className="search-page-heading">
        <p className="eyebrow">FIND YOUR LOCAL FAVORITE</p>
        <h1>Explore businesses and products</h1>
        <BusinessSearchForm
          filters={filters}
          categories={categories}
          onChange={setFilters}
          onSubmit={search}
        />
      </section>
      <section className="results-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">VERIFIED IN YOUR COMMUNITY</p>
            <h2>Search results</h2>
          </div>
          {!loading && <span className="muted-copy">{businesses.length} results</span>}
        </div>
        {error && <p className="error-message" role="alert">{error}</p>}
        {categoryError && categoryError !== error && (
          <p className="inline-error" role="status">{categoryError}</p>
        )}
        {loading && businesses.length === 0 && (
          <p className="status-message">Finding businesses…</p>
        )}
        {!loading && !error && businesses.length === 0 && (
          <div className="empty-state">
            <h3>No matching businesses yet</h3>
            <p>Try a different name, category, or location.</p>
          </div>
        )}
        <div className="business-grid">
          {businesses.map((business) => (
            <BusinessCard
              key={business.id}
              business={business}
              category={categories.find((item) => item.id === business.category_id)}
            />
          ))}
        </div>
        {hasMore && (
          <div className="load-more-wrap">
            <button
              className="button button-outline"
              type="button"
              disabled={loading}
              onClick={() => setOffset((current) => current + PAGE_SIZE)}
            >
              {loading ? "Loading…" : "Load more"}
            </button>
          </div>
        )}
      </section>
      <section className="results-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">MARKETPLACE</p>
            <h2>Matching products</h2>
          </div>
          {!productsLoading && !productsError && (
            <span className="muted-copy">{products.length} results</span>
          )}
          <Link className="text-button" to={productsUrl}>
            Explore products <span aria-hidden="true">→</span>
          </Link>
        </div>
        {productsError && (
          <p className="error-message" role="alert">{productsError}</p>
        )}
        {productsLoading && (
          <p className="status-message">Finding matching products…</p>
        )}
        {!productsLoading && !productsError && products.length === 0 && (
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
