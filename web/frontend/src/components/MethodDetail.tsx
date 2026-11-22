import { useEffect, useState } from "react";
import { useAppStore, useT } from "../store/appStore";
import { fetchMethodDescription, getMethodDownloadUrl } from "../api/client";

export function MethodDetail() {
  const t = useT();
  const highlightedMethod = useAppStore((s) => s.highlightedMethod);
  const methods = useAppStore((s) => s.methods);
  // Keep the method name alongside its text: a response that arrives after the
  // user moved on is then simply ignored, and "loading" falls out of the
  // comparison instead of needing its own synchronous setState.
  const [loaded, setLoaded] = useState<{ name: string; text: string | null } | null>(null);

  const method = methods.find((m) => m.name === highlightedMethod);
  const wanted = highlightedMethod && method?.has_description ? highlightedMethod : null;

  useEffect(() => {
    if (!wanted) return;
    let cancelled = false;
    const settle = (text: string | null) =>
      !cancelled && setLoaded({ name: wanted, text });

    fetchMethodDescription(wanted)
      .then((res) => settle(res.description || null))
      .catch(() => settle(null));

    return () => {
      cancelled = true;
    };
  }, [wanted]);

  const description = loaded?.name === wanted ? loaded.text : null;
  const loading = Boolean(wanted) && loaded?.name !== wanted;

  if (!highlightedMethod || !method) return null;

  return (
    <div className="method-detail">
      <div className="method-detail-header">
        <h3>{highlightedMethod}</h3>
        <a
          href={getMethodDownloadUrl(highlightedMethod)}
          className="btn download-btn"
        >
          {t("downloadZip")}
        </a>
      </div>
      <div className="method-detail-body">
        {loading ? (
          <span className="loading">{t("loading")}</span>
        ) : description ? (
          <div className="description-content">
            {renderMarkdown(description)}
          </div>
        ) : (
          <span className="no-description">{t("noDescription")}</span>
        )}
      </div>
    </div>
  );
}

/** Minimal markdown renderer (headings, lists, bold, code) */
function renderMarkdown(md: string) {
  const lines = md.split("\n");
  const elements: React.JSX.Element[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (line.startsWith("# ")) {
      // Skip h1 (already shown in header)
      i++;
      continue;
    }
    if (line.startsWith("## ")) {
      elements.push(<h4 key={i} className="desc-h2">{line.slice(3)}</h4>);
    } else if (line.startsWith("### ")) {
      elements.push(<h5 key={i} className="desc-h3">{line.slice(4)}</h5>);
    } else if (/^\d+\.\s/.test(line)) {
      // Collect numbered list
      const items: string[] = [];
      while (i < lines.length && /^(\d+\.| {3}[a-z]\.)/.test(lines[i])) {
        items.push(lines[i].replace(/^\d+\.\s*/, "").replace(/^ {3}[a-z]\.\s*/, "  "));
        i++;
      }
      elements.push(
        <ol key={`ol-${i}`}>
          {items.map((item, j) => (
            <li key={j}>{formatInline(item)}</li>
          ))}
        </ol>
      );
      continue;
    } else if (line.startsWith("- ")) {
      // Collect bullet list
      const items: string[] = [];
      while (i < lines.length && lines[i].startsWith("- ")) {
        items.push(lines[i].slice(2));
        i++;
      }
      elements.push(
        <ul key={`ul-${i}`}>
          {items.map((item, j) => (
            <li key={j}>{formatInline(item)}</li>
          ))}
        </ul>
      );
      continue;
    } else if (line.trim()) {
      elements.push(<p key={i}>{formatInline(line)}</p>);
    }
    i++;
  }

  return <>{elements}</>;
}

function formatInline(text: string) {
  // Bold **text** and inline code `text`
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith("**") && part.endsWith("**")) {
          return <strong key={i}>{part.slice(2, -2)}</strong>;
        }
        if (part.startsWith("`") && part.endsWith("`")) {
          return <code key={i}>{part.slice(1, -1)}</code>;
        }
        return <span key={i}>{part}</span>;
      })}
    </>
  );
}
