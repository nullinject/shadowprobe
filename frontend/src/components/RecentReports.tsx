import type { ReportSummary } from "../types";

interface RecentReportsProps {
  reports: ReportSummary[];
}

export function RecentReports({ reports }: RecentReportsProps) {
  return (
    <section className="glass-panel p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="section-title">最近报告</p>
          <h2 className="mt-2 text-xl font-semibold text-white">SQLite 中保存的最近识别记录</h2>
        </div>
      </div>

      <div className="mt-4 overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="text-slate-400">
            <tr>
              <th className="px-3 py-2">ID</th>
              <th className="px-3 py-2">来源</th>
              <th className="px-3 py-2">系统</th>
              <th className="px-3 py-2">识别数</th>
              <th className="px-3 py-2">平均置信度</th>
              <th className="px-3 py-2">时间</th>
            </tr>
          </thead>
          <tbody>
            {reports.length > 0 ? (
              reports.map((report) => (
                <tr key={report.id} className="border-t border-border/70 text-slate-200">
                  <td className="px-3 py-3 font-semibold">#{report.id}</td>
                  <td className="px-3 py-3">{report.source_name}</td>
                  <td className="px-3 py-3 uppercase text-slate-400">{report.os_type}</td>
                  <td className="px-3 py-3">{report.total_products}</td>
                  <td className="px-3 py-3">{report.average_confidence}</td>
                  <td className="px-3 py-3 text-slate-400">{new Date(report.created_at).toLocaleString()}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={6} className="px-3 py-6 text-center text-slate-500">
                  还没有历史记录，先跑一次识别。
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
