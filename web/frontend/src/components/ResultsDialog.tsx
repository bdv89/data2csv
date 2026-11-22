import { useAppStore, useT } from "../store/appStore";
import { getDownloadUrl } from "../api/client";

export function ResultsDialog() {
  const t = useT();
  const results = useAppStore((s) => s.results);
  const jobId = useAppStore((s) => s.jobId);
  const jobStatus = useAppStore((s) => s.jobStatus);
  const resetJob = useAppStore((s) => s.resetJob);

  if (jobStatus !== "done" || !results) return null;

  let totalSuccess = 0;
  let totalFail = 0;
  for (const items of Object.values(results)) {
    for (const r of items) {
      if (r.success) totalSuccess++;
      else totalFail++;
    }
  }

  return (
    <div className="results-dialog">
      <div className="results-header">
        <h3>{t("resultsSummary", { ok: totalSuccess, failed: totalFail })}</h3>
        <div className="results-actions">
          {jobId && totalSuccess > 0 && (
            <a href={getDownloadUrl(jobId)} className="btn download-btn">
              {t("downloadZip")}
            </a>
          )}
          <button className="btn" onClick={resetJob}>
            {t("close")}
          </button>
        </div>
      </div>
      <div className="results-body">
        {Object.entries(results).map(([process, items]) => (
          <div key={process} className="result-group">
            <h4>{process}</h4>
            <table>
              <thead>
                <tr>
                  <th scope="col">{t("colFile")}</th>
                  <th scope="col">{t("colStatus")}</th>
                  <th scope="col">{t("colOutputError")}</th>
                </tr>
              </thead>
              <tbody>
                {items.map((r, i) => (
                  <tr key={i} className={r.success ? "success" : "fail"}>
                    <td>{r.input_file}</td>
                    <td>{t(r.success ? "logOk" : "logFail")}</td>
                    <td>{r.success ? r.output_file || "" : r.error_message || ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  );
}
