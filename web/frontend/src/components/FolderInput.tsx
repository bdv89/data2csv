import { useRef, useState } from "react";
import type { Key } from "../i18n";
import { useAppStore, useT } from "../store/appStore";
import { uploadFiles } from "../api/client";

// Native OS file picker (the executing PC's own dialog) via plain <input>.
// "Choose files" = multi-file select; "Choose folder" = whole folder.
// Selected files are uploaded to a temp folder on the server, which the
// method then processes in place.
export function FolderInput() {
  const setLocalPath = useAppStore((s) => s.setLocalPath);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const folderInputRef = useRef<HTMLInputElement>(null);
  const [names, setNames] = useState<string[]>([]);
  // Keyed so the message re-translates when the language changes.
  const [status, setStatus] = useState<{ key: Key; n?: number } | null>(null);
  const t = useT();

  const upload = async (fileList: FileList | null) => {
    const files = Array.from(fileList || []);
    if (files.length === 0) return;
    setLocalPath("");
    setNames([]);
    setStatus({ key: "uploading", n: files.length });
    try {
      const res = await uploadFiles(files);
      setLocalPath(res.path);
      setNames(res.files);
      setStatus({ key: "filesReady", n: res.files.length });
    } catch {
      setStatus({ key: "uploadFailed" });
    }
  };

  return (
    <div className="folder-input">
      <div className="path-input-row">
        <button
          className="btn"
          onClick={() => fileInputRef.current?.click()}
          title={t("chooseFilesTitle")}
        >
          {t("chooseFiles")}
        </button>
        <button
          className="btn"
          onClick={() => folderInputRef.current?.click()}
          title={t("chooseFolderTitle")}
        >
          {t("chooseFolder")}
        </button>
      </div>

      {status && (
        <div className="folder-status">{t(status.key, { n: status.n ?? 0 })}</div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        multiple
        style={{ display: "none" }}
        onChange={(e) => { upload(e.target.files); e.target.value = ""; }}
      />
      <input
        ref={folderInputRef}
        type="file"
        multiple
        style={{ display: "none" }}
        onChange={(e) => { upload(e.target.files); e.target.value = ""; }}
        {...({ webkitdirectory: "", directory: "" } as Record<string, string>)}
      />

      {names.length > 0 && (
        <div className="folder-files">
          <div className="folder-files-header">
            {t("filesCount", { n: names.length })}
          </div>
          <ul>
            {names.map((f) => (
              <li key={f} title={f}>{f}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
