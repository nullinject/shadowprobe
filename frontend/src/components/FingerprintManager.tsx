import { useMemo, useState } from "react";

import type { CustomFingerprintPayload, FingerprintRecord, FingerprintType, IndicatorSet } from "../types";

interface FingerprintManagerProps {
  fingerprints: FingerprintRecord[];
  onCreateCustom: (payload: CustomFingerprintPayload) => Promise<void>;
}

interface FormState {
  vendor: string;
  product: string;
  name_zh: string;
  name_en: string;
  type: FingerprintType;
  deployment: "workstation" | "server" | "both";
  region: "cn" | "global";
  tags: string;
  processes: string;
  services: string;
  installed_names: string;
  drivers: string;
  paths: string;
}

const initialState: FormState = {
  vendor: "",
  product: "",
  name_zh: "",
  name_en: "",
  type: "Other",
  deployment: "both",
  region: "cn",
  tags: "",
  processes: "",
  services: "",
  installed_names: "",
  drivers: "",
  paths: "",
};

const typeOptions: FingerprintType[] = ["AV", "EDR", "XDR", "HIDS", "RMM", "VM_Scanner", "Cloud_Agent", "Other"];

function parseIndicatorText(input: string, defaultConfidence = 80) {
  return input
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [value, confidenceText] = line.split("|").map((item) => item.trim());
      const confidence = Number(confidenceText);
      return {
        value,
        confidence: Number.isFinite(confidence) ? Math.max(0, Math.min(100, confidence)) : defaultConfidence,
      };
    });
}

function buildIndicators(state: FormState): IndicatorSet {
  return {
    processes: parseIndicatorText(state.processes),
    services: parseIndicatorText(state.services),
    installed_names: parseIndicatorText(state.installed_names),
    drivers: parseIndicatorText(state.drivers),
    paths: parseIndicatorText(state.paths, 70),
  };
}

export function FingerprintManager({ fingerprints, onCreateCustom }: FingerprintManagerProps) {
  const [state, setState] = useState<FormState>(initialState);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string>("");
  const grouped = useMemo(() => {
    return fingerprints.reduce<Record<string, FingerprintRecord[]>>((accumulator, fingerprint) => {
      accumulator[fingerprint.type] = accumulator[fingerprint.type] ?? [];
      accumulator[fingerprint.type].push(fingerprint);
      return accumulator;
    }, {});
  }, [fingerprints]);

  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setState((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    try {
      const payload: CustomFingerprintPayload = {
        vendor: state.vendor,
        product: state.product,
        name_zh: state.name_zh,
        name_en: state.name_en,
        type: state.type,
        deployment: state.deployment,
        region: state.region,
        tags: state.tags
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        indicators: buildIndicators(state),
      };
      await onCreateCustom(payload);
      setState(initialState);
      setMessage("自定义指纹已写入 custom.yaml。");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[420px_minmax(0,1fr)]">
      <section className="glass-panel p-5">
        <p className="section-title">新增指纹</p>
        <h2 className="mt-2 text-xl font-semibold text-white">写入自定义 YAML 指纹</h2>
        <p className="mt-2 text-sm leading-6 text-slate-400">
          每行一个 indicator，可写成 `value|confidence`。不写置信度时默认按 80 处理，路径默认按 70 处理。
        </p>

        <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="厂商" value={state.vendor} onChange={(value) => update("vendor", value)} />
            <Input label="产品名" value={state.product} onChange={(value) => update("product", value)} />
            <Input label="中文名" value={state.name_zh} onChange={(value) => update("name_zh", value)} />
            <Input label="英文名" value={state.name_en} onChange={(value) => update("name_en", value)} />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Select label="类型" value={state.type} options={typeOptions} onChange={(value) => update("type", value as FingerprintType)} />
            <Select
              label="部署场景"
              value={state.deployment}
              options={["workstation", "server", "both"]}
              onChange={(value) => update("deployment", value as FormState["deployment"])}
            />
            <Select label="区域" value={state.region} options={["cn", "global"]} onChange={(value) => update("region", value as FormState["region"])} />
          </div>

          <Input label="标签（逗号分隔）" value={state.tags} onChange={(value) => update("tags", value)} />
          <Textarea label="进程 indicators" value={state.processes} onChange={(value) => update("processes", value)} />
          <Textarea label="服务 indicators" value={state.services} onChange={(value) => update("services", value)} />
          <Textarea label="安装项 indicators" value={state.installed_names} onChange={(value) => update("installed_names", value)} />
          <Textarea label="驱动 indicators" value={state.drivers} onChange={(value) => update("drivers", value)} />
          <Textarea label="路径 indicators" value={state.paths} onChange={(value) => update("paths", value)} />

          <button
            type="submit"
            disabled={saving}
            className="w-full rounded-xl bg-gradient-to-r from-accent to-accent2 px-4 py-3 font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {saving ? "保存中..." : "保存到 YAML"}
          </button>
          {message ? <div className="text-sm text-slate-300">{message}</div> : null}
        </form>
      </section>

      <section className="space-y-5">
        <div className="glass-panel p-5">
          <p className="section-title">指纹总览</p>
          <h2 className="mt-2 text-xl font-semibold text-white">内置与自定义规则</h2>
          <div className="mt-4 flex flex-wrap gap-3 text-sm text-slate-300">
            <span className="rounded-full border border-border bg-surface px-3 py-2">总数: {fingerprints.length}</span>
            {Object.entries(grouped).map(([key, value]) => (
              <span key={key} className="rounded-full border border-border bg-surface px-3 py-2">
                {key}: {value.length}
              </span>
            ))}
          </div>
        </div>

        {Object.entries(grouped)
          .sort(([left], [right]) => left.localeCompare(right))
          .map(([type, items]) => (
            <div key={type} className="glass-panel p-5">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold text-white">{type}</h3>
                <span className="text-sm text-slate-400">{items.length} 条</span>
              </div>
              <div className="mt-4 grid gap-4 lg:grid-cols-2">
                {items.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-border bg-surface/60 p-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full border border-accent/30 bg-accent/10 px-2 py-1 text-xs text-accent">
                        {item.region}
                      </span>
                      {item.is_custom ? (
                        <span className="rounded-full border border-amber-400/30 bg-amber-400/10 px-2 py-1 text-xs text-amber-200">
                          custom
                        </span>
                      ) : null}
                    </div>
                    <div className="mt-3 text-base font-semibold text-white">{item.name_zh}</div>
                    <div className="mt-1 text-sm text-slate-400">
                      {item.vendor} / {item.name_en}
                    </div>
                    <div className="mt-3 text-xs leading-6 text-slate-400">
                      {item.source_file} | 场景 {item.deployment} | 进程 {item.indicators.processes.length} / 服务{" "}
                      {item.indicators.services.length} / 安装项 {item.indicators.installed_names.length}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
      </section>
    </div>
  );
}

function Input({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="block">
      <div className="mb-2 text-sm text-slate-300">{label}</div>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-xl border border-border bg-[#0c121c] px-3 py-2 text-sm text-slate-100 outline-none focus:border-accent/60"
      />
    </label>
  );
}

function Textarea({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="block">
      <div className="mb-2 text-sm text-slate-300">{label}</div>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="min-h-28 w-full rounded-xl border border-border bg-[#0c121c] px-3 py-2 font-mono text-sm text-slate-100 outline-none focus:border-accent/60"
      />
    </label>
  );
}

function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <div className="mb-2 text-sm text-slate-300">{label}</div>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-xl border border-border bg-[#0c121c] px-3 py-2 text-sm text-slate-100 outline-none focus:border-accent/60"
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}
