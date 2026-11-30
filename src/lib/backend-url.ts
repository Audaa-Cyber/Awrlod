/**
 * Resolve the private FastAPI service URL at request time.
 *
 * Vercel injects AWRLOD_BACKEND_URL through the app -> backend service binding.
 * AWRLOD_API_URL remains supported for the existing Docker Compose deployment.
 */
export function getBackendUrl(path: string): URL {
  const origin =
    process.env.AWRLOD_BACKEND_URL?.trim() ||
    process.env.AWRLOD_API_URL?.trim() ||
    (process.env.NODE_ENV === "production" ? "" : "http://127.0.0.1:8000");

  if (!origin) {
    throw new Error("The AWRLOD_BACKEND_URL service binding is not configured.");
  }

  return new URL(path, origin);
}
