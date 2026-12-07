import type { SyntheticEvent } from "react";

import type { Category } from "../../types/business";
import {
  DEFAULT_PRODUCT_IMAGE,
  getCategoryImagePath,
} from "../../utils/categoryImages";

export default function CategoryImage({
  categories,
  categoryId,
  alt,
  className,
}: {
  categories: Category[];
  categoryId: number | null;
  alt: string;
  className: string;
}) {
  function useFallback(event: SyntheticEvent<HTMLImageElement>) {
    const image = event.currentTarget;
    if (image.dataset.fallbackApplied === "true") return;
    image.dataset.fallbackApplied = "true";
    image.src = DEFAULT_PRODUCT_IMAGE;
  }

  return (
    <img
      alt={alt}
      className={className}
      decoding="async"
      height="480"
      loading="lazy"
      onError={useFallback}
      src={getCategoryImagePath(categories, categoryId)}
      width="640"
    />
  );
}
