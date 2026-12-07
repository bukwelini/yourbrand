import { Link } from "react-router-dom";

import type { Category, Product } from "../../types/business";
import CategoryImage from "../common/CategoryImage";

export default function MarketplaceProductCard({
  product,
  categories,
}: {
  product: Product;
  categories: Category[];
}) {
  const category = categories.find((item) => item.id === product.category_id);
  const parentCategory =
    category?.parent_id === null || category?.parent_id === undefined
      ? undefined
      : categories.find((item) => item.id === category.parent_id);

  return (
    <article className="business-card">
      <CategoryImage
        alt={`Representative photo for ${category?.name ?? "product"}`}
        categories={categories}
        categoryId={product.category_id}
        className="card-image"
      />
      <div className="card-content">
        <div className="card-meta">
          {category ? (
            <span>
              {parentCategory ? `${parentCategory.name} / ` : ""}
              {category.name}
            </span>
          ) : (
            <span>Marketplace product</span>
          )}
        </div>
        <h3>{product.name}</h3>
        {product.description && (
          <p className="card-description">{product.description}</p>
        )}
        {product.price !== null && (
          <p className="business-location">Price: {product.price}</p>
        )}
        <Link className="text-button" to={`/businesses/${product.business_id}`}>
          View seller <span aria-hidden="true">→</span>
        </Link>
      </div>
    </article>
  );
}
