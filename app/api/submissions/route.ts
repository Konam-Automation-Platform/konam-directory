import { NextRequest, NextResponse } from "next/server";
import { readSession } from "@/lib/auth-session";

const MAX_BODY_BYTES = 16_384;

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

function redirect(request: NextRequest, result: string) {
  return NextResponse.redirect(new URL(`/submit?result=${result}`, request.url), 303);
}

async function readBoundedBody(request: NextRequest): Promise<Uint8Array | null> {
  if (!request.body) return null;
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_BODY_BYTES) {
        await reader.cancel();
        return null;
      }
      chunks.push(value);
    }
  } catch {
    await reader.cancel().catch(() => undefined);
    return null;
  } finally {
    reader.releaseLock();
  }

  const body = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return body;
}

export async function POST(request: NextRequest) {
  if (process.env.DIRECTORY_SUBMISSIONS_ENABLED !== "true") return redirect(request, "unavailable");
  if (request.headers.get("origin") !== request.nextUrl.origin) {
    return NextResponse.json({ error: "Invalid request origin" }, { status: 403 });
  }

  const contentLength = request.headers.get("content-length");
  if (contentLength === null || !/^\d+$/.test(contentLength)) {
    return redirect(request, "invalid");
  }
  const length = Number(contentLength);
  if (!Number.isSafeInteger(length) || length < 1 || length > MAX_BODY_BYTES) {
    return redirect(request, "invalid");
  }

  const session = await readSession();
  if (!session) return NextResponse.redirect(new URL("/login?error=session", request.url), 303);
  const base = apiBase();
  if (!base) return redirect(request, "unavailable");

  const body = await readBoundedBody(request);
  if (!body || body.byteLength !== length) return redirect(request, "invalid");

  let form: FormData;
  try {
    const boundedBody = body.buffer.slice(
      body.byteOffset,
      body.byteOffset + body.byteLength
    ) as ArrayBuffer;
    const boundedRequest = new Request(request.url, {
      method: "POST",
      headers: request.headers,
      body: boundedBody
    });
    form = await boundedRequest.formData();
  } catch {
    return redirect(request, "invalid");
  }

  const name = String(form.get("name") ?? "").trim();
  const onionAddress = String(form.get("onion_address") ?? "").trim().toLowerCase();
  const description = String(form.get("description") ?? "").trim();
  const categoryId = String(form.get("category_id") ?? "").trim();
  const evidenceReference = String(form.get("evidence_reference") ?? "").trim();
  const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  const onionPattern = /^[a-z2-7]{56}\.onion$/;
  if (
    name.length < 1 || name.length > 120 ||
    !onionPattern.test(onionAddress) ||
    description.length < 1 || description.length > 2000 ||
    !uuidPattern.test(categoryId) ||
    evidenceReference.length > 500
  ) return redirect(request, "invalid");

  try {
    const response = await fetch(`${base}/api/v1/submissions`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        Authorization: `Bearer ${session.accessToken}`
      },
      body: JSON.stringify({
        name, onion_address: onionAddress, description, category_id: categoryId,
        evidence_reference: evidenceReference || null
      }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (response.status === 401) {
      return NextResponse.redirect(new URL("/login?error=session", request.url), 303);
    }
    if (response.status === 201) return redirect(request, "success");
    if (response.status === 409) return redirect(request, "duplicate");
    if (response.status === 429) return redirect(request, "rate-limited");
    if (response.status === 422) return redirect(request, "invalid");
    return redirect(request, "unavailable");
  } catch {
    return redirect(request, "unavailable");
  }
}
