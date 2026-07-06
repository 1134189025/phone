import type { ImportResult, PhoneCode, RandomPhone } from "./types";

async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "请求失败" }));
    throw new Error(payload.detail ?? "请求失败");
  }

  return response.json() as Promise<T>;
}

export const api = {
  login(password: string) {
    return requestJson<{ authenticated: boolean }>("/api/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
  },
  logout() {
    return requestJson<{ authenticated: boolean }>("/api/logout", { method: "POST" });
  },
  session() {
    return requestJson<{ authenticated: boolean }>("/api/session");
  },
  codes() {
    return requestJson<{ items: PhoneCode[] }>("/api/codes");
  },
  phones() {
    return requestJson<{ items: PhoneCode[] }>("/api/phones");
  },
  importPhones(text: string) {
    return requestJson<ImportResult>("/api/phones/import", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  },
  setAvailability(phoneId: number, available: boolean) {
    return requestJson<PhoneCode>(`/api/phones/${phoneId}/availability`, {
      method: "PATCH",
      body: JSON.stringify({ available }),
    });
  },
  refreshPhone(phoneId: number) {
    return requestJson<{ status: string; code?: string }>(`/api/phones/${phoneId}/refresh`, {
      method: "POST",
    });
  },
  randomPhone() {
    return requestJson<RandomPhone>("/api/random-phone");
  },
};
