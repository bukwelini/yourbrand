import type { Business } from "../types/business";

export function formatBusinessLocation(
  business: Pick<Business, "state" | "city" | "location" | "address">,
): string {
  const parts = [business.location, business.city, business.state]
    .map((value) => value?.trim())
    .filter((value): value is string => Boolean(value));
  const uniqueParts = parts.filter(
    (part, index) =>
      parts.findIndex((value) => value.toLocaleLowerCase() === part.toLocaleLowerCase()) ===
      index,
  );
  return uniqueParts.join(", ") || business.address || "Location not listed";
}
