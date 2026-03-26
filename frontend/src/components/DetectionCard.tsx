import type { DetectionResult } from "../types";

interface DetectionCardProps {
  result: DetectionResult;
}

function layerLabel(layer: string) {
  if (layer === "exact") return "精确匹配";
  if (layer === "fuzzy") return "模糊匹配";
  return "未知聚类";
}

export function DetectionCard({ result }: DetectionCardProps) {
  return (
    <details className="glass-panel group overflow-hidden">
      <summary className="list-none cursor-pointer px-5 py-5">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-accent">
                {result.type}
              </span>
              <span className="rounded-full border border-border bg-surface px-3 py-1 text-xs text-slate-300">
                {result.region === "cn" ? "中国区" : "国际"}
              </span>
              <span className="rounded-full border border-border bg-surface px-3 py-1 text-xs text-slate-300">
                {result.deployment}
              </span>
              {result.is_unknown ? (
                <span className="rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs text-amber-200">
                  未知聚类
                </span>
              ) : null}
            </div>
            <div>
              <div className="text-xl font-semibold text-white">{result.name_zh}</div>
              <div className="mt-1 text-sm text-slate-400">
                {result.vendor} / {result.name_en}
              </div>
            </div>
          </div>

          <div className="min-w-[220px] space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">置信度</span>
              <span className="font-semibold text-white">{result.confidence}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-800">
              <div
                className="h-2 rounded-full bg-gradient-to-r from-accent to-accent2"
                style={{ width: `${Math.min(100, result.confidence)}%` }}
              />
            </div>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              {Object.entries(result.layer_breakdown).map(([layer, count]) => (
                <span key={layer} className="rounded-full border border-border px-2 py-1">
                  {layerLabel(layer)} {count}
                </span>
              ))}
            </div>
          </div>
        </div>
      </summary>

      <div className="border-t border-border/80 bg-black/20 px-5 py-4">
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_260px]">
          <div>
            <div className="text-sm font-semibold text-white">证据链</div>
            <div className="mt-3 space-y-3">
              {result.evidence.map((item, index) => (
                <div key={`${item.matched_value}-${index}`} className="rounded-xl border border-border bg-surface/60 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-white">{item.matched_value}</span>
                    <span className="rounded-full border border-accent2/30 bg-accent2/10 px-2 py-1 text-xs text-accent2">
                      {layerLabel(item.layer)}
                    </span>
                  </div>
                  <div className="mt-2 text-sm text-slate-300">
                    命中字段: {item.indicator_type} | 指纹值: {item.indicator_value}
                  </div>
                  <div className="mt-2 text-sm text-slate-400">
                    可信度 {item.confidence} | {item.detail}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="rounded-2xl border border-border bg-surface/60 p-4 text-sm text-slate-300">
            <div className="font-semibold text-white">标签</div>
            <div className="mt-3 flex flex-wrap gap-2">
              {result.tags.length > 0 ? (
                result.tags.map((tag) => (
                  <span key={tag} className="rounded-full border border-border px-2 py-1 text-xs text-slate-300">
                    {tag}
                  </span>
                ))
              ) : (
                <span className="text-slate-500">无额外标签</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </details>
  );
}
