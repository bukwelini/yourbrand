import type { Category } from "../types/business";

const imageBase = `${import.meta.env.BASE_URL}images/`;
export const DEFAULT_PRODUCT_IMAGE = `${imageBase}product-default.svg`;

const categoriesWithImages = new Set([
  "Food Product",
  "Grains, Rice & Flours",
  "Pasta, Noodles & Cereals",
  "Tubers & Fresh Produce",
  "Cooking Oils, Spices & Seasonings",
  "Beverages, Dairy & Provisions",
  "Water, Juices & Soft Drinks",
  "Fashion",
  "Women's Clothing",
  "Men's Clothing",
  "Footwear",
  "Bags & Luggage",
  "Watches, Jewelry & Accessories",
  "Fabrics & Tailoring Materials",
  "Cosmetics",
  "Skincare & Face Care",
  "Soaps, Shower Gels & Deodorants",
  "Haircare & Styling Products",
  "Makeup & Beauty Tools",
  "Perfumes & Fragrances",
  "Electronics",
  "Televisions & Home Theater",
  "Kitchen Appliances",
  "Kitchen Utensils (Non-Electric Cookware)",
  "Cooking Pots & Frying Pans",
  "Spoons, Ladles & Prep Tools",
  "Tableware & Cutlery",
  "Plastics",
  "Plastic Chairs, Tables & Stools",
  "Building Materials (Structural & Finishing)",
  "Cement, Blocks & Aggregates",
  "Iron Rods & Steel Reinforcement",
  "Roofing Sheets & Timber",
  "Plumbing Pipes & Sanitary Ware",
  "Tiles, Adhesives & POP",
  "Paints & Wall Finishes",
  "Doors, Windows & Locks",
  "Electricals",
  "Cables & Electrical Wires",
  "Switches, Sockets & Breakers",
  "Lighting & Bulbs",
  "Solar, Inverters & Stabilizers",
  "Digital Devices & Gadgets",
  "Smartphones & Feature Phones",
  "Smartwatches & Audio Gadgets",
  "Phone & Computer Accessories",
  "Software & ICT Services",
  "Networking & CCTV Installation",
  "Automobile & Spare Parts",
  "Engine Oils, Lubricants & Fluids",
  "Tires, Rims & Batteries",
  "Engine & Transmission Parts",
  "Auto Electricals & Lighting",
  "Car Care & Exterior Accessories",
  "Maternity Products",
  "Other (General Merchandise, Stationery & Gifts)",
  "Home Decor & Wall Art",
]);

function categorySlug(name: string): string {
  return name
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/&/g, " and ")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export function getCategoryImagePath(
  categories: Category[],
  categoryId: number | null,
): string {
  if (categoryId === null) return DEFAULT_PRODUCT_IMAGE;
  const category = categories.find((item) => item.id === categoryId);
  if (!category) return DEFAULT_PRODUCT_IMAGE;

  const parentCategory =
    category.parent_id === null
      ? category
      : categories.find((item) => item.id === category.parent_id);
  if (!parentCategory) return DEFAULT_PRODUCT_IMAGE;
  if (!categoriesWithImages.has(category.name)) {
    return category.parent_id === null
      ? DEFAULT_PRODUCT_IMAGE
      : getCategoryImagePath(categories, parentCategory.id);
  }

  const parentSlug = categorySlug(parentCategory.name);
  if (category.parent_id === null) {
    return `${imageBase}${parentSlug}/${parentSlug}.jpg`;
  }

  const subcategorySlug = categorySlug(category.name);
  return `${imageBase}${parentSlug}/${subcategorySlug}/${subcategorySlug}.jpg`;
}
