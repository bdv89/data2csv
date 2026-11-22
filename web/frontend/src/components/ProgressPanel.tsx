import { useAppStore, useT } from "../store/appStore";

export function ProgressPanel() {
  const t = useT();
  const jobStatus = useAppStore((s) => s.jobStatus);
  const jobError = useAppStore((s) => s.jobError);
  const progress = useAppStore((s) => s.progress);
  const logs = useAppStore((s) => s.logs);
  const resetJob = useAppStore((s) => s.resetJob);

  if (jobStatus === "idle") return null;

  const pct = progress.total > 0 ? Math.round((progress.current / progress.total) * 100) : 0;

  return (
    <div className="progress-panel">
      <div className="progress-header">
        <span>
          {jobStatus === "running"
            ? t("processing", { current: progress.current, total: progress.total })
            : jobStatus === "done"
            ? t("complete")
            : t("jobError", { msg: jobError || t("unknownError") })}
        </span>
        {jobStatus === "running" && (
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${pct}%` }} />
          </div>
        )}
        {/* Without this the Run button stays disabled until the page is reloaded. */}
        {jobStatus === "error" && (
          <button className="btn" onClick={resetJob}>
            {t("dismiss")}
          </button>
        )}
      </div>
      <div className="log-area">
        {logs.map((log, i) => (
          <div key={i} className="log-line">
            {log}
          </div>
        ))}
      </div>
    </div>
  );
}
