import { useState } from "react";
import { useT } from "../store/appStore";

interface Props {
  /** Called from the click handler, so window.open() still counts as a user gesture. */
  onSubmit: (name: string) => void;
  onCancel: () => void;
}

const STORAGE_KEY = "commentUserName";

/** Asks for the name shown next to your comments in the pad. */
export function NameDialog({ onSubmit, onCancel }: Props) {
  const [name, setName] = useState(() => localStorage.getItem(STORAGE_KEY) || "");
  const t = useT();

  const submit = () => {
    const trimmed = name.trim();
    if (!trimmed) return;
    localStorage.setItem(STORAGE_KEY, trimmed);
    onSubmit(trimmed);
  };

  return (
    <div className="dialog-overlay" onClick={onCancel}>
      <div
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-label={t("yourName")}
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.key === "Escape" && onCancel()}
      >
        <h3>{t("yourName")}</h3>
        <div className="dialog-field">
          <label htmlFor="comment-name">{t("shownWithComments")}</label>
          <input
            id="comment-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder={t("namePlaceholder")}
            autoFocus
          />
        </div>
        <div className="dialog-actions">
          <button className="btn" onClick={onCancel}>
            {t("cancel")}
          </button>
          <button className="btn run" disabled={!name.trim()} onClick={submit}>
            {t("openPad")}
          </button>
        </div>
      </div>
    </div>
  );
}
