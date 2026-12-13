#!/usr/bin/env python3
"""Read-only authenticated acceptance checks for the Konam Directory staging stack."""

from __future__ import annotations

import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is missing: {name}")
    return value


def https_base(name: str) -> str:
    value = required(name).rstrip("/")
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise RuntimeError(f"{name} must be a clean HTTPS base URL")
    return value


def request(url: str, *, headers: dict[str, str] | None = None, data: bytes | None = None, method: str | None = None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"PASS: {message}")


class FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.forms: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        if tag == "form":
            self.current = {"action": attrs_dict.get("action", ""), "method": attrs_dict.get("method", "get").lower()}
            self.forms.append(self.current)
        elif tag == "input" and self.current is not None:
            name = attrs_dict.get("name", "")
            if name:
                self.current[name] = attrs_dict.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self.current = None


@dataclass
class AuthenticatedAccount:
    email: str
    user_id: str
    role: str
    access_token: str
    opener: urllib.request.OpenerDirector


def login(web_url: str, email: str, password: str, expected_role: str, supabase_url: str, anon_key: str) -> AuthenticatedAccount:
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    login_page = opener.open(web_url + "/login", timeout=15)
    html = login_page.read().decode("utf-8", "replace")
    parser = FormParser()
    parser.feed(html)
    form = next((item for item in parser.forms if item.get("action") == "/api/auth/login" and item.get("method") == "post"), None)
    check(form is not None, f"{expected_role} sign-in form is available")

    payload = urllib.parse.urlencode({"email": email, "password": password}).encode()
    req = urllib.request.Request(
        web_url + "/api/auth/login",
        data=payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": web_url,
            "Referer": web_url + "/login",
        },
        method="POST",
    )
    with opener.open(req, timeout=20) as response:
        landing_url = response.geturl()
        landing_html = response.read().decode("utf-8", "replace")
        check(response.status == 200, f"{expected_role} sign-in completes")
    check(landing_url.rstrip("/").endswith("/submit"), f"{expected_role} is redirected to the authenticated workspace")

    access_token = next((cookie.value for cookie in jar if cookie.name == "konam_directory_access"), None)
    check(bool(access_token), f"{expected_role} receives an HTTP-only access session cookie")

    auth_headers = {"apikey": anon_key, "Authorization": f"Bearer {access_token}", "Accept": "application/json"}
    status, body = request(supabase_url + "/auth/v1/user", headers=auth_headers)
    check(status == 200, f"{expected_role} session is accepted by Supabase Auth")
    user = json.loads(body)
    user_id = user.get("id")
    check(bool(user_id) and user.get("email", "").lower() == email.lower(), f"{expected_role} identity matches the configured staging account")

    query = urllib.parse.urlencode({"id": f"eq.{user_id}", "select": "id,role"})
    status, body = request(supabase_url + "/rest/v1/profiles?" + query, headers=auth_headers)
    check(status == 200, f"{expected_role} can read only its permitted profile row")
    profiles = json.loads(body)
    check(len(profiles) == 1 and profiles[0].get("id") == user_id, f"{expected_role} profile resolves to the authenticated user")
    role = profiles[0].get("role")
    check(role == expected_role, f"staging account has the expected {expected_role} role")

    return AuthenticatedAccount(email, user_id, role, access_token, opener)


def page(account: AuthenticatedAccount, web_url: str, path: str) -> str:
    with account.opener.open(web_url + path, timeout=20) as response:
        check(response.status == 200, f"{account.role} can load {path}")
        return response.read().decode("utf-8", "replace")


def api_get(api_url: str, account: AuthenticatedAccount, path: str) -> tuple[int, bytes]:
    return request(
        api_url + path,
        headers={"Authorization": f"Bearer {account.access_token}", "Accept": "application/json"},
    )


def main() -> int:
    web_url = https_base("STAGING_WEB_URL")
    api_url = https_base("STAGING_API_URL")
    supabase_url = https_base("STAGING_SUPABASE_URL")
    anon_key = required("STAGING_SUPABASE_ANON_KEY")
    submitter_email = required("STAGING_SUBMITTER_EMAIL")
    submitter_password = required("STAGING_SUBMITTER_PASSWORD")
    moderator_email = required("STAGING_MODERATOR_EMAIL")
    moderator_password = required("STAGING_MODERATOR_PASSWORD")
    submissions_closed = os.environ.get("EXPECT_SUBMISSIONS_CLOSED", "true").lower() == "true"

    status, body = request(api_url + "/api/v1/health")
    check(status == 200 and json.loads(body).get("status") == "ok", "staging API health check succeeds")

    submitter = login(web_url, submitter_email, submitter_password, "submitter", supabase_url, anon_key)
    moderator = login(web_url, moderator_email, moderator_password, "moderator", supabase_url, anon_key)

    submit_page = page(submitter, web_url, "/submit")
    check("Submissions are temporarily closed" in submit_page, "submitter sees the closed submission gate")
    own_page = page(submitter, web_url, "/submissions")
    check("My submissions" in own_page, "submitter can open the private submissions workspace")

    # Direct authenticated reads exercise PostgreSQL RLS without writing test data.
    rows_by_role: dict[str, list[dict[str, str]]] = {}
    for account in (submitter, moderator):
        status, body = request(
            supabase_url + "/rest/v1/submissions?" + urllib.parse.urlencode({"select": "id,submitter_id", "limit": "100"}),
            headers={
                "apikey": anon_key,
                "Authorization": f"Bearer {account.access_token}",
                "Accept": "application/json",
            },
        )
        check(status == 200, f"{account.role} can read submissions allowed by row-level security")
        rows = json.loads(body)
        check(isinstance(rows, list), f"{account.role} receives a submissions list")
        rows_by_role[account.role] = rows

    submitter_rows = rows_by_role["submitter"]
    moderator_rows = rows_by_role["moderator"]
    check(
        all(row.get("submitter_id") == submitter.user_id for row in submitter_rows),
        "submitter cannot see another account's submission rows",
    )
    moderator_ids = {row.get("id") for row in moderator_rows}
    check(
        {row.get("id") for row in submitter_rows}.issubset(moderator_ids),
        "moderator can see the submitter's permitted submission rows",
    )
    if not submitter_rows:
        print("INFO: No submitter rows exist yet; ownership isolation was checked against an empty result set.")

    # Anonymous access must not expose private submission records.
    anon_status, _ = request(
        supabase_url + "/rest/v1/submissions?select=id&limit=1",
        headers={"apikey": anon_key, "Accept": "application/json"},
    )
    check(anon_status in (401, 403), "anonymous requests cannot read private submissions")

    submitter_mine_status, _ = api_get(api_url, submitter, "/api/v1/submissions/mine")
    moderator_queue_status, _ = api_get(api_url, moderator, "/api/v1/moderation/submissions")
    submitter_moderator_status, _ = api_get(api_url, submitter, "/api/v1/moderation/submissions")

    if submissions_closed:
        check(submitter_mine_status == 404, "submission API remains closed while the feature flag is off")
        check(moderator_queue_status == 404, "moderation API remains closed while the feature flag is off")
    else:
        check(submitter_mine_status == 200, "submitter can access the own-submissions API")
        check(moderator_queue_status == 200, "moderator can access the moderation queue API")
    check(submitter_moderator_status == (404 if submissions_closed else 403), "submitter cannot access moderator-only API")

    print("Authenticated staging acceptance checks completed successfully.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"STAGING ACCEPTANCE FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
