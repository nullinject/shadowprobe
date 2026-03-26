import type { AcquisitionCommandsResponse } from "../types";

interface HelpPanelProps {
  commands: AcquisitionCommandsResponse | null;
}

function copyText(text: string) {
  return navigator.clipboard.writeText(text);
}

export function HelpPanel({ commands }: HelpPanelProps) {
  if (!commands) {
    return (
      <div className="glass-panel p-6 text-sm text-slate-400">
        正在加载采集命令...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="glass-panel p-5">
        <p className="section-title">采集帮助</p>
        <h2 className="mt-2 text-xl font-semibold text-white">一键复制快照采集命令</h2>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-400">
          建议优先使用这里的命令生成标准 JSON；如果现场只能拿到原始命令输出，也可以直接粘贴到分析页，由后端做尽力解析。
        </p>
      </section>

      <div className="grid gap-5 xl:grid-cols-2">
        {commands.items.map((item) => (
          <section key={item.id} className="glass-panel flex flex-col p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <div className="text-lg font-semibold text-white">{item.title}</div>
                  <span className="rounded-full border border-border bg-surface px-2 py-1 text-[11px] uppercase tracking-wide text-slate-300">
                    {item.platform}
                  </span>
                  <span className="rounded-full border border-accent2/30 bg-accent2/10 px-2 py-1 text-[11px] uppercase tracking-wide text-accent2">
                    {item.shell}
                  </span>
                </div>
                <div className="mt-2 text-sm text-slate-400">{item.description}</div>
              </div>
              <button
                type="button"
                onClick={() => void copyText(item.command)}
                className="rounded-xl border border-border bg-surface px-3 py-2 text-xs text-slate-200 hover:border-accent2/40"
              >
                复制
              </button>
            </div>
            <pre className="mt-4 flex-1 overflow-auto rounded-2xl border border-border bg-[#0c121c] p-4 text-xs leading-6 text-slate-200">
              <code>{item.command}</code>
            </pre>
          </section>
        ))}
      </div>
    </div>
  );
}
