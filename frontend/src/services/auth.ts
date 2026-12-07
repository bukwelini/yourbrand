import type { LoginResponse, User } from "../types/business";
import { apiRequest } from "./api";

export function loginUser(
  email: string,
  password: string,
): Promise<LoginResponse> {
  return apiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export function registerUser(
  fullName: string,
  email: string,
  password: string,
  role: "customer" | "business_owner",
): Promise<LoginResponse> {
  const endpointRole = role === "business_owner" ? "business-owner" : "customer";
  return apiRequest<LoginResponse>(`/auth/register/${endpointRole}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_name: fullName, email, password }),
  });
}

export function getCurrentUser(accessToken: string): Promise<User> {
  return apiRequest<User>("/users/me", {}, accessToken);
}
