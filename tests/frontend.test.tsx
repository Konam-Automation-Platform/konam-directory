import assert from "node:assert/strict";
import test from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { SiteHeader } from "../components/site-header";
import { ListingCard } from "../components/listing-card";
import type { DirectoryListing } from "../lib/directory";

const listing: DirectoryListing = {
  id: "c2d3fdf4-5c0d-4c0f-bc4b-a2a5b56d76f0",
  name: "Example privacy resource",
  onion_address: "6tlgxclkojrl64d3bkgzqu5not2oiabk35ote4wjkwrvvjpsgx7yulad.onion",
  description: "An example listing used only in component tests.",
  category: "privacy-security",
  authenticity_status: "UNVERIFIED",
  availability_status: "UNKNOWN",
  risk_status: "NO_KNOWN_CONCERNS_REPORTED",
  reviewed_at: null,
  last_checked_at: null,
  authenticity_explanation: "The listed identity has not been independently established.",
  availability_explanation: "Availability has not been checked; this says nothing about safety or authenticity.",
  risk_explanation: "No concerns are currently reflected in the directory's reviewed risk status. This does not mean risk-free."
};

test("site header exposes a named navigation landmark and home link", () => {
  const html = renderToStaticMarkup(createElement(SiteHeader));
  assert.match(html, /<nav[^>]*aria-label="Main navigation"[^>]*>/);
  assert.match(html, /aria-label="Konam Directory home"/);
  assert.match(html, /href="\/submit"/);
});

test("listing cards link to detail pages and display separate trust dimensions", () => {
  const html = renderToStaticMarkup(createElement(ListingCard, { listing }));
  assert.match(html, /Example privacy resource/);
  assert.match(html, /href="\/listings\/c2d3fdf4-5c0d-4c0f-bc4b-a2a5b56d76f0"/);
  assert.match(html, /Authenticity: Unverified/);
  assert.match(html, /Availability: Unknown/);
  assert.match(html, /Risk: No Known Concerns Reported/);
});

test("listing cards do not auto-link or embed the onion destination", () => {
  const html = renderToStaticMarkup(createElement(ListingCard, { listing }));
  assert.doesNotMatch(html, /https?:\/\/[^\s"'<>]+\.onion/i);
  assert.match(html, /View listing/);
});

import { hasValidRequestOrigin } from "../lib/request-origin";
import type { NextRequest } from "next/server";

test("auth request origin accepts only the configured public HTTPS origin", () => {
  const previous = process.env.DIRECTORY_APP_ORIGIN;
  process.env.DIRECTORY_APP_ORIGIN = "https://konam-directory-auth-test-web.onrender.com";
  const request = (origin: string | null) => ({
    headers: new Headers(origin ? { origin } : {})
  }) as NextRequest;

  try {
    assert.equal(hasValidRequestOrigin(request("https://konam-directory-auth-test-web.onrender.com")), true);
    assert.equal(hasValidRequestOrigin(request("https://attacker.example")), false);
    assert.equal(hasValidRequestOrigin(request(null)), false);
    process.env.DIRECTORY_APP_ORIGIN = "http://konam-directory-auth-test-web.onrender.com";
    assert.equal(hasValidRequestOrigin(request("https://konam-directory-auth-test-web.onrender.com")), false);
  } finally {
    if (previous === undefined) delete process.env.DIRECTORY_APP_ORIGIN;
    else process.env.DIRECTORY_APP_ORIGIN = previous;
  }
});

import { publicAppUrl } from "../lib/public-origin";

test("auth redirects use the configured public origin, never the proxy request host", () => {
  const previous = process.env.DIRECTORY_APP_ORIGIN;
  process.env.DIRECTORY_APP_ORIGIN = "https://konam-directory-auth-test-web.onrender.com";
  try {
    assert.equal(
      publicAppUrl("/submit")?.toString(),
      "https://konam-directory-auth-test-web.onrender.com/submit"
    );
    assert.equal(
      publicAppUrl("/login?error=credentials")?.toString(),
      "https://konam-directory-auth-test-web.onrender.com/login?error=credentials"
    );
    assert.equal(publicAppUrl("//attacker.example/path"), null);
    process.env.DIRECTORY_APP_ORIGIN = "http://localhost:10000";
    assert.equal(publicAppUrl("/submit"), null);
  } finally {
    if (previous === undefined) delete process.env.DIRECTORY_APP_ORIGIN;
    else process.env.DIRECTORY_APP_ORIGIN = previous;
  }
});
