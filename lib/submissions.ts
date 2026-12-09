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

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function isOwnSubmission(value: unknown): value is OwnSubmission {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.id === "string" && uuidPattern.test(item.id) &&
    typeof item.proposed_name === "string" && item.proposed_name.length >= 1 && item.proposed_name.length <= 120 &&
    typeof item.proposed_onion_address === "string" && /^[a-z2-7]{56}\\.onion$/i.test(item.proposed_onion_address) &&
    typeof item.proposed_description === "string" && item.proposed_description.length >= 1 && item.proposed_description.length <= 2000 &&
    typeof item.category_id === "string" && uuidPattern.test(item.category_id) &&
    typeof item.status === "string" && ["PENDING_REVIEW", "APPROVED", "REJECTED"].includes(item.status) &&
    typeof item.created_at === "string" && Number.isFinite(Date.parse(item.created_at))
  );
}

function apiBase(): string | null {
  const value = process.env.DIRECTORY_API_URL?.trim().replace(/\\/+$/, "");
  if (!value) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) return null;
    return url.toString().replace(/\\/+$/, "");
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
    if (!Array.isArray(data) || !data.every(isOwnSubmission)) return null;
    return data;
  } catch {
    return null;
  }
}
