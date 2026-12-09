import { readSession } from "@/lib/auth-session";

export type OwnSubmission = {
  id: string;
  proposed_name: string;
  proposed_onion_address: string;
  proposed_description: string;
  category_id: string;
  status: string;
  created_at: string;
};

function apiBase(): string | null {
  const value = process.env.DIRECTORY_API_URL?.trim().replace(/\/+$/, "");
  if (!value) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) return null;
    return url.toString().replace(/\/+$/, "");
  } catch {
    return null;
  }
}

export async function getOwnSubmissions(): Promise<OwnSubmission[] | null> {
  const session = await readSession();
  const base = apiBase();
  if (!session || !base) return null;
  try {
    const response = await fetch(`${base}/api/v1/submissions/mine`, {
      headers: { Accept: "application/json", Authorization: `Bearer ${session.accessToken}` },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (!response.ok) return null;
    const data: unknown = await response.json();
    if (!Array.isArray(data)) return null;
    return data as OwnSubmission[];
  } catch {
    return null;
  }
}
