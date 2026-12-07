export interface Category {
  id: number;
  parent_id: number | null;
  name: string;
  description: string | null;
  is_active: boolean;
}

export interface NigeriaStateOption {
  name: string;
  cities: string[];
}

export interface BusinessService {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
}

export interface BusinessContact {
  id: number;
  phone: string | null;
  whatsapp: string | null;
  email: string | null;
  website: string | null;
  created_at: string;
}

export interface BusinessImage {
  id: number;
  image_url: string;
  created_at: string;
}

export interface Business {
  id: number;
  owner_id: number;
  category_id: number;
  category_ids: number[];
  categories: Category[];
  name: string;
  description: string | null;
  state: string | null;
  city: string | null;
  location: string | null;
  address: string | null;
  website_url: string | null;
  is_verified: boolean;
  verification_status: "pending" | "approved" | "rejected";
  created_at: string;
  updated_at: string;
  services: BusinessService[];
  contacts: BusinessContact[];
  images: BusinessImage[];
}

export interface BusinessFilters {
  q: string;
  category_id: string;
  state: string;
  city: string;
  location: string;
}

export interface Product {
  id: number;
  business_id: number;
  category_id: number;
  name: string;
  description: string | null;
  price: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductFilters {
  q: string;
  category_id: string;
}

export interface BusinessAnalytics {
  business_id: number;
  business_name: string;
  profile_views: number;
  contact_clicks: number;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: "customer" | "business_owner" | "admin";
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
