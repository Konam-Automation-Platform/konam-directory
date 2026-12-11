import { NextRequest, NextResponse } from "next/server";
import { clearSession, readSession, writeSession } from "@/lib/auth-session";
import { hasValidRequestOrigin } from "@/lib/request-origin";

function authConfig(): { url: string; anonKey: string } | null {
  const url = process.env.SUPABASE_URL?.trim().replace(/\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!url || !anonKey) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password || parsed.search || parsed.hash) return null;
  } catch {
    return null;
  }
  return { url, anonKey };
}

export async function POST(request: NextRequest) {
  if (!hasValidRequestOrigin(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }

  const session = await readSession();
  if (!session) {
    await clearSession();
    return NextResponse.redirect(new URL("/login?error=session", request.url), 303);
  }

  const config = authConfig();
  if (!config) {
    return NextResponse.redirect(new URL("/login?error=unavailable", request.url), 303);
  }

  try {
    const response = await fetch(`${config.url}/auth/v1/token?grant_type=refresh_token`, {
      method: "POST",
      headers: { apikey: config.anonKey, "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: session.refreshToken }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });

    if (!response.ok) {
      await clearSession();
      return NextResponse.redirect(new URL("/login?error=session", request.url), 303);
    }

    const data: unknown = await response.json();
    if (
      !data || typeof data !== "object" ||
      !("access_token" in data) || typeof data.access_token !== "string" ||
      !("refresh_token" in data) || typeof data.refresh_token !== "string" ||
      !("expires_in" in data) || typeof data.expires_in !== "number" ||
      data.expires_in <= 0
    ) {
      await clearSession();
      return NextResponse.redirect(new URL("/login?error=session", request.url), 303);
    }

    await writeSession(
      { accessToken: data.access_token, refreshToken: data.refresh_token },
      data.expires_in
    );
    return NextResponse.redirect(new URL("/submit", request.url), 303);
  } catch {
    return NextResponse.redirect(new URL("/login?error=unavailable", request.url), 303);
  }
}
