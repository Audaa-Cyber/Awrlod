/**
 * Resolve the FastAPI backend URL at request time.
 *
 * AWRLOD_API_URL explicitly selects the externally hosted Render API when set.
 * AWRLOD_BACKEND_URL remains the fallback for Vercel's app -> backend service binding.
 * Local non-production development falls back to localhost.
 */
export function getBackendUrl(path: string): URL {
  const origin =
    process.env.AWRLOD_API_URL?.trim() ||
    process.env.AWRLOD_BACKEND_URL?.trim() ||
    (process.env.NODE_ENV === "production" ? "" : "http://127.0.0.1:8000");

  if (!origin) {
    throw new Error("The Awrlod backend URL is not configured.");
  }

  return new URL(path, origin);
}
