/**
 * Centralized user-facing error handling for Awrlod.
 *
 * Converts backend error responses, worker error codes, and connection
 * failures into safe, actionable messages for users. No stack traces,
 * server URLs, environment variables, or developer instructions ever
 * reach the UI.
 */

export type ErrorCategory =
  | "validation"
  | "connection"
  | "platform"
  | "quota"
  | "expired"
  | "unexpected";

export interface UserError {
  message: string; // What happened, in plain language
  action: string;  // What the user should do next
  category: ErrorCategory;
  statusCode: number;
  retryable: boolean;
}

export interface ParsedError {
  userError: UserError;
  raw?: unknown; // Kept for internal logging only, never displayed
}

/* ------------------------------------------------------------------ */
/* Backend detail shapes                                              */
/* ------------------------------------------------------------------ */

// New structured detail: { message, action, category }
// Legacy detail: just a string
type BackendDetail =
  | { message?: string; action?: string; category?: string }
  | string
  | undefined;

interface BackendErrorBody {
  detail?: BackendDetail;
}

/* ------------------------------------------------------------------ */
/* User-friendly message map                                          */
/* ------------------------------------------------------------------ */

// Worker error codes (error_code on failed jobs) -> user-friendly errors.
// These match the codes the worker persists on DownloadJob.error_code.
const WORKER_CODE_MAP: Record<string, UserError> = {
  provider_download_failed: {
    message: "The platform didn't allow the download to finish.",
    action: "Try again. If it keeps happening, this video may not be downloadable.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  download_timed_out: {
    message: "The download took too long and was stopped.",
    action: "Try again. If the video is very long, it may not be supported.",
    category: "connection",
    statusCode: 504,
    retryable: true,
  },
  ffmpeg_processing_failed: {
    message: "The video and audio streams couldn't be combined.",
    action: "Try choosing a different quality, or try again later.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  media_file_too_large: {
    message: "This file is larger than the allowed download size.",
    action: "Choose a lower quality, or try a shorter video.",
    category: "platform",
    statusCode: 502,
    retryable: false,
  },
  format_no_longer_available: {
    message: "That quality is no longer available for this video.",
    action: "Search for the video again to see current options.",
    category: "platform",
    statusCode: 422,
    retryable: false,
  },
  lease_lost: {
    message: "Your download was interrupted while processing.",
    action: "Please try again.",
    category: "connection",
    statusCode: 503,
    retryable: true,
  },
  worker_lost: {
    message: "Your download was interrupted while processing.",
    action: "Please try again.",
    category: "connection",
    statusCode: 503,
    retryable: true,
  },
  worker_shutdown: {
    message: "The download service restarted while your job was running.",
    action: "Please try again.",
    category: "connection",
    statusCode: 503,
    retryable: true,
  },
  worker_processing_failed: {
    message: "Something went wrong while processing your download.",
    action: "Please try again.",
    category: "unexpected",
    statusCode: 500,
    retryable: true,
  },
  platform_adapter_unavailable: {
    message: "Downloads from this platform aren't available right now.",
    action: "Try a different platform or check back later.",
    category: "platform",
    statusCode: 503,
    retryable: false,
  },
  bulk_download_timed_out: {
    message: "The bulk download took too long and was stopped.",
    action: "Try again with fewer videos or lower qualities.",
    category: "connection",
    statusCode: 504,
    retryable: true,
  },
  bulk_file_too_large: {
    message: "The selected videos are larger than the allowed bulk size.",
    action: "Choose fewer videos or lower qualities, then try again.",
    category: "platform",
    statusCode: 502,
    retryable: false,
  },
  bulk_job_payload_invalid: {
    message: "One of the links or formats isn't valid.",
    action: "Check each link and selected quality, then try again.",
    category: "validation",
    statusCode: 422,
    retryable: false,
  },
  bulk_job_item_count_invalid: {
    message: "Please add between 1 and 8 video links.",
    action: "Keep your list to eight links or fewer, one per line.",
    category: "validation",
    statusCode: 422,
    retryable: false,
  },
  media_asset_expired: {
    message: "This download link has expired.",
    action: "Search again to create a new download.",
    category: "expired",
    statusCode: 404,
    retryable: false,
  },
  media_size_mismatch: {
    message: "The downloaded file was incomplete.",
    action: "Try again, or choose a different quality.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  download_output_invalid: {
    message: "The download didn't produce a usable file.",
    action: "Try again, or choose a different quality.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  empty_media_file: {
    message: "The downloaded file was empty or incomplete.",
    action: "Try again, or choose a different quality.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  media_source_unavailable: {
    message: "The platform didn't allow the download to finish.",
    action: "Try again. If it keeps happening, this video may not be downloadable.",
    category: "platform",
    statusCode: 502,
    retryable: true,
  },
  unsupported_media_type: {
    message: "This type of content isn't supported.",
    action: "Try a different video.",
    category: "platform",
    statusCode: 502,
    retryable: false,
  },
  unsafe_media_url: {
    message: "Something went wrong while processing your download.",
    action: "Please try again.",
    category: "unexpected",
    statusCode: 500,
    retryable: true,
  },
  media_host_not_allowed: {
    message: "Downloads from this platform aren't available right now.",
    action: "Try a different platform or check back later.",
    category: "platform",
    statusCode: 503,
    retryable: false,
  },
  media_dns_failed: {
    message: "Something went wrong while processing your download.",
    action: "Please try again.",
    category: "unexpected",
    statusCode: 500,
    retryable: true,
  },
  unsafe_media_address: {
    message: "Something went wrong while processing your download.",
    action: "Please try again.",
    category: "unexpected",
    statusCode: 500,
    retryable: true,
  },
};

const FALLBACK_ERROR: UserError = {
  message: "Something went wrong while processing your request.",
  action: "Please try again. If it keeps happening, try refreshing the page.",
  category: "unexpected",
  statusCode: 500,
  retryable: true,
};

/* ------------------------------------------------------------------ */
/* Parsing                                                            */
/* ------------------------------------------------------------------ */

function parseBackendDetail(detail: BackendDetail): UserError {
  // Structured detail from the new error mapper
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const d = detail as { message?: string; action?: string; category?: string };
    return {
      message: d.message || "Something went wrong.",
      action: d.action || "Please try again.",
      category: (d.category ?? "unexpected") as ErrorCategory,
      statusCode: 500,
      retryable: d.category === "connection" || d.category === "unexpected",
    };
  }

  // Legacy string detail — try to match a known worker error code
  if (typeof detail === "string") {
    const mapped = WORKER_CODE_MAP[detail];
    if (mapped) return mapped;
  }

  return FALLBACK_ERROR;
}

/**
 * Parse an API error response body into a user-safe error.
 * Never returns raw stack traces, server URLs, or developer instructions.
 */
export function parseApiError(
  body: unknown,
  statusCode: number,
  raw?: unknown,
): ParsedError {
  const detail = (body as BackendErrorBody | undefined)?.detail;
  let userError = parseBackendDetail(detail);
  // Honor the actual HTTP status when the backend didn't supply one
  if (statusCode >= 400) {
    userError = { ...userError, statusCode };
  }
  return { userError, raw };
}

/**
 * Convert a worker job error_code into a user-safe error.
 */
export function parseJobErrorCode(
  errorCode: string | null | undefined,
): UserError {
  if (!errorCode) return FALLBACK_ERROR;
  return WORKER_CODE_MAP[errorCode] ?? FALLBACK_ERROR;
}

/**
 * Extract a user-safe error from a fetch Response, reading its JSON body.
 * Falls back to a connection error if the body can't be parsed.
 */
export async function parseResponseError(
  response: Response,
): Promise<ParsedError> {
  let body: unknown;
  try {
    body = await response.json().catch(() => undefined);
  } catch {
    body = undefined;
  }
  return parseApiError(body, response.status, response);
}

/**
 * Extract a user-visible message from a backend detail field, which may be
 * a structured object { message, action, category } or a legacy string.
 */
export function detailMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const d = detail as { message?: string };
    return d.message || "Something went wrong.";
  }
  return "Something went wrong.";
}

/**
 * Network-level failure (fetch threw, DNS, CORS, etc.)
 */
export function networkError(): UserError {
  return {
    message: "We're having trouble connecting to the download service.",
    action: "Check your internet connection and try again.",
    category: "connection",
    statusCode: 0,
    retryable: true,
  };
}

/**
 * Timeout-level failure
 */
export function timeoutError(): UserError {
  return {
    message: "The request took too long and was stopped.",
    action: "Try again in a moment.",
    category: "connection",
    statusCode: 0,
    retryable: true,
  };
}
