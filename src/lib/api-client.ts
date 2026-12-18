const API_BASE =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://127.0.0.1:8000"
    : "";

export interface ApiResult<T> {
  data: T;
  processTimeMs: string | null;
}

export interface HealthResponse {
  status: string;
  version?: string;
  engine: string;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const DEFAULT_TIMEOUT_MS = 58_000;

async function fetchWithTimeout(
  path: string,
  options: RequestInit = {},
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
    });

    if (!response.ok) {
      let errorMessage = `Request failed with status ${response.status}`;
      try {
        const errJson = await response.json();
        if (errJson?.detail) {
          errorMessage = String(errJson.detail);
        }
      } catch {
        // Fallback to HTTP status
      }
      throw new ApiError(errorMessage, response.status);
    }

    return response;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if ((err as Error)?.name === "AbortError") {
      throw new ApiError("Processing timed out. Try a smaller file or split pages first.", 408);
    }
    throw new ApiError("Network error: Unable to reach document processing engine.", 503);
  } finally {
    clearTimeout(timer);
  }
}

export const docuforgeApi = {
  async checkHealth(): Promise<HealthResponse> {
    const res = await fetchWithTimeout("/api/py/health", { method: "GET" }, 8_000);
    return res.json();
  },

  async compressPdf(formData: FormData): Promise<ApiResult<Blob>> {
    const res = await fetchWithTimeout("/api/py/compress", { method: "POST", body: formData });
    return {
      data: await res.blob(),
      processTimeMs: res.headers.get("X-Process-Time-Ms"),
    };
  },

  async pdfToImages(formData: FormData): Promise<ApiResult<Blob>> {
    const res = await fetchWithTimeout("/api/py/pdf-to-images", { method: "POST", body: formData });
    return {
      data: await res.blob(),
      processTimeMs: res.headers.get("X-Process-Time-Ms"),
    };
  },

  async convertFromPdf(endpoint: string, formData: FormData): Promise<ApiResult<Blob>> {
    const res = await fetchWithTimeout(endpoint, { method: "POST", body: formData });
    return {
      data: await res.blob(),
      processTimeMs: res.headers.get("X-Process-Time-Ms"),
    };
  },

  async officeToPdf(formData: FormData): Promise<ApiResult<Blob>> {
    const res = await fetchWithTimeout("/api/py/office-to-pdf", { method: "POST", body: formData });
    return {
      data: await res.blob(),
      processTimeMs: res.headers.get("X-Process-Time-Ms"),
    };
  },

  async generateStudyPack<T = unknown>(formData: FormData): Promise<ApiResult<T>> {
    const res = await fetchWithTimeout("/api/py/study-pack", { method: "POST", body: formData });
    return {
      data: await res.json(),
      processTimeMs: res.headers.get("X-Process-Time-Ms"),
    };
  },
};
