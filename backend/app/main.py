from fastapi import FastAPI

app = FastAPI(
    title="Konam Directory API",
    version="0.1.0",
    description=(
        "Curated directory metadata API. This service does not fetch onion URLs, "
        "proxy visitor traffic, or crawl Tor services."
    ),
)


@app.get("/api/v1/health", tags=["health"])
def health() -> dict[str, str]:
    """Return a minimal health response without infrastructure details."""
    return {"status": "ok"}
