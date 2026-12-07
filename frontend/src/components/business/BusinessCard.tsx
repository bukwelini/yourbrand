import { Link } from "react-router-dom";

import type { Business, Category } from "../../types/business";
import { getMediaUrl } from "../../services/api";
import { formatBusinessLocation } from "../../utils/location";

export function BusinessImage({
  src,
  name,
  className = "",
}: {
  src?: string;
  name: string;
  className?: string;
}) {
  if (!src) {
    return (
      <div className={`image-placeholder ${className}`} aria-hidden="true">
        <span>{name.slice(0, 1).toUpperCase()}</span>
      </div>
    );
  }
  return (
    <img
      className={className}
      src={getMediaUrl(src)}
      alt={name}
      loading="lazy"
    />
  );
}

export default function BusinessCard({
  business,
  category,
  featured = false,
}: {
  business: Business;
  category?: Category;
  featured?: boolean;
}) {
  const assignedCategory = business.categories.find(
    (item) => item.id === business.category_id,
  );

  return (
    <article className="business-card">
      <BusinessImage
        className="card-image"
        src={business.images[0]?.image_url}
        name={business.name}
      />
      <div className="card-content">
        <div className="card-meta">
          <span>{category?.name ?? assignedCategory?.name ?? "Local business"}</span>
          {featured ? (
            <span className="featured-pill">Featured</span>
          ) : (
            <span className="verified-badge">
              <span aria-hidden="true">✓</span> Verified
            </span>
          )}
        </div>
        <h3>{business.name}</h3>
        <p className="business-location">
          {formatBusinessLocation(business)}
        </p>
        {business.description && (
          <p className="card-description">{business.description}</p>
        )}
        <Link className="text-button" to={`/businesses/${business.id}`}>
          View profile <span aria-hidden="true">→</span>
        </Link>
      </div>
    </article>
  );
}
