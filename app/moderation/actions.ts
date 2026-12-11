"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { readSession } from "@/lib/auth-session";

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function apiConfig(): { base: string; anonKey: string } | null {
  const value = process.env.DIRECTORY_API_URL?.trim().replace(/\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!value || !anonKey) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) return null;
    return { base: url.toString().replace(/\/+$/, ""), anonKey };
  } catch {
    return null;
  }
}

async function send(path: string, payload: Record<string, unknown>): Promise<"ok" | "denied" | "unavailable"> {
  if (process.env.DIRECTORY_SUBMISSIONS_ENABLED !== "true") return "unavailable";
  const session = await readSession();
  const config = apiConfig();
  if (!session || !config) return "unavailable";
  try {
    const response = await fetch(`${config.base}/api/v1${path}`, {
      method: "POST",
      headers: {
        apikey: config.anonKey,
        Authorization: `Bearer ${session.accessToken}`,
        "Content-Type": "application/json",
        Accept: "application/json"
      },
      body: JSON.stringify(payload),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000)
    });
    if (response.ok) return "ok";
    if (response.status === 401 || response.status === 403) return "denied";
    return "unavailable";
  } catch {
    return "unavailable";
  }
}

function finish(result: string): never {
  revalidatePath("/moderation");
  redirect(`/moderation?result=${result}`);
}

export async function recordVerification(formData: FormData) {
  const listingId = String(formData.get("listing_id") ?? "");
  const outcome = String(formData.get("outcome") ?? "");
  const evidenceSummary = String(formData.get("evidence_summary") ?? "").trim();
  const evidenceReference = String(formData.get("evidence_reference") ?? "").trim();
  const nextReviewAt = String(formData.get("next_review_at") ?? "");
  const nextReviewDate = nextReviewAt ? new Date(nextReviewAt) : null;
  if (!uuidPattern.test(listingId) || !["VERIFIED", "UNVERIFIED", "DISPUTED"].includes(outcome) || evidenceSummary.length < 10 || evidenceSummary.length > 4000 || evidenceReference.length > 1000 || (nextReviewDate && Number.isNaN(nextReviewDate.getTime()))) finish("invalid");
  const result = await send(`/moderation/listings/${listingId}/verification`, {
    outcome,
    evidence_summary: evidenceSummary,
    evidence_reference: evidenceReference || null,
    next_review_at: nextReviewDate ? nextReviewDate.toISOString() : null
  });
  finish(result === "ok" ? "updated" : result);
}

export async function recordAvailability(formData: FormData) {
  const listingId = String(formData.get("listing_id") ?? "");
  const outcome = String(formData.get("outcome") ?? "");
  const observation = String(formData.get("observation") ?? "").trim();
  if (!uuidPattern.test(listingId) || !["UNKNOWN", "AVAILABLE", "UNAVAILABLE", "CHECK_FAILED"].includes(outcome) || observation.length > 1000) finish("invalid");
  const result = await send(`/moderation/listings/${listingId}/availability`, {
    outcome,
    observation: observation || null
  });
  finish(result === "ok" ? "updated" : result);
}

export async function triageRiskReport(formData: FormData) {
  const reportId = String(formData.get("report_id") ?? "");
  const status = String(formData.get("status") ?? "");
  const severity = String(formData.get("severity") ?? "");
  const listingRiskStatus = String(formData.get("listing_risk_status") ?? "");
  const internalNote = String(formData.get("internal_note") ?? "").trim();
  if (
    !uuidPattern.test(reportId) ||
    !["TRIAGED", "ESCALATED", "RESOLVED", "DISMISSED"].includes(status) ||
    !["LOW", "MEDIUM", "HIGH", "CRITICAL"].includes(severity) ||
    !["NO_KNOWN_CONCERNS_REPORTED", "CAUTION", "HIGH_RISK", "UNDER_INVESTIGATION"].includes(listingRiskStatus) ||
    internalNote.length > 4000
  ) finish("invalid");
  const result = await send(`/moderation/reports/${reportId}/triage`, {
    status,
    severity,
    listing_risk_status: listingRiskStatus,
    internal_note: internalNote || null
  });
  finish(result === "ok" ? "updated" : result);
}
