import { useState } from "react";
import { requestMethod } from "../api/client";
import { useAppStore, useT } from "../store/appStore";

interface Props {
  onClose: () => void;
}

export function RequestMethodDialog({ onClose }: Props) {
  const refreshMethods = useAppStore((s) => s.refreshMethods);
  const t = useT();
  const [name, setName] = useState("");
  const [requestedBy, setRequestedBy] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    if (!name.trim()) return;
    setSubmitting(true);
    setError("");
    try {
      const res = await requestMethod(name.trim(), requestedBy.trim());
      await refreshMethods();
      // Open etherpad in new tab
      if (res.etherpad_url) {
        window.open(res.etherpad_url, "_blank");
      }
      onClose();
    } catch (e) {
      setError((e as Error).message || "Error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="dialog-overlay" onClick={onClose}>
      <div
        className="dialog"
        role="dialog"
        aria-modal="true"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.key === "Escape" && onClose()}
      >
        <h3>{t("proposeTitle")}</h3>
        <div className="dialog-field">
          <label>{t("methodName")}</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t("methodNamePlaceholder")}
            autoFocus
          />
        </div>
        <div className="dialog-field">
          <label>{t("yourNameOptional")}</label>
          <input
            type="text"
            value={requestedBy}
            onChange={(e) => setRequestedBy(e.target.value)}
            placeholder={t("namePlaceholder")}
          />
        </div>
        {error && <div className="dialog-error">{error}</div>}
        <div className="dialog-actions">
          <button className="btn" onClick={onClose}>{t("cancel")}</button>
          <button
            className="btn run"
            disabled={!name.trim() || submitting}
            onClick={handleSubmit}
          >
            {submitting ? t("creating") : t("createAndOpenPad")}
          </button>
        </div>
      </div>
    </div>
  );
}
