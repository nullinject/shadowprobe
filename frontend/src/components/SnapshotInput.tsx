import { type ChangeEvent, useRef } from "react";

interface SnapshotInputProps {
  inputValue: string;
  sourceName?: string;
  loading: boolean;
  onInputChange: (value: string) => void;
  onSourceNameChange: (value?: string) => void;
  onAnalyze: () => void;
}

export function SnapshotInput({
  inputValue,
  sourceName,
  loading,
  onInputChange,
  onSourceNameChange,
  onAnalyze,
}: SnapshotInputProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    const text = await file.text();
    onInputChange(text);
    onSourceNameChange(file.name);
  }

  return (
    <section className="glass-panel p-5">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="section-title">输入快照</p>
          <h2 className="mt-2 text-xl font-semibold text-white">上传 JSON 或直接粘贴原始输出</h2>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-400">
            支持标准 JSON 快照，也支持 `tasklist`、`Get-Service`、`driverquery`、`ps aux`、`systemctl list-units`、
            `dpkg -l`、`rpm -qa` 等原始文本直接粘贴。
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            className="rounded-xl border border-border bg-surface px-4 py-2 text-sm text-slate-200 hover:border-accent2/40"
            onClick={() => fileInputRef.current?.click()}
          >
            选择文件
          </button>
          <button
            type="button"
            disabled={!inputValue.trim() || loading}
            onClick={onAnalyze}
            className="rounded-xl bg-gradient-to-r from-accent to-accent2 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "识别中..." : "开始识别"}
          </button>
        </div>
      </div>

      <input ref={fileInputRef} type="file" accept=".json,.txt,.log" className="hidden" onChange={handleFileChange} />

      <div className="mt-4 grid gap-4 xl:grid-cols-[240px_minmax(0,1fr)]">
        <div className="rounded-2xl border border-border bg-black/20 p-4 text-sm text-slate-300">
          <div className="font-semibold text-white">当前来源</div>
          <div className="mt-2 break-all text-slate-400">{sourceName || "pasted-input"}</div>
          <div className="mt-4 font-semibold text-white">支持内容</div>
          <ul className="mt-2 space-y-2 text-slate-400">
            <li>Windows 进程 / 服务 / 安装程序 / 驱动</li>
            <li>Linux 进程 / systemd / 安装包</li>
            <li>macOS 进程 / launchctl / brew 列表</li>
          </ul>
        </div>

        <textarea
          value={inputValue}
          onChange={(event) => onInputChange(event.target.value)}
          placeholder="在这里粘贴标准 JSON 快照，或者直接粘贴 tasklist / systemctl / ps aux 等原始输出..."
          className="min-h-[360px] w-full rounded-2xl border border-border bg-[#0c121c] px-4 py-4 font-mono text-sm leading-6 text-slate-100 outline-none ring-0 placeholder:text-slate-500 focus:border-accent/60"
        />
      </div>
    </section>
  );
}
