import { useState, useEffect } from "react";
import { useAppStore, useT } from "../store/appStore";
import { updateMethodStatus, fetchMethodPad } from "../api/client";
import { NameDialog } from "./NameDialog";
import type { MethodStatus } from "../types";
import type { Key } from "../i18n";

const STATUS_BADGES: Record<MethodStatus, { label: Key | null; cls: string }> = {
  requested: { label: "badgeRequested", cls: "badge-requested" },
  in_progress: { label: "badgeInProgress", cls: "badge-in-progress" },
  validated: { label: null, cls: "" },
  rejected: { label: "badgeRejected", cls: "badge-rejected" },
  hidden: { label: "badgeHidden", cls: "badge-hidden" },
};

const STATUS_LABELS: Record<MethodStatus, Key> = {
  requested: "statusRequested",
  in_progress: "statusInProgress",
  validated: "statusValidated",
  rejected: "statusRejected",
  hidden: "statusHidden",
};

const ADMIN_STATUSES: MethodStatus[] = [
  "requested", "in_progress", "validated", "rejected", "hidden",
];

export function MethodTable() {
  const methods = useAppStore((s) => s.methods);
  const refreshMethods = useAppStore((s) => s.refreshMethods);
  const selected = useAppStore((s) => s.selectedProcesses);
  const toggle = useAppStore((s) => s.toggleProcess);
  const highlightedMethod = useAppStore((s) => s.highlightedMethod);
  const setHighlightedMethod = useAppStore((s) => s.setHighlightedMethod);
  const adminToken = useAppStore((s) => s.adminToken);
  const showHidden = useAppStore((s) => s.showHidden);
  const toggleShowHidden = useAppStore((s) => s.toggleShowHidden);

  const [contextMenu, setContextMenu] = useState<{
    x: number;
    y: number;
    methodName: string;
  } | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [commentFor, setCommentFor] = useState<string | null>(null);
  const t = useT();

  // Close context menu on click outside or scroll
  useEffect(() => {
    if (!contextMenu) return;
    const close = () => setContextMenu(null);
    document.addEventListener("click", close);
    window.addEventListener("scroll", close, true);
    return () => {
      document.removeEventListener("click", close);
      window.removeEventListener("scroll", close, true);
    };
  }, [contextMenu]);

  if (methods.length === 0) {
    return <div className="method-table-empty">{t("noMethods")}</div>;
  }

  const handleStatusChange = async (methodName: string, newStatus: MethodStatus) => {
    if (!adminToken) return;
    try {
      await updateMethodStatus(methodName, newStatus, adminToken);
      await refreshMethods();
      setStatusError(null);
    } catch (err) {
      // A wrong admin token used to fail here with no visible effect at all.
      setStatusError((err as Error).message);
    }
  };

  const openContextMenu = (e: React.MouseEvent, methodName: string) => {
    e.preventDefault();
    const x = Math.min(e.clientX, window.innerWidth - 180);
    const y = Math.min(e.clientY, window.innerHeight - 220);
    setContextMenu({ x, y, methodName });
  };

  // Open a pad in a new tab. The blank window is opened synchronously (inside the
  // click gesture) so popup blockers allow it, then redirected once the backend
  // has ensured the .txt file exists on the share.
  const openComments = (methodName: string, name: string) => {
    const w = window.open("", "_blank");
    fetchMethodPad(methodName)
      .then(({ url }) => {
        if (w) w.location.href = `${url}&userName=${encodeURIComponent(name)}`;
      })
      .catch(() => w?.close());
  };

  const visibleMethods = methods.filter(
    (m) => m.status !== "hidden" || showHidden
  );

  const hasHidden = methods.some((m) => m.status === "hidden");

  return (
    <div className="method-table">
      <table>
        <thead>
          <tr>
            <th scope="col">{t("colMethod")}</th>
            <th scope="col">{t("colProcess")}</th>
          </tr>
        </thead>
        <tbody>
          {visibleMethods.flatMap((method) => {
            const isValidated = method.status === "validated";
            const badge = STATUS_BADGES[method.status] || STATUS_BADGES.requested;
            const isContextTarget = contextMenu?.methodName === method.name;

            // Methods without processes (requested/in_progress) get a single row
            if (method.processes.length === 0) {
              return (
                <tr
                  key={method.name}
                  className={[
                    `status-${method.status}`,
                    isContextTarget ? "context-target" : "",
                  ].join(" ")}
                  onClick={() => {
                    if (method.etherpad_url) {
                      window.open(method.etherpad_url, "_blank");
                    }
                  }}
                  onContextMenu={(e) => openContextMenu(e, method.name)}
                  title={method.etherpad_url ? t("openInEtherpad") : undefined}
                >
                  <td className="method-name clickable">
                    {method.name}
                    {badge.label && (
                      <span className={`badge ${badge.cls}`}>{t(badge.label)}</span>
                    )}
                    <button
                      className="method-more-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        openContextMenu(e, method.name);
                      }}
                      title={t("actions")}
                      aria-label={t("actions")}
                    >⋮</button>
                  </td>
                  <td className="no-process">
                    {method.requested_by && <span className="requested-by">{t("requestedBy", { name: method.requested_by })}</span>}
                  </td>
                </tr>
              );
            }

            return method.processes.map((proc, i) => {
              const isChecked = (selected[method.name] || []).includes(proc.name);
              const isHighlighted = highlightedMethod === method.name;
              return (
                <tr
                  key={`${method.name}-${proc.name}`}
                  className={[
                    isChecked ? "selected" : "",
                    isHighlighted ? "highlighted" : "",
                    !isValidated ? `status-${method.status}` : "",
                    isContextTarget ? "context-target" : "",
                  ].join(" ")}
                  onClick={() => isValidated && toggle(method.name, proc.name)}
                  onContextMenu={(e) => openContextMenu(e, method.name)}
                  title={proc.description}
                >
                  <td
                    className={
                      i === 0 && (method.has_description || method.etherpad_url)
                        ? "method-name clickable"
                        : "method-name"
                    }
                    onClick={(e) => {
                      if (i !== 0) return;
                      if (method.etherpad_url && !isValidated) {
                        e.stopPropagation();
                        window.open(method.etherpad_url, "_blank");
                        return;
                      }
                      if (method.has_description) {
                        e.stopPropagation();
                        setHighlightedMethod(
                          highlightedMethod === method.name ? null : method.name
                        );
                      }
                    }}
                  >
                    {i === 0 ? (
                      <>
                        {method.name}
                        {badge.label && (
                          <span className={`badge ${badge.cls}`}>{t(badge.label)}</span>
                        )}
                        {adminToken && (
                          <button
                            className="method-more-btn"
                            onClick={(e) => {
                              e.stopPropagation();
                              openContextMenu(e, method.name);
                            }}
                            title={t("changeStatus")}
                            aria-label={t("changeStatus")}
                          >⋮</button>
                        )}
                      </>
                    ) : (
                      ""
                    )}
                  </td>
                  <td>
                    <label>
                      <input
                        type="checkbox"
                        checked={isChecked}
                        disabled={!isValidated}
                        onChange={() => isValidated && toggle(method.name, proc.name)}
                        onClick={(e) => e.stopPropagation()}
                      />
                      {proc.name}
                      <span className="extensions">
                        {proc.file_extensions.join(", ")}
                      </span>
                    </label>
                  </td>
                </tr>
              );
            });
          })}
        </tbody>
      </table>

      {statusError && (
        <div className="dialog-error" style={{ margin: "6px 0" }}>
          {t("statusUpdateFailed", { msg: statusError })}
        </div>
      )}

      {adminToken && hasHidden && (
        <label className="show-hidden-toggle">
          <input
            type="checkbox"
            checked={showHidden}
            onChange={toggleShowHidden}
          />
          {t("showHidden")}
        </label>
      )}

      {contextMenu && (() => {
        const currentMethod = methods.find((m) => m.name === contextMenu.methodName);
        return (
          <div
            className="context-menu"
            style={{ top: contextMenu.y, left: contextMenu.x }}
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="context-menu-item"
              onClick={() => {
                if (currentMethod) setCommentFor(currentMethod.name);
                setContextMenu(null);
              }}
            >
              <span className="check-mark" />
              {t("menuComment")}
            </button>
            {adminToken && <hr />}
            {adminToken && ADMIN_STATUSES.map((status, i) => (
              <span key={status}>
                {i === ADMIN_STATUSES.length - 1 && <hr />}
                <button
                  className={`context-menu-item ${currentMethod?.status === status ? "current" : ""}`}
                  onClick={() => {
                    handleStatusChange(contextMenu.methodName, status);
                    setContextMenu(null);
                  }}
                >
                  {currentMethod?.status === status
                    ? <span className="check-mark">✓</span>
                    : <span className="check-mark" />}
                  {t(STATUS_LABELS[status])}
                </button>
              </span>
            ))}
          </div>
        );
      })()}

      {commentFor && (
        <NameDialog
          onSubmit={(name) => {
            openComments(commentFor, name);
            setCommentFor(null);
          }}
          onCancel={() => setCommentFor(null)}
        />
      )}
    </div>
  );
}
