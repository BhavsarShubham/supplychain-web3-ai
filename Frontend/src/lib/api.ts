const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

// Security: Access token is kept strictly in memory (never localStorage) to mitigate XSS.
let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

export async function ensureCsrfCookie(): Promise<void> {
  await fetch(`${API_BASE}/auth/csrf/`, { credentials: "include" });
}

export async function refreshAccessToken(): Promise<string | null> {
  const csrf = getCookie("csrftoken");
  const res = await fetch(`${API_BASE}/auth/refresh/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(csrf ? { "X-CSRFToken": csrf } : {}),
    },
  });
  if (!res.ok) {
    accessToken = null;
    return null;
  }
  const data = (await res.json()) as { access: string };
  accessToken = data.access;
  return accessToken;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const makeRequest = (token: string | null) => {
    const csrf = getCookie("csrftoken");
    return fetch(`${API_BASE}${path}`, {
      ...init,
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(csrf ? { "X-CSRFToken": csrf } : {}),
        ...(init.headers || {}),
      },
    });
  };

  let res = await makeRequest(accessToken);

  // Silent refresh on 401 using httpOnly cookie
  if (res.status === 401 && !path.startsWith("/auth/")) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      res = await makeRequest(refreshed);
    }
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }

  return (await res.json()) as T;
}
