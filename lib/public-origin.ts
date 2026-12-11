/**
 * Build same-site redirects from the configured public origin.
 * Render's internal request URL may expose localhost:10000 behind its proxy.
 */
export function publicAppUrl(path: string): URL | null {
  const configured = process.env.DIRECTORY_APP_ORIGIN?.trim();
  if (!configured || !path.startsWith("/") || path.startsWith("//")) return null;
  try {
    const origin = new URL(configured);
    if (
      origin.protocol !== "https:" ||
      origin.username ||
      origin.password ||
      origin.pathname !== "/" ||
      origin.search ||
      origin.hash
    ) return null;
    return new URL(path, origin.origin);
  } catch {
    return null;
  }
}
