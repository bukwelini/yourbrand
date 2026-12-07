import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import BusinessCard from "../components/business/BusinessCard";
import BusinessSearchForm from "../components/business/BusinessSearchForm";
import HomeCarousel from "../components/home/HomeCarousel";
import { getBusinesses, getCategories } from "../services/businesses";
import type { Business, BusinessFilters, Category } from "../types/business";

const EMPTY_FILTERS: BusinessFilters = {
  q: "",
  category_id: "",
  state: "",
  city: "",
  location: "",
};

export default function HomePage() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [categoryError, setCategoryError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const controller = new AbortController();
    getBusinesses(EMPTY_FILTERS, 0, 9, controller.signal)
      .then(setBusinesses)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Could not load businesses.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    getCategories(controller.signal)
      .then(setCategories)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setCategoryError(reason instanceof Error ? reason.message : "Could not load categories.");
        }
      });
    return () => controller.abort();
  }, []);

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const params = new URLSearchParams();
    if (filters.q.trim()) params.set("q", filters.q.trim());
    if (filters.category_id) params.set("category_id", filters.category_id);
    if (filters.state) params.set("state", filters.state);
    if (filters.city) params.set("city", filters.city);
    if (filters.location.trim()) params.set("location", filters.location.trim());
    navigate(`/search${params.size ? `?${params}` : ""}`);
  }

  const featured = businesses.slice(0, 3);

  return (
    <main>
      <section className="home-hero">
        <div className="home-hero-inner">
          <p className="eyebrow">DISCOVER &amp; CONNECT</p>
          <h1>Find your next local favorite.</h1>
          <p className="hero-copy">
            Discover businesses, services, brands, and places worth exploring,
            wherever you are.
          </p>
          <BusinessSearchForm
            filters={filters}
            categories={categories}
            onChange={setFilters}
            onSubmit={search}
          />
        </div>
      </section>

      <HomeCarousel />

      <section className="content-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">HANDPICKED FOR YOU</p>
            <h2>Featured businesses</h2>
          </div>
          <Link className="text-button" to="/search">
            Explore all <span aria-hidden="true">→</span>
          </Link>
        </div>
        {error && <p className="error-message" role="alert">{error}</p>}
        {categoryError && categoryError !== error && (
          <p className="inline-error" role="status">{categoryError}</p>
        )}
        {loading && <p className="status-message">Finding local favorites…</p>}
        {!loading && !error && featured.length === 0 && (
          <p className="status-message">No approved businesses are listed yet.</p>
        )}
        <div className="business-grid featured-grid">
          {featured.map((business) => (
            <BusinessCard
              key={business.id}
              business={business}
              category={categories.find((item) => item.id === business.category_id)}
              featured
            />
          ))}
        </div>

        <div className="section-heading approved-heading">
          <div>
            <p className="eyebrow">DISCOVER YOUR NEIGHBORHOOD</p>
            <h2>Approved businesses</h2>
          </div>
          <span className="muted-copy">{businesses.length} listed</span>
        </div>
        <div className="business-grid">
          {businesses.slice(3).map((business) => (
            <BusinessCard
              key={business.id}
              business={business}
              category={categories.find((item) => item.id === business.category_id)}
            />
          ))}
        </div>
      </section>
    </main>
  );
}
