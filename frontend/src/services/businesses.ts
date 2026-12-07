import type {
  Business,
  BusinessAnalytics,
  BusinessFilters,
  BusinessService,
  Category,
  NigeriaStateOption,
  Product,
  ProductFilters,
  User,
} from "../types/business";
import { apiRequest } from "./api";

export function getCategories(signal?: AbortSignal): Promise<Category[]> {
  return apiRequest<Category[]>("/categories", { signal });
}

export function getAdminCategories(
  accessToken: string,
): Promise<Category[]> {
  return apiRequest<Category[]>("/categories/admin/all", {}, accessToken);
}

export function getNigeriaLocations(
  signal?: AbortSignal,
): Promise<NigeriaStateOption[]> {
  return apiRequest<NigeriaStateOption[]>("/locations/nigeria", { signal });
}

export function getBusinesses(
  filters: BusinessFilters,
  offset: number,
  limit: number,
  signal?: AbortSignal,
): Promise<Business[]> {
  const params = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  if (filters.q.trim()) params.set("q", filters.q.trim());
  if (filters.category_id) params.set("category_id", filters.category_id);
  if (filters.state) params.set("state", filters.state);
  if (filters.city) params.set("city", filters.city);
  if (filters.location.trim()) params.set("location", filters.location.trim());
  return apiRequest<Business[]>(`/businesses?${params}`, { signal });
}

export function getProducts(
  filters: ProductFilters,
  offset: number,
  limit: number,
  signal?: AbortSignal,
): Promise<Product[]> {
  const params = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  if (filters.q.trim()) params.set("q", filters.q.trim());
  if (filters.category_id) params.set("category_id", filters.category_id);
  return apiRequest<Product[]>(`/products?${params}`, { signal });
}

export function getBusiness(
  businessId: number,
  signal?: AbortSignal,
): Promise<Business> {
  return apiRequest<Business>(`/businesses/${businessId}`, { signal });
}

export function trackContactClick(
  businessId: number,
  eventType: "whatsapp" | "phone" | "email" | "website",
): Promise<void> {
  return apiRequest<void>(
    `/analytics/businesses/${businessId}/contact-clicks`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event_type: eventType }),
      keepalive: true,
    },
  );
}

export function trackProfileView(businessId: number): Promise<void> {
  return apiRequest<void>(
    `/analytics/businesses/${businessId}/profile-views`,
    { method: "POST", keepalive: true },
  );
}

export function getMyBusinessAnalytics(
  accessToken: string,
): Promise<BusinessAnalytics[]> {
  return apiRequest<BusinessAnalytics[]>(
    "/analytics/me/businesses",
    {},
    accessToken,
  );
}

export function getMyBusinesses(accessToken: string): Promise<Business[]> {
  return apiRequest<Business[]>("/businesses/mine", {}, accessToken);
}

export function getAdminBusinesses(accessToken: string): Promise<Business[]> {
  return apiRequest<Business[]>("/businesses/admin/all", {}, accessToken);
}

export interface BusinessPayload {
  category_id: number;
  category_ids: number[];
  name: string;
  description: string | null;
  state: string | null;
  city: string | null;
  location: string | null;
  address: string | null;
  website_url: string | null;
}

export interface ProductPayload {
  category_id: number;
  name: string;
  description: string | null;
  price: string | null;
}

export function getBusinessProducts(
  businessId: number,
  accessToken: string,
): Promise<Product[]> {
  return apiRequest<Product[]>(
    `/businesses/${businessId}/products`,
    {},
    accessToken,
  );
}

export function createBusinessProduct(
  businessId: number,
  payload: ProductPayload,
  accessToken: string,
): Promise<Product> {
  return apiRequest<Product>(
    `/businesses/${businessId}/products`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function deleteBusinessProduct(
  businessId: number,
  productId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/businesses/${businessId}/products/${productId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export interface CategoryPayload {
  name: string;
  parent_id: number | null;
  description?: string | null;
  is_active?: boolean;
}

export function createCategory(
  payload: CategoryPayload,
  accessToken: string,
): Promise<Category> {
  return apiRequest<Category>(
    "/categories",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function updateCategory(
  categoryId: number,
  payload: Partial<CategoryPayload>,
  accessToken: string,
): Promise<Category> {
  return apiRequest<Category>(
    `/categories/${categoryId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function deleteCategory(
  categoryId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/categories/${categoryId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export function createBusiness(
  payload: BusinessPayload,
  accessToken: string,
): Promise<Business> {
  return apiRequest<Business>(
    "/businesses",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function updateBusiness(
  businessId: number,
  payload: Partial<BusinessPayload>,
  accessToken: string,
): Promise<Business> {
  return apiRequest<Business>(
    `/businesses/${businessId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function deleteBusiness(
  businessId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/businesses/${businessId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export function createService(
  businessId: number,
  payload: { name: string; description: string | null },
  accessToken: string,
): Promise<BusinessService> {
  return apiRequest<BusinessService>(
    `/businesses/${businessId}/services`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function updateService(
  businessId: number,
  serviceId: number,
  payload: { name: string; description: string | null },
  accessToken: string,
): Promise<BusinessService> {
  return apiRequest<BusinessService>(
    `/businesses/${businessId}/services/${serviceId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function deleteService(
  businessId: number,
  serviceId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/businesses/${businessId}/services/${serviceId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export function saveContact(
  businessId: number,
  contactId: number | null,
  payload: {
    phone: string | null;
    whatsapp: string | null;
    email: string | null;
    website: string | null;
  },
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    contactId
      ? `/businesses/${businessId}/contacts/${contactId}`
      : `/businesses/${businessId}/contacts`,
    {
      method: contactId ? "PATCH" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    accessToken,
  );
}

export function deleteContact(
  businessId: number,
  contactId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/businesses/${businessId}/contacts/${contactId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export function uploadBusinessImage(
  businessId: number,
  file: File,
  accessToken: string,
): Promise<void> {
  const formData = new FormData();
  formData.append("file", file);
  return apiRequest<void>(
    `/businesses/${businessId}/images`,
    { method: "POST", body: formData },
    accessToken,
  );
}

export function deleteBusinessImage(
  businessId: number,
  imageId: number,
  accessToken: string,
): Promise<void> {
  return apiRequest<void>(
    `/businesses/${businessId}/images/${imageId}`,
    { method: "DELETE" },
    accessToken,
  );
}

export function updateBusinessVerification(
  businessId: number,
  verificationStatus: Business["verification_status"],
  accessToken: string,
): Promise<Business> {
  return apiRequest<Business>(
    `/businesses/${businessId}/verification`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ verification_status: verificationStatus }),
    },
    accessToken,
  );
}

export function getAdminUsers(accessToken: string): Promise<User[]> {
  return apiRequest<User[]>("/users/admin", {}, accessToken);
}

export function updateUserStatus(
  userId: number,
  isActive: boolean,
  accessToken: string,
): Promise<User> {
  return apiRequest<User>(
    `/users/${userId}/status`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_active: isActive }),
    },
    accessToken,
  );
}
