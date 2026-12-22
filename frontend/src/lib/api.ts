/**
 * Client for the Accountimate API.
 *
 * The base URL is empty by default, meaning same-origin. In production nginx
 * serves the frontend and proxies API paths, so relative requests from the
 * browser just work. For local development, point NEXT_PUBLIC_API_BASE_URL at
 * the uvicorn port.
 */

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

/**
 * Base URL for fetches made from Server Components (e.g. the examples page).
 * These run inside the Next.js container itself, not the browser, so a
 * same-origin relative URL has no origin to resolve against and nginx is never
 * in the loop. API_INTERNAL_BASE_URL should point directly at the backend
 * service on the container network (e.g. http://backend:8000).
 */
const SERVER_API_BASE = process.env.API_INTERNAL_BASE_URL ?? API_BASE;

export type FieldSpec = {
  description?: string;
  type?: string;
  values?: unknown[];
  items?: FieldSpec;
  properties?: Record<string, FieldSpec>;
};

export type OutputSchema = Record<string, FieldSpec>;

export type ValidationWarning = {
  field: string;
  expected: string;
  message: string;
};

/** The document was too small or unclear to read reliably: values may be wrong. */
export type Notice = {
  code: "low_resolution" | "hard_to_read";
  message: string;
};

export type TokenUsage = {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
};

export type ExtractionResult = {
  status: "success";
  source_type: string;
  data: Record<string, unknown>;
  warnings: ValidationWarning[];
  /** Missing from responses of older servers, so treat as optional. */
  notices?: Notice[];
  usage: TokenUsage;
  processing_time: number;
};

export type GalleryExample = {
  id: string;
  title: string;
  summary: string;
  document_url: string;
  schema: OutputSchema;
  output: Record<string, unknown>;
};

export type DemoLimits = {
  max_upload_bytes: number;
  max_pdf_pages: number;
  requests_per_window: number;
  window_seconds: number;
};

export type DemoInfo = {
  endpoint: string;
  authentication: string;
  limits: DemoLimits;
  accepted_types: string[];
  default_schema: OutputSchema;
};

/** An error carrying the API's status code, so callers can tailor the message. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code = "Error") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function url(path: string): string {
  const base = typeof window === "undefined" ? SERVER_API_BASE : API_BASE;
  return `${base}${path}`;
}

async function toApiError(response: Response): Promise<ApiError> {
  let message = `Request failed with status ${response.status}.`;
  let code = "Error";
  try {
    const body = await response.json();
    if (typeof body?.message === "string") message = body.message;
    if (typeof body?.code === "string") code = body.code;
  } catch {
    // Non-JSON error body (a proxy error page, most likely). Keep the default.
  }
  return new ApiError(message, response.status, code);
}

/**
 * Run an extraction against the public demo endpoint.
 *
 * Exactly one of `file` or `documentUrl` should be supplied, matching the API
 * contract.
 */
export async function extractDemo(params: {
  file?: File;
  documentUrl?: string;
  schema: OutputSchema;
  pages?: string;
  signal?: AbortSignal;
}): Promise<ExtractionResult> {
  const form = new FormData();
  if (params.file) form.append("file", params.file);
  if (params.documentUrl) form.append("url", params.documentUrl);
  form.append("output_schema", JSON.stringify(params.schema));
  form.append("options", JSON.stringify({ pages: params.pages ?? "all" }));

  const response = await fetch(url("/demo/extract"), {
    method: "POST",
    body: form,
    signal: params.signal,
  });

  if (!response.ok) throw await toApiError(response);
  return response.json();
}

export async function fetchExamples(): Promise<GalleryExample[]> {
  const response = await fetch(url("/examples"), { cache: "no-store" });
  if (!response.ok) throw await toApiError(response);
  const body = await response.json();
  return body.examples ?? [];
}

export async function fetchDemoInfo(): Promise<DemoInfo> {
  const response = await fetch(url("/demo"), { cache: "no-store" });
  if (!response.ok) throw await toApiError(response);
  return response.json();
}

/** Fetch a bundled sample document so it can be posted back as an upload. */
export async function fetchSampleFile(exampleId: string): Promise<File> {
  const response = await fetch(url(`/examples/${exampleId}/document`));
  if (!response.ok) throw await toApiError(response);
  const blob = await response.blob();
  return new File([blob], `${exampleId}.pdf`, { type: "application/pdf" });
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(bytes % (1024 * 1024) === 0 ? 0 : 1)} MB`;
}
