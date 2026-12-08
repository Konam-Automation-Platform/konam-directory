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
  last_checked_at: null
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
