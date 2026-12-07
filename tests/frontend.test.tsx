import assert from "node:assert/strict";
import test from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import HomePage from "../app/page";
import { SiteHeader } from "../components/site-header";

test("site header exposes a named navigation landmark and home link", () => {
  const html = renderToStaticMarkup(createElement(SiteHeader));
  assert.match(html, /<nav[^>]*aria-label="Main navigation"[^>]*>/);
  assert.match(html, /aria-label="Konam Directory home"/);
  assert.match(html, /href="\/submit"/);
});

test("homepage exposes main landmark, category navigation, and trust explanations", () => {
  const html = renderToStaticMarkup(createElement(HomePage));
  assert.match(html, /<main id="main-content">/);
  assert.match(html, /Explore the directory/);
  assert.match(html, /Authenticity/);
  assert.match(html, /Availability/);
  assert.match(html, /Risk/);
  assert.doesNotMatch(html, /[a-z2-7]{56}\.onion/i);
});

test("homepage keeps destination opening explicit and does not embed onion destinations", () => {
  const html = renderToStaticMarkup(createElement(HomePage));
  assert.match(html, /No gateway\. No proxy\. No automatic redirects\./);
  assert.doesNotMatch(html, /https?:\/\/[^\s"'<>]+\.onion/i);
});
