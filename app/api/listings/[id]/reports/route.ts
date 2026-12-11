import { NextRequest, NextResponse } from "next/server";
import { readSession } from "@/lib/auth-session";
import { hasValidRequestOrigin } from "@/lib/request-origin";
import { publicAppUrl } from "@/lib/public-origin";

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function redirect(listingId: string, result: string) {
  const destination = publicAppUrl(`/listings/${listingId}?report=${result}`);
  return destination
    ? NextResponse.redirect(destination, 303)
    : NextResponse.json({ error: "Application origin is not configured" }, { status: 503 });
}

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

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  const { id } = await context.params;
  if (!uuidPattern.test(id)) return NextResponse.json({ error: "Invalid listing" }, { status: 400 });
  if (process.env.DIRECTORY_SUBMISSIONS_ENABLED !== "true") return redirect(id, "unavailable");
  if (!hasValidRequestOrigin(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }

  const contentLength = Number(request.headers.get("content-length") ?? "0");
  if (!Number.isSafeInteger(contentLength) || contentLength < 1 || contentLength > 8192) {
    return redirect(id, "invalid");
  }

  const session = await readSession();
  if (!session) return redirect(id, "unavailable");

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return redirect(id, "invalid");
  }

  const reasonCode = String(form.get("reason_code") ?? "");
  const description = String(form.get("description") ?? "").trim();
  if (!/^[a-z][a-z0-9_-]{1,39}$/.test(reasonCode) || description.length < 20 || description.length > 4000) {
    return redirect(id, "invalid");
  }

  const base = apiBase();
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!base || !anonKey) return redirect(id, "unavailable");

  try {
    const response = await fetch(`${base}/api/v1/listings/${id}/reports`, {
      method: "POST",
      headers: {
        apikey: anonKey,
        Authorization: `Bearer ${session.accessToken}`,
        "Content-Type": "application/json",
        Accept: "application/json"
      },
      body: JSON.stringify({ reason_code: reasonCode, description }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (response.status === 201) return redirect(id, "received");
    if (response.status === 429) return redirect(id, "rate-limited");
    return redirect(id, "unavailable");
  } catch {
    return redirect(id, "unavailable");
  }
}
