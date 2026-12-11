import { NextRequest, NextResponse } from "next/server";
import { hasValidRequestOrigin } from "@/lib/request-origin";
import { publicAppUrl } from "@/lib/public-origin";

function authConfig(): { url: string; anonKey: string } | null {
  const url = process.env.SUPABASE_URL?.trim().replace(/\\/+$/, "");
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
  return destination
    ? NextResponse.redirect(destination, 303)
    : NextResponse.json({ error: "Application origin is not configured" }, { status: 503 });
}

export async function POST(request: NextRequest) {
  if (!hasValidRequestOrigin(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }
  const config = authConfig();
  if (!config) return redirect("/login?error=unavailable");

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return redirect("/login?error=invalid");
  }
  const email = String(form.get("email") ?? "").trim().slice(0, 254);
  if (!email || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(email)) {
    return redirect("/login?error=invalid");
  }

  const callback = publicAppUrl("/auth/confirm?next=%2Freset-password");
  if (!callback) return redirect("/login?error=unavailable");

  try {
    await fetch(`${config.url}/auth/v1/recover?redirect_to=${encodeURIComponent(callback.toString())}`, {
      method: "POST",
      headers: { apikey: config.anonKey, "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    // Deliberately use the same response for known and unknown email addresses.
    return redirect("/login?message=recovery-sent");
  } catch {
    return redirect("/login?error=unavailable");
  }
}
