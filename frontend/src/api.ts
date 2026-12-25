import { QueryClient, useQuery } from "@tanstack/react-query";
export const client = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 30000 } },
});
export const session = sessionStorage;
export function notice(message: string) {
  window.dispatchEvent(new CustomEvent("notice", { detail: message }));
}
let refreshing: Promise<void> | undefined;
function tokens(data: { access: string; refresh: string }) {
  session.access = data.access;
  session.refresh = data.refresh;
}
export function clear() {
  session.removeItem("access");
  session.removeItem("refresh");
  client.clear();
}
export async function api(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  retry = true,
): Promise<any> {
  const token = session.access;
  const file = body instanceof FormData;
  const response = await fetch("/api/" + path, {
    method,
    headers: {
      ...(!file ? { "Content-Type": "application/json" } : {}),
      ...(token && !path.startsWith("auth/token")
        ? { Authorization: "Bearer " + token }
        : {}),
    },
    body: file ? body : JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (response.status === 401 && retry && session.refresh) {
    if (session.access === token)
      await (refreshing ??= api(
        "auth/token/refresh/",
        { refresh: session.refresh },
        "POST",
        false,
      )
        .then(tokens)
        .catch(() => {
          clear();
          location.assign("/login");
        })
        .finally(() => (refreshing = undefined)));
    return api(path, body, method, false);
  }
  if (!response.ok)
    throw Error(
      data?.detail ||
        Object.entries(data || {})
          .map(([k, v]) => (isNaN(+k) ? k + " • " + v : v))
          .join(" ") ||
        "Request failed. Please try again.",
    );
  if (data?.access && retry) tokens(data);
  return data;
}
export function useData<T = any>(path: string, enabled = true) {
  return useQuery<T>({
    queryKey: [path, session.access ? "user" : "public"],
    queryFn: () => api(path),
    enabled,
  });
}
export async function run(fn: () => Promise<unknown>, message = "Saved") {
  try {
    await fn();
    await client.invalidateQueries();
    if (message) notice(message);
  } catch (e) {
    notice((e as Error).message);
  }
}
export type Product = {
  id: number;
  category: number;
  description: string;
  sku: string;
  brand: string;
  name: string;
  price: string;
  discount: string | null;
  stock: number;
  photos: { image: string }[];
  rating: number | null;
  count: number;
};
export type Category = { id: number; image: string; name: string };
export type Row = {
  id: number;
  quantity: number;
  available: boolean;
  product: Product;
};
export type Order = {
  id: number;
  number: string;
  total: string;
  shipping: string;
  status: string;
  created: string;
  address: Record<string, string>;
  items: { id: number; name: string; quantity: number; price: string }[];
  payment: {
    method: string;
    status: string;
    reference: string;
    gateway: string;
  };
};
export const money = (n: number | string) =>
  "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
