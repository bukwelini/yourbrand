import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { BusinessImage } from "../components/business/BusinessCard";
import { getBusiness, getCategories, trackContactClick, trackProfileView } from "../services/businesses";
import type { Business, Category } from "../types/business";
import { formatBusinessLocation } from "../utils/location";

function phoneHref(phone: string) {
  return `tel:${phone.replace(/[^\d+*#,;]/g, "")}`;
}

export default function BusinessProfilePage() {
  const { businessId: businessIdParam } = useParams();
  const businessId = Number(businessIdParam);
  const [business, setBusiness] = useState<Business | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [categoryError, setCategoryError] = useState("");
  const [trackingError, setTrackingError] = useState("");
  const viewedId = useRef<number | null>(null);

  useEffect(() => {
    if (!Number.isInteger(businessId) || businessId < 1) {
      setError("Business not found.");
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    setError("");
    setTrackingError("");
    getBusiness(businessId, controller.signal)
      .then(setBusiness)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Could not load this profile.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    getCategories(controller.signal)
      .then(setCategories)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setCategoryError(reason instanceof Error ? reason.message : "Could not load category.");
        }
      });

    if (viewedId.current !== businessId) {
      viewedId.current = businessId;
      void trackProfileView(businessId).catch((reason: unknown) => {
        setTrackingError(
          reason instanceof Error ? reason.message : "Profile view could not be recorded.",
        );
      });
    }
    return () => controller.abort();
  }, [businessId]);

  function recordContactClick(
    eventType: "whatsapp" | "phone" | "email" | "website",
  ) {
    void trackContactClick(businessId, eventType).catch(() => {
      setTrackingError("A contact click could not be recorded.");
    });
  }

  if (loading) {
    return <main className="page-shell"><p className="status-message">Loading profile…</p></main>;
  }
  if (error || !business) {
    return (
      <main className="page-shell">
        <p className="error-message" role="alert">{error || "Business not found."}</p>
        <Link className="text-button" to="/search">Back to search</Link>
      </main>
    );
  }

  const category = categories.find((item) => item.id === business.category_id);
  const displayedCategory =
    category ??
    business.categories.find((item) => item.id === business.category_id);

  return (
    <main className="page-shell profile-page">
      <Link className="back-link" to="/search">← Back to businesses</Link>
      {categoryError && <p className="inline-error" role="status">{categoryError}</p>}
      <article className="profile-view">
        <div className="profile-heading">
          <div>
            <p className="eyebrow">{displayedCategory?.name ?? "Local business"}</p>
            <h1>{business.name}</h1>
            <p className="business-location">
              {formatBusinessLocation(business)}
            </p>
          </div>
          <span className="verified-badge">
            <span aria-hidden="true">✓</span> Verified business
          </span>
        </div>

        {business.images.length > 0 ? (
          <div className="profile-gallery">
            {business.images.map((image) => (
              <BusinessImage
                className="profile-image"
                src={image.image_url}
                name={business.name}
                key={image.id}
              />
            ))}
          </div>
        ) : (
          <BusinessImage className="profile-cover" name={business.name} />
        )}

        {business.description && (
          <section className="profile-section">
            <h2>About</h2>
            <p>{business.description}</p>
          </section>
        )}

        <div className="profile-columns">
          <section className="profile-section">
            <h2>Services</h2>
            {business.services.length ? (
              <ul className="service-list">
                {business.services.map((service) => (
                  <li key={service.id}>
                    <strong>{service.name}</strong>
                    {service.description && <p>{service.description}</p>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted-copy">No services listed.</p>
            )}
          </section>

          <section className="profile-section">
            <h2>Contact</h2>
            {business.address && <p>{business.address}</p>}
            {business.contacts.map((contact) => (
              <div className="contact-entry" key={contact.id}>
                {contact.phone && (
                  <p>
                    <a href={phoneHref(contact.phone)} onClick={() => recordContactClick("phone")}>
                      {contact.phone}
                    </a>
                  </p>
                )}
                {contact.whatsapp && contact.whatsapp.replace(/\D/g, "") && (
                  <p>
                    <a
                      href={`https://wa.me/${contact.whatsapp.replace(/\D/g, "")}`}
                      target="_blank"
                      rel="noreferrer"
                      onClick={() => recordContactClick("whatsapp")}
                    >
                      Chat on WhatsApp
                    </a>
                  </p>
                )}
                {contact.email && (
                  <p>
                    <a href={`mailto:${contact.email}`} onClick={() => recordContactClick("email")}>
                      {contact.email}
                    </a>
                  </p>
                )}
                {contact.website && (
                  <p>
                    <a
                      href={contact.website}
                      target="_blank"
                      rel="noreferrer"
                      onClick={() => recordContactClick("website")}
                    >
                      Contact website
                    </a>
                  </p>
                )}
              </div>
            ))}
            {business.website_url && (
              <p>
                <a
                  href={business.website_url}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => recordContactClick("website")}
                >
                  Visit website
                </a>
              </p>
            )}
            {trackingError && <p className="tracking-error" role="status">{trackingError}</p>}
          </section>
        </div>
      </article>
    </main>
  );
}
