import { create } from "zustand";
import { fetchMethods } from "../api/client";
import { defaultLang, translate } from "../i18n";
import type { Key, Lang } from "../i18n";
import type { MethodInfo, ProcessResultItem, ProgressEvent } from "../types";

interface AppState {
  // Methods
  methods: MethodInfo[];
  setMethods: (m: MethodInfo[]) => void;

  // Selections (method_name -> process_names[]) — one method at a time
  selectedProcesses: Record<string, string[]>;
  toggleProcess: (method: string, process: string) => void;
  clearSelections: () => void;
  refreshMethods: () => Promise<void>;

  // Input — temp folder of uploaded files, processed in place on the server
  localPath: string;
  setLocalPath: (p: string) => void;

  // Job
  jobId: string | null;
  jobStatus: "idle" | "running" | "done" | "error";
  jobError: string | null;
  progress: { current: number; total: number };
  logs: string[];
  setJobRunning: (jobId: string) => void;
  handleProgressEvent: (e: ProgressEvent) => void;
  resetJob: () => void;

  // Method detail panel
  highlightedMethod: string | null;
  setHighlightedMethod: (name: string | null) => void;

  // Results
  results: Record<string, ProcessResultItem[]> | null;

  // Admin
  adminToken: string | null;
  setAdminToken: (t: string | null) => void;
  showHidden: boolean;
  toggleShowHidden: () => void;

  // Language
  lang: Lang;
  setLang: (l: Lang) => void;
}

export const useAppStore = create<AppState>((set) => ({
  methods: [],
  setMethods: (m) => set({ methods: m }),

  selectedProcesses: {},
  toggleProcess: (method, process) =>
    set((s) => {
      const current = s.selectedProcesses[method] || [];
      const has = current.includes(process);
      const next = has
        ? current.filter((p) => p !== process)
        : [...current, process];
      // A run processes a single method, so selecting in another method moves
      // the selection rather than silently dropping it at Run time.
      return { selectedProcesses: next.length ? { [method]: next } : {} };
    }),
  clearSelections: () => set({ selectedProcesses: {} }),
  refreshMethods: async () => {
    const res = await fetchMethods();
    set({ methods: res.methods || [] });
  },

  localPath: "",
  setLocalPath: (p) => set({ localPath: p }),

  jobId: null,
  jobStatus: "idle",
  jobError: null,
  progress: { current: 0, total: 0 },
  logs: [],
  setJobRunning: (jobId) =>
    set({
      jobId,
      jobStatus: "running",
      jobError: null,
      progress: { current: 0, total: 0 },
      logs: [],
      results: null,
    }),
  handleProgressEvent: (e) =>
    set((s) => {
      switch (e.type) {
        case "progress":
          return { progress: { current: e.current || 0, total: e.total || 0 } };
        case "log":
          return { logs: [...s.logs, e.message || ""] };
        case "file_start":
          return {
            logs: [
              ...s.logs,
              translate(s.lang, "logProcessing", { file: e.filename || "" }),
            ],
          };
        case "file_complete":
          return {
            logs: [
              ...s.logs,
              `${translate(s.lang, e.success ? "logOk" : "logFail")}: ${e.filename} ${e.message || ""}`,
            ],
          };
        case "done":
          return { jobStatus: "done", results: e.results || null };
        case "error":
          return {
            jobStatus: "error",
            jobError: e.message || null,
            logs: [...s.logs, `${translate(s.lang, "logError")}: ${e.message}`],
          };
        default:
          return {};
      }
    }),
  resetJob: () =>
    set({
      jobId: null,
      jobStatus: "idle",
      jobError: null,
      progress: { current: 0, total: 0 },
      logs: [],
      results: null,
    }),

  highlightedMethod: null,
  setHighlightedMethod: (name) => set({ highlightedMethod: name }),

  results: null,

  adminToken: localStorage.getItem("adminToken"),
  setAdminToken: (t) => {
    if (t) localStorage.setItem("adminToken", t);
    else localStorage.removeItem("adminToken");
    set({ adminToken: t });
  },
  showHidden: localStorage.getItem("showHidden") === "true",
  toggleShowHidden: () =>
    set((s) => {
      const next = !s.showHidden;
      localStorage.setItem("showHidden", String(next));
      return { showHidden: next };
    }),

  lang: defaultLang(),
  setLang: (l) => {
    localStorage.setItem("lang", l);
    set({ lang: l });
  },
}));

/** Translation hook. It lives here rather than in i18n.ts so that i18n.ts stays
 *  import-free and the store can call translate() without a module cycle. */
export function useT() {
  const lang = useAppStore((s) => s.lang);
  return (key: Key, vars?: Record<string, string | number>) =>
    translate(lang, key, vars);
}
