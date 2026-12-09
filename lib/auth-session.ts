import { cookies } from "next/headers";

const ACCESS_COOKIE = "konam_directory_access";
const REFRESH_COOKIE = "konam_directory_refresh";

export type SessionTokens = {
  accessToken: string;
  refreshToken: string;
};

const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const,
  path: "/"
};

export async function readSession(): Promise<SessionTokens | null> {
  const store = await cookies();
  const accessToken = store.get(ACCESS_COOKIE)?.value;
  const refreshToken = store.get(REFRESH_COOKIE)?.value;
  if (!accessToken || !refreshToken) return null;
  return { accessToken, refreshToken };
}

export async function writeSession(tokens: SessionTokens, expiresIn: number): Promise<void> {
  const store = await cookies();
  const accessMaxAge = Math.max(60, Math.min(expiresIn, 60 * 60 * 24));
  store.set(ACCESS_COOKIE, tokens.accessToken, { ...cookieOptions, maxAge: accessMaxAge });
  // Supabase refresh tokens rotate; keep the cookie bounded and refresh it on every successful refresh.
  store.set(REFRESH_COOKIE, tokens.refreshToken, { ...cookieOptions, maxAge: 60 * 60 * 24 * 30 });
}

export async function clearSession(): Promise<void> {
  const store = await cookies();
  store.set(ACCESS_COOKIE, "", { ...cookieOptions, maxAge: 0 });
  store.set(REFRESH_COOKIE, "", { ...cookieOptions, maxAge: 0 });
}
