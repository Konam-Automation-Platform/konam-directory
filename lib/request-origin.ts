import { NextRequest } from "next/server";

/**
 * Validate browser state-changing requests against the canonical public origin.
 * This avoids relying on NextRequest.nextUrl.origin behind Render's TLS proxy.
 * The configured origin is explicit and exact; no wildcard or forwarded-host trust.
 */
export function hasValidRequestOrigin(request: NextRequest): boolean {
  const configured = process.env.DIRECTORY_APP_ORIGIN?.trim();
  const supplied = request.headers.get("origin");
  if (!configured || !supplied) return false;

  try {
    const expected = new URL(configured);
    const actual = new URL(supplied);
    if (
      expected.protocol !== "https:" ||
      expected.username ||
      expected.password ||
      expected.pathname !== "/" ||
      expected.search ||
      expected.hash
    ) return false;
    return actual.origin === expected.origin;
  } catch {
    return false;
  }
}
