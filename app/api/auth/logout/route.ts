import { NextRequest, NextResponse } from "next/server";
import { clearSession, readSession } from "@/lib/auth-session";
import { hasValidRequestOrigin } from "@/lib/request-origin";

export async function POST(request: NextRequest) {
  if (!hasValidRequestOrigin(request)) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }
  const session = await readSession();
  const url = process.env.SUPABASE_URL?.trim().replace(/\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();

  if (session && url && anonKey) {
    try {
      const parsed = new URL(url);
      if (parsed.protocol === "https:" && !parsed.username && !parsed.password) {
        await fetch(`${url}/auth/v1/logout`, {
          method: "POST",
          headers: {
            apikey: anonKey,
            Authorization: `Bearer ${session.accessToken}`
          },
          cache: "no-store",
          redirect: "error",
          signal: AbortSignal.timeout(5000)
        });
      }
    } catch {
      // Local session cookies are cleared even if the remote revocation endpoint is unavailable.
    }
  }

  await clearSession();
  return NextResponse.redirect(new URL("/", request.url), 303);
}
