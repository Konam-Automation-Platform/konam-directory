import { NextRequest, NextResponse } from "next/server";
import { writeSession } from "@/lib/auth-session";
import { publicAppUrl } from "@/lib/public-origin";

function redirect(path: string): NextResponse {
  const destination = publicAppUrl(path);
  return destination
    ? NextResponse.redirect(destination, 303)
    : NextResponse.json({ error: "Application origin is not configured" }, { status: 503 });
}

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const tokenHash = searchParams.get("token_hash");
  const type = searchParams.get("type");
  const next = searchParams.get("next");
  // Recovery links are the only email-link flow enabled by this preview.
  if (!tokenHash || tokenHash.length > 2048 || type !== "recovery" || next !== "/reset-password") {
    return redirect("/login?error=recovery");
  }

  const url = process.env.SUPABASE_URL?.trim().replace(/\\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!url || !anonKey) return redirect("/login?error=unavailable");

  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password || parsed.search || parsed.hash) {
      return redirect("/login?error=unavailable");
    }
    const response = await fetch(`${url}/auth/v1/verify`, {
      method: "POST",
      headers: { apikey: anonKey, "Content-Type": "application/json" },
      body: JSON.stringify({ type: "recovery", token_hash: tokenHash }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (!response.ok) return redirect("/login?error=recovery");

    const data: unknown = await response.json();
    if (
      !data || typeof data !== "object" ||
      !("access_token" in data) || typeof data.access_token !== "string" ||
      !("refresh_token" in data) || typeof data.refresh_token !== "string" ||
      !("expires_in" in data) || typeof data.expires_in !== "number" || data.expires_in <= 0
    ) return redirect("/login?error=recovery");

    await writeSession(
      { accessToken: data.access_token, refreshToken: data.refresh_token },
      data.expires_in
    );
    return redirect("/reset-password");
  } catch {
    return redirect("/login?error=unavailable");
  }
}
