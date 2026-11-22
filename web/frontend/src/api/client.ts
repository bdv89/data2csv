import type {
  MethodInfo,
  ParameterSchema,
  ProcessResultItem,
  ProgressEvent,
} from "../types";

const API_BASE = import.meta.env.VITE_API_URL || "/data_to_csv/api";

/** Every call goes through here: a failed request must reject, not resolve
 *  with an error body that the caller then treats as data. */
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new Error("Server unreachable");
  }
  if (!res.ok) {
    const detail = await res
      .json()
      .then((b) => b?.detail)
      .catch(() => null);
    throw new Error(detail || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export function fetchMethods() {
  return request<{ methods: MethodInfo[] }>("/methods");
}

export function fetchMethodSchema(methodName: string) {
  return request<{ schema: ParameterSchema | null }>(
    `/methods/${encodeURIComponent(methodName)}/schema`
  );
}

export function fetchMethodDescription(methodName: string) {
  return request<{ description: string | null }>(
    `/methods/${encodeURIComponent(methodName)}/description`
  );
}

export function getMethodDownloadUrl(methodName: string) {
  return `${API_BASE}/methods/${encodeURIComponent(methodName)}/download`;
}

export function fetchMethodPad(methodName: string) {
  return request<{ url: string }>(
    `/methods/${encodeURIComponent(methodName)}/pad`
  );
}

/** Rescan Methods/ on the server. Returns the load errors so a broken script
 *  says why instead of just not showing up. */
export function reloadMethods(adminToken: string) {
  return request<{ loaded: string[]; errors: string[] }>("/methods/reload", {
    method: "POST",
    headers: { "X-Admin-Token": adminToken },
  });
}

export function fetchHealth() {
  return request<{ methods_loaded: number; load_errors: string[] }>("/health");
}

export function uploadFiles(files: File[]) {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  return request<{ path: string; files: string[] }>("/upload", {
    method: "POST",
    body: fd,
  });
}

export function startProcessing(body: {
  method_name: string;
  processes: string[];
  source: { type: string; path?: string };
  params?: Record<string, number> | null;
}) {
  return request<{ job_id: string }>("/process", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function subscribeProgress(
  jobId: string,
  onEvent: (event: ProgressEvent) => void
): EventSource {
  const es = new EventSource(`${API_BASE}/progress/${jobId}`);
  let finished = false;
  es.onmessage = (e) => {
    let event: ProgressEvent;
    try {
      event = JSON.parse(e.data);
    } catch {
      return; // ignore a malformed frame rather than throwing in the handler
    }
    onEvent(event);
    // Server closes the stream after a terminal event — close our side first
    // so the resulting connection-close doesn't fire onerror and clobber state.
    if (event.type === "done" || event.type === "error") {
      finished = true;
      es.close();
    }
  };
  es.onerror = () => {
    if (finished) return; // normal close after done/error — ignore
    es.close();
    onEvent({ type: "error", message: "Connection lost" });
  };
  return es;
}

export function fetchResults(jobId: string) {
  return request<{
    job_id: string;
    status: string;
    results: Record<string, ProcessResultItem[]> | null;
    error: string | null;
  }>(`/results/${jobId}`);
}

export function getDownloadUrl(jobId: string) {
  return `${API_BASE}/results/${jobId}/download`;
}

export function requestMethod(name: string, requestedBy: string) {
  return request<{ name: string; etherpad_url?: string }>("/methods/request", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, requested_by: requestedBy }),
  });
}

export function updateMethodStatus(
  methodName: string,
  status: string,
  adminToken: string
) {
  return request<{ status: string }>(
    `/methods/${encodeURIComponent(methodName)}/status`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Token": adminToken,
      },
      body: JSON.stringify({ status }),
    }
  );
}
