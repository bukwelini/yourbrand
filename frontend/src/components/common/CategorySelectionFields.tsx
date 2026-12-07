import type { Category } from "../../types/business";
import CategoryImage from "./CategoryImage";

export default function CategorySelectionFields({
  categories,
  categoryId,
  onChange,
}: {
  categories: Category[];
  categoryId: string;
  onChange: (categoryId: string) => void;
}) {
  const selectedCategory = categories.find(
    (category) => String(category.id) === categoryId,
  );
  const mainCategoryId =
    selectedCategory?.parent_id === null
      ? String(selectedCategory.id)
      : selectedCategory?.parent_id === undefined
        ? ""
        : String(selectedCategory.parent_id);
  const subcategoryId =
    selectedCategory?.parent_id !== null &&
    selectedCategory?.parent_id !== undefined
      ? String(selectedCategory.id)
      : "";
  const mainCategories = categories
    .filter((category) => category.parent_id === null)
    .sort((a, b) => a.name.localeCompare(b.name));
  const subcategories = mainCategoryId
    ? categories
        .filter((category) => category.parent_id === Number(mainCategoryId))
        .sort((a, b) => a.name.localeCompare(b.name))
    : [];

  return (
    <>
      <label className="filter-field">
        <span>Main category</span>
        <select
          value={mainCategoryId}
          disabled={mainCategories.length === 0}
          onChange={(event) => onChange(event.target.value)}
        >
          <option value="">All categories</option>
          {mainCategories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
      </label>
      <label className="filter-field">
        <span>Subcategory</span>
        <select
          value={subcategoryId}
          disabled={!mainCategoryId || subcategories.length === 0}
          onChange={(event) =>
            onChange(event.target.value || mainCategoryId)
          }
        >
          <option value="">
            {mainCategoryId ? "All subcategories" : "Select a main category first"}
          </option>
          {subcategories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        {selectedCategory && (
          <div className="category-selection-preview">
            <CategoryImage
              alt=""
              categories={categories}
              categoryId={selectedCategory.id}
              className="category-selection-image"
            />
            <span>{selectedCategory.name}</span>
          </div>
        )}
      </label>
    </>
  );
}
