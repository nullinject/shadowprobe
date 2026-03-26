import type { AnalysisResponse } from "../types";

interface SummaryCardsProps {
  analysis: AnalysisResponse;
  onExport: () => void;
}

export function SummaryCards({ analysis, onExport }: SummaryCardsProps) {
  const { summary, snapshot } = analysis;
  const topTypes = Object.entries(summary.type_distribution)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4);

  return (
    <section className="space-y-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="section-title">识别结果</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">
            共识别到 {summary.total_products} 个安全组件
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            平均置信度 {summary.average_confidence}，证据命中 {summary.evidence_hits} 条，源系统 {snapshot.os_type}，
            来源类型 {snapshot.source_kind}。
          </p>
        </div>
        <button
          type="button"
          onClick={onExport}
          className="rounded-xl border border-accent/40 bg-accent/10 px-4 py-2 text-sm font-semibold text-accent hover:border-accent2/60 hover:text-accent2"
        >
          导出 JSON 报告
        </button>
      </div>

      <div className="card-grid">
        <div className="glass-panel p-4">
          <div className="text-sm text-slate-400">识别总数</div>
          <div className="mt-3 text-3xl font-semibold text-white">{summary.total_products}</div>
        </div>
        <div className="glass-panel p-4">
          <div className="text-sm text-slate-400">平均置信度</div>
          <div className="mt-3 text-3xl font-semibold text-white">{summary.average_confidence}</div>
        </div>
        <div className="glass-panel p-4">
          <div className="text-sm text-slate-400">证据命中</div>
          <div className="mt-3 text-3xl font-semibold text-white">{summary.evidence_hits}</div>
        </div>
        <div className="glass-panel p-4">
          <div className="text-sm text-slate-400">快照条目</div>
          <div className="mt-3 text-3xl font-semibold text-white">
            {snapshot.counts.processes + snapshot.counts.services + snapshot.counts.installed_names + snapshot.counts.drivers}
          </div>
        </div>
      </div>

      <div className="glass-panel p-4">
        <div className="text-sm font-semibold text-white">类型分布</div>
        <div className="mt-3 flex flex-wrap gap-3">
          {topTypes.length > 0 ? (
            topTypes.map(([type, count]) => (
              <span key={type} className="rounded-full border border-border bg-surface px-3 py-2 text-sm text-slate-200">
                {type}: {count}
              </span>
            ))
          ) : (
            <span className="text-sm text-slate-400">暂无识别结果</span>
          )}
        </div>
      </div>
    </section>
  );
}
