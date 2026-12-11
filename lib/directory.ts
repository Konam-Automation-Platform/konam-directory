export type DirectoryCategory = {
  id: string;
  slug: string;
  name: string;
  description: string;
};

export type DirectoryListing = {
  id: string;
  name: string;
  onion_address: string;
  description: string;
  category: string;
  authenticity_status: "VERIFIED" | "UNVERIFIED" | "DISPUTED";
  availability_status: "UNKNOWN" | "AVAILABLE" | "UNAVAILABLE" | "CHECK_FAILED";
  risk_status: "NO_KNOWN_CONCERNS_REPORTED" | "CAUTION" | "HIGH_RISK" | "UNDER_INVESTIGATION";
  reviewed_at: string | null;
  last_checked_at: string | null;
  authenticity_explanation: string;
  availability_explanation: string;
  risk_explanation: string;
};

export type ListingPage = {
  items: DirectoryListing[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
};

function apiBase(): string | null {
  const value = process.env.DIRECTORY_API_URL?.trim().replace(/\/+$/, "");
  return value || null;
}

async function request<T>(path: string): Promise<T | null> {
  const base = apiBase();
  if (!base) return null;
  try {
    const response = await fetch(`${base}/api/v1${path}`, {
      cache: "no-store",
      headers: { Accept: "application/json" }
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

export function getPublicCategories(): Promise<DirectoryCategory[] | null> {
  return request<DirectoryCategory[]>("/categories");
}

export function getPublicListings(options: {
  page?: number;
  pageSize?: number;
  category?: string;
  query?: string;
  sort?: string;
} = {}): Promise<ListingPage | null> {
  const params = new URLSearchParams();
  if (options.page) params.set("page", String(options.page));
  if (options.pageSize) params.set("page_size", String(options.pageSize));
  if (options.category) params.set("category", options.category);
  if (options.query) params.set("q", options.query);
  if (options.sort) params.set("sort", options.sort);
  const suffix = params.size ? `?${params.toString()}` : "";
  return request<ListingPage>(`/listings${suffix}`);
}

export function getPublicListing(id: string): Promise<DirectoryListing | null> {
  return request<DirectoryListing>(`/listings/${encodeURIComponent(id)}`);
}

export function formatStatus(value: string): string {
  return value.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase());
}
