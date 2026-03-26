export type FingerprintType =
  | "AV"
  | "EDR"
  | "XDR"
  | "HIDS"
  | "RMM"
  | "VM_Scanner"
  | "Cloud_Agent"
  | "Other";

export interface IndicatorEntry {
  value: string;
  confidence: number;
}

export interface IndicatorSet {
  processes: IndicatorEntry[];
  services: IndicatorEntry[];
  installed_names: IndicatorEntry[];
  drivers: IndicatorEntry[];
  paths: IndicatorEntry[];
}

export interface FingerprintRecord {
  id: string;
  vendor: string;
  product: string;
  name_zh: string;
  name_en: string;
  type: FingerprintType;
  deployment: "workstation" | "server" | "both";
  region: "cn" | "global";
  tags: string[];
  indicators: IndicatorSet;
  source_file?: string;
  is_custom?: boolean;
}

export interface SnapshotSummary {
  os_type: string;
  source_kind: string;
  source_name: string;
  counts: {
    processes: number;
    services: number;
    installed_names: number;
    drivers: number;
    paths: number;
  };
}

export interface EvidenceItem {
  layer: "exact" | "fuzzy" | "unknown_cluster";
  indicator_type: string;
  matched_value: string;
  indicator_value: string;
  confidence: number;
  detail: string;
}

export interface DetectionResult {
  fingerprint_id: string;
  vendor: string;
  product: string;
  name_zh: string;
  name_en: string;
  type: string;
  deployment: string;
  region: string;
  tags: string[];
  confidence: number;
  layer_breakdown: Record<string, number>;
  evidence: EvidenceItem[];
  is_unknown?: boolean;
}

export interface AnalysisSummary {
  total_products: number;
  type_distribution: Record<string, number>;
  average_confidence: number;
  evidence_hits: number;
}

export interface AnalysisResponse {
  report_id: number;
  snapshot: SnapshotSummary;
  summary: AnalysisSummary;
  results: DetectionResult[];
}

export interface ReportSummary {
  id: number;
  created_at: string;
  source_name: string;
  os_type: string;
  total_products: number;
  average_confidence: number;
}

export interface AcquisitionCommandItem {
  id: string;
  platform: string;
  shell: string;
  title: string;
  description: string;
  command: string;
}

export interface AcquisitionCommandsResponse {
  items: AcquisitionCommandItem[];
}

export interface CustomFingerprintPayload {
  id?: string;
  vendor: string;
  product: string;
  name_zh: string;
  name_en: string;
  type: FingerprintType;
  deployment: "workstation" | "server" | "both";
  region: "cn" | "global";
  tags: string[];
  indicators: IndicatorSet;
}
