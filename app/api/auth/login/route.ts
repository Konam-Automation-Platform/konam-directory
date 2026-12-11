import { NextRequest, NextResponse } from "next/server";
import { writeSession } from "@/lib/auth-session";
import { hasValidRequestOrigin } from "@/lib/request-origin";
import { publicAppUrl } from "@/lib/public-origin";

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

function redirect(path: string): NextResponse {
  const destination = publicAppUrl(path);
  if (!destination) {
    return NextResponse.json({ error: "Application origin is not configured" }, { status: 503 });
  }
  return NextResponse.redirect(destination, 303);
}

export async function POST(request: NextRequest) {
  if (!hasValidRequestOrigin(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }
  const config = authConfig();
  if (!config) {
    return redirect("/login?error=unavailable");
  }

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return redirect("/login?error=invalid");
  }

  const email = String(form.get("email") ?? "").trim().slice(0, 254);
  const password = String(form.get("password") ?? "");
  if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !password || password.length > 1024) {
    return redirect("/login?error=invalid");
  }

  try {
    const response = await fetch(`${config.url}/auth/v1/token?grant_type=password`, {
      method: "POST",
      headers: { apikey: config.anonKey, "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (!response.ok) {
      return redirect("/login?error=credentials");
    }

    const data: unknown = await response.json();
    if (
      !data || typeof data !== "object" ||
      !("access_token" in data) || typeof data.access_token !== "string" ||
      !("refresh_token" in data) || typeof data.refresh_token !== "string" ||
      !("expires_in" in data) || typeof data.expires_in !== "number"
    ) {
      return redirect("/login?error=confirmation");
    }

    await writeSession(
      { accessToken: data.access_token, refreshToken: data.refresh_token },
      data.expires_in
    );
    return redirect("/submit");
  } catch {
    return redirect("/login?error=unavailable");
  }
}
