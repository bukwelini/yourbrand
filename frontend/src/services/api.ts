const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? "/api/v1"
).replace(/\/+$/, "");

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  accessToken?: string,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
    });
  } catch (reason: unknown) {
    if (reason instanceof Error && reason.name === "AbortError") {
      throw reason;
    }
    throw new Error(
      "Unable to reach the YourBrand API. Check that the backend is running and VITE_API_BASE_URL is correct.",
    );
  }
  if (response.status === 502 || response.status === 504) {
    throw new Error(
      "Unable to reach the YourBrand API. Check that the backend is running and VITE_API_BASE_URL is correct.",
    );
  }
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const payload: unknown = await response.json();
      if (
        typeof payload === "object" &&
        payload !== null &&
        "detail" in payload &&
        typeof payload.detail === "string"
      ) {
        message = payload.detail;
      } else if (
        typeof payload === "object" &&
        payload !== null &&
        "error" in payload &&
        typeof payload.error === "object" &&
        payload.error !== null &&
        "message" in payload.error &&
        typeof payload.error.message === "string"
      ) {
        message = payload.error.message;
      }
    } catch {
      // Use the status-based message when the server does not return JSON.
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function getMediaUrl(imageUrl: string): string {
  if (!imageUrl) return "";
  if (/^https?:\/\//i.test(imageUrl)) return imageUrl;
  try {
    const apiOrigin = API_BASE_URL.startsWith("/")
      ? window.location.origin
      : new URL(API_BASE_URL).origin;
    return new URL(imageUrl, apiOrigin).toString();
  } catch {
    return imageUrl;
  }
}
