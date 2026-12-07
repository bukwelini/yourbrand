import type { FormEvent } from "react";

import CategorySelectionFields from "../common/CategorySelectionFields";
import NigeriaLocationFields from "./NigeriaLocationFields";
import type { BusinessFilters, Category } from "../../types/business";

export default function BusinessSearchForm({
  filters,
  categories,
  onChange,
  onSubmit,
}: {
  filters: BusinessFilters;
  categories: Category[];
  onChange: (filters: BusinessFilters) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  return (
    <form className="search-panel" onSubmit={onSubmit}>
      <label className="filter-field">
        <span>Business name</span>
        <input
          type="search"
          placeholder="Try “coffee shop”"
          value={filters.q}
          onChange={(event) => onChange({ ...filters, q: event.target.value })}
        />
      </label>
      <CategorySelectionFields
        categories={categories}
        categoryId={filters.category_id}
        onChange={(category_id) => onChange({ ...filters, category_id })}
      />
      <NigeriaLocationFields
        city={filters.city}
        state={filters.state}
        onChange={(state, city) => onChange({ ...filters, state, city })}
      />
      <label className="filter-field">
        <span>Neighborhood, area, or address</span>
        <input
          type="search"
          placeholder="Optional local area"
          value={filters.location}
          onChange={(event) =>
            onChange({ ...filters, location: event.target.value })
          }
        />
      </label>
      <button className="button button-primary search-button" type="submit">
        Search businesses and products
      </button>
    </form>
  );
}
