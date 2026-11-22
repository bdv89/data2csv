import { useState } from "react";
import { useT } from "../store/appStore";
import type { ParameterSchema } from "../types";

interface Props {
  schema: ParameterSchema;
  onSubmit: (params: Record<string, number>) => void;
  onCancel: () => void;
}

export function ParamsDialog({ schema, onSubmit, onCancel }: Props) {
  const t = useT();
  // The dialog is mounted fresh each time it opens, so the defaults are just
  // the initial state — no effect needed to copy the schema into it.
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      Object.entries(schema).map(([key, def]) => [key, String(def.default)])
    )
  );

  const handleSubmit = () => {
    const parsed: Record<string, number> = {};
    for (const [key, def] of Object.entries(schema)) {
      const val = Number(values[key]);
      if (isNaN(val)) return;
      parsed[key] = def.type === "int" ? Math.round(val) : val;
    }
    onSubmit(parsed);
  };

  return (
    <div className="params-overlay" onClick={onCancel}>
      <div
        className="params-dialog"
        role="dialog"
        aria-modal="true"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.key === "Escape" && onCancel()}
      >
        <h3>{t("paramsTitle")}</h3>
        <div className="params-form">
          {Object.entries(schema).map(([key, def]) => (
            <div key={key} className="param-row">
              <label>{def.label}</label>
              <input
                type="number"
                step={def.type === "int" ? 1 : 0.01}
                min={def.min}
                value={values[key] || ""}
                onChange={(e) => setValues({ ...values, [key]: e.target.value })}
              />
            </div>
          ))}
        </div>
        <div className="params-actions">
          <button className="btn" onClick={onCancel}>
            {t("cancel")}
          </button>
          <button className="btn primary" onClick={handleSubmit}>
            {t("ok")}
          </button>
        </div>
      </div>
    </div>
  );
}
