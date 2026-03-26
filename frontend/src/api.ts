import type {
  AcquisitionCommandsResponse,
  AnalysisResponse,
  CustomFingerprintPayload,
  FingerprintRecord,
  ReportSummary,
} from "./types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "请求失败" }));
    throw new Error(payload.detail ?? "请求失败");
  }

  return response.json() as Promise<T>;
}

export const api = {
  analyze(content: string, filename?: string) {
    return request<AnalysisResponse>("/api/analysis", {
      method: "POST",
      body: JSON.stringify({ content, filename }),
    });
  },
  listFingerprints() {
    return request<FingerprintRecord[]>("/api/fingerprints");
  },
  createCustomFingerprint(payload: CustomFingerprintPayload) {
    return request<FingerprintRecord>("/api/fingerprints/custom", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  listReports() {
    return request<ReportSummary[]>("/api/analysis/reports");
  },
  getCommands() {
    return request<AcquisitionCommandsResponse>("/api/commands");
  },
};
