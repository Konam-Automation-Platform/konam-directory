#!/usr/bin/env node
import assert from "node:assert/strict";

const required = [
  "DIRECTORY_STAGING_BASE_URL",
  "DIRECTORY_STAGING_API_URL",
  "SUPABASE_URL",
  "SUPABASE_ANON_KEY",
  "DIRECTORY_SUBMITTER_EMAIL",
  "DIRECTORY_SUBMITTER_PASSWORD",
  "DIRECTORY_MODERATOR_EMAIL",
  "DIRECTORY_MODERATOR_PASSWORD"
];
const missing = required.filter((key) => !process.env[key]);
if (missing.length) {
  throw new Error(`Missing required staging secrets/environment: ${missing.join(", ")}`);
}

const appUrl = new URL(process.env.DIRECTORY_STAGING_BASE_URL);
const apiUrl = new URL(process.env.DIRECTORY_STAGING_API_URL);
const supabaseUrl = new URL(process.env.SUPABASE_URL);
for (const [name, url] of [["app", appUrl], ["API", apiUrl], ["Supabase", supabaseUrl]]) {
  assert.equal(url.protocol, "https:", `${name} URL must use HTTPS`);
}
assert.equal(process.env.DIRECTORY_SUBMISSIONS_ENABLED ?? "false", "false",
  "Authenticated smoke tests must run with submissions disabled.");

const anonKey = process.env.SUPABASE_ANON_KEY;
const safeFetch = async (url, options = {}) => {
  const response = await fetch(url, { ...options, redirect: "manual", signal: AbortSignal.timeout(15000) });
  return response;
};

async function signIn(email, password, roleLabel) {
  const form = new URLSearchParams({ email, password });
  const response = await safeFetch(new URL("/api/auth/login", appUrl), {
    method: "POST",
    headers: {
      "content-type": "application/x-www-form-urlencoded",
      origin: appUrl.origin
    },
    body: form
  });
  assert.equal(response.status, 303, `${roleLabel} login route should redirect after successful sign-in`);
  const setCookies = response.headers.getSetCookie?.() ?? [];
  const cookiePairs = setCookies.map((value) => value.split(";", 1)[0]).filter(Boolean);
  const cookieHeader = cookiePairs.join("; ");
  assert.match(cookieHeader, /konam_directory_access=/, `${roleLabel} access cookie missing`);
  assert.match(cookieHeader, /konam_directory_refresh=/, `${roleLabel} refresh cookie missing`);

  const userResponse = await safeFetch(new URL("/auth/v1/user", supabaseUrl), {
    headers: { apikey: anonKey, authorization: `Bearer ${cookiePairs.find((v) => v.startsWith("konam_directory_access=")).slice("konam_directory_access=".length)}` }
  });
  assert.equal(userResponse.status, 200, `${roleLabel} Supabase access token must be valid`);
  const user = await userResponse.json();
  assert.ok(user.id, `${roleLabel} authenticated user id missing`);
  assert.equal(String(user.email).toLowerCase(), email.toLowerCase(), `${roleLabel} account mismatch`);
  return { cookieHeader, userId: user.id, accessToken: cookiePairs.find((v) => v.startsWith("konam_directory_access=")).slice("konam_directory_access=".length) };
}

async function getOwnSubmissions(session, roleLabel) {
  const response = await safeFetch(new URL("/api/v1/submissions/mine", apiUrl), {
    headers: { accept: "application/json", authorization: `Bearer ${session.accessToken}` }
  });
  assert.equal(response.status, 200, `${roleLabel} own-submissions API should return 200`);
  const body = await response.json();
  assert.ok(Array.isArray(body), `${roleLabel} own-submissions response must be an array`);
  for (const item of body) {
    assert.equal(typeof item.id, "string", "submission id missing");
    assert.equal(typeof item.proposed_name, "string", "submission name missing");
  }
  return body;
}

async function getPage(path, session, roleLabel) {
  const response = await safeFetch(new URL(path, appUrl), {
    headers: { cookie: session.cookieHeader, accept: "text/html" }
  });
  assert.equal(response.status, 200, `${roleLabel} ${path} page should return 200`);
  return response.text();
}

const submitter = await signIn(
  process.env.DIRECTORY_SUBMITTER_EMAIL,
  process.env.DIRECTORY_SUBMITTER_PASSWORD,
  "submitter"
);
const moderator = await signIn(
  process.env.DIRECTORY_MODERATOR_EMAIL,
  process.env.DIRECTORY_MODERATOR_PASSWORD,
  "moderator"
);
assert.notEqual(submitter.userId, moderator.userId, "Test accounts must be distinct");

const [submitterRows, moderatorRows] = await Promise.all([
  getOwnSubmissions(submitter, "submitter"),
  getOwnSubmissions(moderator, "moderator")
]);
const submitterIds = new Set(submitterRows.map((row) => row.id));
const moderatorIds = new Set(moderatorRows.map((row) => row.id));
for (const id of submitterIds) {
  assert.equal(moderatorIds.has(id), false, "A submission must not appear in both users' private workspaces");
}

const [submitterSubmitPage, submitterWorkspace, moderatorSubmitPage, moderatorWorkspace] = await Promise.all([
  getPage("/submit", submitter, "submitter"),
  getPage("/submissions", submitter, "submitter"),
  getPage("/submit", moderator, "moderator"),
  getPage("/submissions", moderator, "moderator")
]);
for (const [label, html] of [
  ["submitter", submitterSubmitPage],
  ["moderator", moderatorSubmitPage]
]) {
  assert.match(html, /Submissions are temporarily closed/i,
    `${label} must see the disabled submission state in staging`);
}
for (const [label, html, otherRows] of [
  ["submitter workspace", submitterWorkspace, moderatorRows],
  ["moderator workspace", moderatorWorkspace, submitterRows]
]) {
  for (const row of otherRows) {
    assert.equal(html.includes(row.proposed_name), false,
      `${label} leaked another account's submission`);
  }
}

console.log(JSON.stringify({
  status: "passed",
  checks: [
    "submitter and moderator credentials authenticate independently",
    "both accounts can access their authenticated workspace routes",
    "submission feature remains closed for both accounts",
    "private submission IDs are disjoint between accounts",
    "workspace HTML does not expose the other account's submission names"
  ],
  counts: { submitter: submitterRows.length, moderator: moderatorRows.length }
}, null, 2));
