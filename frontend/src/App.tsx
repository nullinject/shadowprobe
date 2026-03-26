import { useEffect, useState } from "react";

import { api } from "./api";
import { DetectionCard } from "./components/DetectionCard";
import { FingerprintManager } from "./components/FingerprintManager";
import { HelpPanel } from "./components/HelpPanel";
import { Layout } from "./components/Layout";
import { RecentReports } from "./components/RecentReports";
import { SnapshotInput } from "./components/SnapshotInput";
import { SummaryCards } from "./components/SummaryCards";
import type {
  AcquisitionCommandsResponse,
  AnalysisResponse,
  CustomFingerprintPayload,
  FingerprintRecord,
  ReportSummary,
} from "./types";

type TabKey = "analyze" | "fingerprints" | "help";

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("analyze");
  const [inputValue, setInputValue] = useState("");
  const [sourceName, setSourceName] = useState<string>();
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [fingerprints, setFingerprints] = useState<FingerprintRecord[]>([]);
  const [commands, setCommands] = useState<AcquisitionCommandsResponse | null>(null);
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>("");

  async function refreshBootstrapData() {
    const [fingerprintsData, commandsData, reportsData] = await Promise.all([
      api.listFingerprints(),
      api.getCommands(),
      api.listReports(),
    ]);
    setFingerprints(fingerprintsData);
    setCommands(commandsData);
    setReports(reportsData);
  }

  useEffect(() => {
    void refreshBootstrapData().catch((reason) => {
      setError(reason instanceof Error ? reason.message : "初始化失败");
    });
  }, []);

  async function handleAnalyze() {
    setLoading(true);
    setError("");
    try {
      const response = await api.analyze(inputValue, sourceName);
      setAnalysis(response);
      const reportsData = await api.listReports();
      setReports(reportsData);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "识别失败");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateCustomFingerprint(payload: CustomFingerprintPayload) {
    setError("");
    try {
      await api.createCustomFingerprint(payload);
      const items = await api.listFingerprints();
      setFingerprints(items);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "保存失败");
      throw reason;
    }
  }

  function exportReport() {
    if (!analysis) {
      return;
    }
    const blob = new Blob([JSON.stringify(analysis, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `shadowprobe-report-${analysis.report_id}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <Layout activeTab={activeTab} onTabChange={setActiveTab}>
      <div className="space-y-6">
        {error ? (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{error}</div>
        ) : null}

        {activeTab === "analyze" ? (
          <>
            <SnapshotInput
              inputValue={inputValue}
              sourceName={sourceName}
              loading={loading}
              onInputChange={setInputValue}
              onSourceNameChange={setSourceName}
              onAnalyze={handleAnalyze}
            />

            {analysis ? <SummaryCards analysis={analysis} onExport={exportReport} /> : null}

            {analysis ? (
              <section className="space-y-4">
                {analysis.results.length > 0 ? (
                  analysis.results.map((result) => <DetectionCard key={result.fingerprint_id} result={result} />)
                ) : (
                  <div className="glass-panel p-6 text-sm text-slate-400">
                    暂未识别到命中产品。可以检查输入是否包含进程、服务、安装程序或驱动信息。
                  </div>
                )}
              </section>
            ) : null}

            <RecentReports reports={reports} />
          </>
        ) : null}

        {activeTab === "fingerprints" ? (
          <FingerprintManager fingerprints={fingerprints} onCreateCustom={handleCreateCustomFingerprint} />
        ) : null}

        {activeTab === "help" ? <HelpPanel commands={commands} /> : null}
      </div>
    </Layout>
  );
}
