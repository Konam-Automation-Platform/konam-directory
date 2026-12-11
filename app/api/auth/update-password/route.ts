import { NextRequest, NextResponse } from "next/server";
import { clearSession, readSession } from "@/lib/auth-session";
import { hasValidRequestOrigin } from "@/lib/request-origin";
import { publicAppUrl } from "@/lib/public-origin";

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
  const session = await readSession();
  if (!session) return redirect("/login?error=recovery");

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return redirect("/reset-password?error=invalid");
  }
  const password = String(form.get("password") ?? "");
  const confirmation = String(form.get("confirm_password") ?? "");
  if (password.length < 12 || password.length > 72 || password !== confirmation) {
    return redirect("/reset-password?error=invalid");
  }

  const url = process.env.SUPABASE_URL?.trim().replace(/\\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!url || !anonKey) return redirect("/reset-password?error=unavailable");

  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password || parsed.search || parsed.hash) {
      return redirect("/reset-password?error=unavailable");
    }
    const response = await fetch(`${url}/auth/v1/user`, {
      method: "PUT",
      headers: {
        apikey: anonKey,
        Authorization: `Bearer ${session.accessToken}`,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ password }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (!response.ok) return redirect("/reset-password?error=update");
    await clearSession();
    return redirect("/login?message=password-updated");
  } catch {
    return redirect("/reset-password?error=unavailable");
  }
}
