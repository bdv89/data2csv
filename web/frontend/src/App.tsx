import { useEffect, useState, useCallback, useLayoutEffect, useRef } from "react";
import { useAppStore, useT } from "./store/appStore";
import {
  fetchMethodSchema,
  startProcessing,
  subscribeProgress,
  reloadMethods,
  fetchHealth,
} from "./api/client";
import { MethodTable } from "./components/MethodTable";
import { FolderInput } from "./components/FolderInput";
import { ProgressPanel } from "./components/ProgressPanel";
import { ResultsDialog } from "./components/ResultsDialog";
import { ParamsDialog } from "./components/ParamsDialog";
import { MethodDetail } from "./components/MethodDetail";
import { RequestMethodDialog } from "./components/RequestMethodDialog";
import type { ParameterSchema } from "./types";
import "./App.css";

function App() {
  const refreshMethods = useAppStore((s) => s.refreshMethods);
  const methods = useAppStore((s) => s.methods);
  const selectedProcesses = useAppStore((s) => s.selectedProcesses);
  const localPath = useAppStore((s) => s.localPath);
  const jobStatus = useAppStore((s) => s.jobStatus);
  const setJobRunning = useAppStore((s) => s.setJobRunning);
  const handleProgressEvent = useAppStore((s) => s.handleProgressEvent);
  const highlightedMethod = useAppStore((s) => s.highlightedMethod);

  const adminToken = useAppStore((s) => s.adminToken);
  const setAdminToken = useAppStore((s) => s.setAdminToken);
  const lang = useAppStore((s) => s.lang);
  const setLang = useAppStore((s) => s.setLang);
  const t = useT();

  const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark");
  const [paramsSchema, setParamsSchema] = useState<ParameterSchema | null>(null);
  const [pendingRun, setPendingRun] = useState<{
    methodName: string;
    processes: string[];
  } | null>(null);
  const [showRequestDialog, setShowRequestDialog] = useState(false);
  const [showAdminLogin, setShowAdminLogin] = useState(false);
  const [adminInput, setAdminInput] = useState("");

  useLayoutEffect(() => {
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  // Keep <html lang> honest — screen readers and spellcheck rely on it.
  useLayoutEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const [loadError, setLoadError] = useState<string | null>(null);
  // Scripts that blew up on import. They simply vanish from the table
  // otherwise, which makes a typo look like a deployment that didn't happen.
  const [loadErrors, setLoadErrors] = useState<string[]>([]);
  const [reloadMsg, setReloadMsg] = useState<string | null>(null);
  const esRef = useRef<EventSource | null>(null);

  // Load methods on mount
  useEffect(() => {
    refreshMethods().catch((e) => setLoadError(e.message));
  }, [refreshMethods]);

  // An admin arriving on the page sees the current import errors right away.
  useEffect(() => {
    if (!adminToken) {
      setLoadErrors([]);
      return;
    }
    fetchHealth()
      .then((h) => setLoadErrors(h.load_errors))
      .catch(() => setLoadErrors([]));
  }, [adminToken]);

  const handleReload = useCallback(async () => {
    if (!adminToken) return;
    try {
      const { loaded, errors } = await reloadMethods(adminToken);
      setLoadErrors(errors);
      setReloadMsg(t("reloadDone", { n: loaded.length }));
      await refreshMethods();
    } catch (e) {
      setReloadMsg(t("reloadFailed", { msg: (e as Error).message }));
    }
  }, [adminToken, refreshMethods, t]);

  // Don't leave a stream open when the page goes away
  useEffect(() => () => esRef.current?.close(), []);

  // Check if we can run
  const hasInput = localPath.trim().length > 0;
  const hasSelection = Object.values(selectedProcesses).some((p) => p.length > 0);
  const canRun = hasInput && hasSelection && jobStatus === "idle";

  const doRun = useCallback(
    async (methodName: string, processes: string[], params?: Record<string, number>) => {
      try {
        const res = await startProcessing({
          method_name: methodName,
          processes,
          source: { type: "local" as const, path: localPath },
          params: params || null,
        });
        setJobRunning(res.job_id);
        esRef.current?.close();
        esRef.current = subscribeProgress(res.job_id, handleProgressEvent);
      } catch (e) {
        // Surface it in the progress panel, which now offers a way out.
        setJobRunning("");
        handleProgressEvent({ type: "error", message: (e as Error).message });
      }
    },
    [localPath, setJobRunning, handleProgressEvent]
  );

  const handleRun = useCallback(async () => {
    // A run targets a single method; toggleProcess enforces one at a time.
    const entry = Object.entries(selectedProcesses).find(([, p]) => p.length > 0);
    if (!entry) return;
    const [methodName, processes] = entry;

    const method = methods.find((m) => m.name === methodName);
    if (method?.has_parameters) {
      try {
        const schemaRes = await fetchMethodSchema(methodName);
        if (schemaRes.schema) {
          setParamsSchema(schemaRes.schema);
          setPendingRun({ methodName, processes });
          return;
        }
      } catch {
        // No schema available — run with the method's own defaults.
      }
    }

    await doRun(methodName, processes);
  }, [selectedProcesses, methods, doRun]);

  const handleParamsSubmit = useCallback(
    (params: Record<string, number>) => {
      setParamsSchema(null);
      if (pendingRun) {
        doRun(pendingRun.methodName, pendingRun.processes, params);
        setPendingRun(null);
      }
    },
    [pendingRun, doRun]
  );

  return (
    <div className="app">
      <header className="app-header">
        <h1>Data to CSV</h1>
        <div className="header-actions">
          {adminToken && (
            <button
              className="btn"
              onClick={handleReload}
              title={t("reloadMethods")}
              aria-label={t("reloadMethods")}
            >
              🔄
            </button>
          )}
          {adminToken ? (
            <button
              className="btn admin-btn active"
              onClick={() => setAdminToken(null)}
              title={t("adminLogout")}
            >
              Admin
            </button>
          ) : (
            <button
              className="btn admin-btn"
              onClick={() => setShowAdminLogin(true)}
              title={t("adminLogin")}
            >
              Admin
            </button>
          )}
          <button
            className="btn lang-toggle"
            onClick={() => setLang(lang === "fr" ? "en" : "fr")}
            title={t("switchLang")}
            aria-label={t("switchLang")}
          >
            {lang === "fr" ? "FR" : "EN"}
          </button>
          <button
            className="btn theme-toggle"
            onClick={() => setDark((d) => !d)}
            title={dark ? t("toLightMode") : t("toDarkMode")}
            aria-label={dark ? t("toLightMode") : t("toDarkMode")}
          >
            {dark ? "☀️" : "🌙"}
          </button>
        </div>
      </header>
      <div className="app-body">
        <div className="sidebar">
          <FolderInput />
          <MethodTable />
          {reloadMsg && <div className="reload-msg">{reloadMsg}</div>}
          {loadErrors.length > 0 && (
            <div className="load-errors">
              <strong>{t("loadErrorsTitle")}</strong>
              <ul>
                {loadErrors.map((err) => (
                  <li key={err}>{err}</li>
                ))}
              </ul>
            </div>
          )}
          <button
            className="btn propose-btn"
            onClick={() => setShowRequestDialog(true)}
            title={t("proposeTitle")}
          >
            {t("proposeMethod")}
          </button>
          <div className="run-bar">
            <button className="btn run" disabled={!canRun} onClick={handleRun}>
              {t("run")}
            </button>
          </div>
        </div>
        <div className="main-area">
          <MethodDetail />
          <ProgressPanel />
          <ResultsDialog />
          {loadError && (
            <div style={{ color: "#c0392b", textAlign: "center", marginTop: 40 }}>
              {t("loadMethodsFailed", { msg: loadError })}
            </div>
          )}
          {!loadError && jobStatus === "idle" && !highlightedMethod && !hasSelection && (
            <div style={{ color: "var(--mn-muted)", textAlign: "center", marginTop: 40 }}>
              {t("emptyHint")}
            </div>
          )}
        </div>
      </div>

      {paramsSchema && (
        <ParamsDialog
          schema={paramsSchema}
          onSubmit={handleParamsSubmit}
          onCancel={() => {
            setParamsSchema(null);
            setPendingRun(null);
          }}
        />
      )}

      {showRequestDialog && (
        <RequestMethodDialog onClose={() => setShowRequestDialog(false)} />
      )}

      {showAdminLogin && (
        <div className="dialog-overlay" onClick={() => setShowAdminLogin(false)}>
          <div
            className="dialog"
            role="dialog"
            aria-modal="true"
            onClick={(e) => e.stopPropagation()}
            onKeyDown={(e) => e.key === "Escape" && setShowAdminLogin(false)}
          >
            <h3>{t("adminLogin")}</h3>
            <div className="dialog-field">
              <label>{t("token")}</label>
              <input
                type="password"
                value={adminInput}
                onChange={(e) => setAdminInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && adminInput.trim()) {
                    setAdminToken(adminInput.trim());
                    setAdminInput("");
                    setShowAdminLogin(false);
                  }
                }}
                autoFocus
              />
            </div>
            <div className="dialog-actions">
              <button className="btn" onClick={() => setShowAdminLogin(false)}>
                {t("cancel")}
              </button>
              <button
                className="btn run"
                disabled={!adminInput.trim()}
                onClick={() => {
                  setAdminToken(adminInput.trim());
                  setAdminInput("");
                  setShowAdminLogin(false);
                }}
              >
                {t("login")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
