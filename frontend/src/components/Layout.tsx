import type { ReactNode } from "react";

type TabKey = "analyze" | "fingerprints" | "help";

interface LayoutProps {
  activeTab: TabKey;
  onTabChange: (tab: TabKey) => void;
  children: ReactNode;
}

const tabs: Array<{ key: TabKey; label: string; hint: string }> = [
  { key: "analyze", label: "识别分析", hint: "上传快照并输出结果" },
  { key: "fingerprints", label: "指纹库管理", hint: "查看内置指纹并追加自定义规则" },
  { key: "help", label: "采集帮助", hint: "一键复制标准采集命令" },
];

export function Layout({ activeTab, onTabChange, children }: LayoutProps) {
  return (
    <div className="min-h-screen bg-transparent text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-6 px-4 py-6 lg:px-8">
        <header className="glass-panel overflow-hidden">
          <div className="flex flex-col gap-6 border-b border-border/70 px-6 py-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-3">
              <p className="section-title">ShadowProbe</p>
              <h1 className="text-3xl font-semibold tracking-tight text-white">安全产品识别工具</h1>
              <p className="max-w-3xl text-sm leading-6 text-slate-300">
                面向系统快照的本地识别平台，自动从进程、服务、安装项、驱动与路径证据中识别 AV / EDR / XDR /
                HIDS / RMM 等组件，并输出置信度与证据链。
              </p>
            </div>
            <div className="rounded-2xl border border-accent/20 bg-black/20 px-4 py-3 text-sm text-slate-300">
              <div>技术栈: React + Tailwind / FastAPI / SQLite / Docker Compose</div>
              <div>特点: 原始文本解析、YAML 指纹库、自定义指纹、JSON 报告导出</div>
            </div>
          </div>
          <nav className="grid gap-2 px-4 py-4 md:grid-cols-3">
            {tabs.map((tab) => {
              const active = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => onTabChange(tab.key)}
                  className={`rounded-xl border px-4 py-4 text-left transition ${
                    active
                      ? "border-accent/60 bg-accent/10 text-white"
                      : "border-border bg-surface/50 text-slate-300 hover:border-accent2/40 hover:bg-surface"
                  }`}
                >
                  <div className="text-base font-semibold">{tab.label}</div>
                  <div className="mt-1 text-sm text-slate-400">{tab.hint}</div>
                </button>
              );
            })}
          </nav>
        </header>
        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}
