import { useEffect, useState } from "react";

import { listLayers, type CatalogLayer, type SourceKind } from "../api/layerServer";
import { useWorkbench } from "../state/store";
import { AddSourceDialog } from "./AddSourceDialog";

export interface CatalogBrowserProps {
  /** Current map extent, used by "only layers in view". */
  viewBounds: [number, number, number, number] | null;
}

const KINDS: { value: SourceKind | ""; label: string }[] = [
  { value: "", label: "All sources" },
  { value: "terracotta", label: "Terracotta (COG)" },
  { value: "wms", label: "WMS" },
  { value: "wmts", label: "WMTS" },
];

export function CatalogBrowser({ viewBounds }: CatalogBrowserProps) {
  const [q, setQ] = useState("");
  const [kind, setKind] = useState<SourceKind | "">("");
  const [inView, setInView] = useState(false);
  const [hasTime, setHasTime] = useState(false);
  const [layers, setLayers] = useState<CatalogLayer[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const stack = useWorkbench((s) => s.stack);
  const addLayer = useWorkbench((s) => s.addLayer);

  const bbox = inView ? viewBounds : null;
  const bboxKey = bbox?.map((v) => v.toFixed(2)).join(",");

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => {
      listLayers({ q, kind, bbox, hasTime }, controller.signal)
        .then((page) => {
          setLayers(page.layers);
          setTotal(page.total);
          setError(null);
        })
        .catch((err: Error) => {
          if (err.name !== "AbortError") setError(err.message);
        });
    }, 200);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
    // bboxKey stands in for bbox so tiny pans do not refetch
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, kind, bboxKey, hasTime, refresh]);

  return (
    <section className="panel catalog" aria-label="Layer catalog">
      <header className="panel-header">
        <h2>Catalog</h2>
        <button type="button" onClick={() => setAdding(true)}>
          Add source
        </button>
      </header>
      <div className="filters">
        <input
          type="search"
          placeholder="Search layers"
          aria-label="Search layers"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select aria-label="Source kind" value={kind} onChange={(e) => setKind(e.target.value as SourceKind | "")}>
          {KINDS.map((k) => (
            <option key={k.value} value={k.value}>
              {k.label}
            </option>
          ))}
        </select>
        <label>
          <input type="checkbox" checked={inView} onChange={(e) => setInView(e.target.checked)} /> Only
          layers in view
        </label>
        <label>
          <input type="checkbox" checked={hasTime} onChange={(e) => setHasTime(e.target.checked)} /> Has
          time
        </label>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <p className="muted" aria-live="polite">
        {total} layer{total === 1 ? "" : "s"}
      </p>
      <ul className="layer-list">
        {layers.map((layer) => {
          const inStack = stack.some((item) => item.id === layer.id);
          const open = expanded === layer.id;
          return (
            <li key={layer.id} data-testid="catalog-item">
              <div className="row">
                <button
                  type="button"
                  className="link"
                  aria-expanded={open}
                  onClick={() => setExpanded(open ? null : layer.id)}
                >
                  {layer.title}
                </button>
                <span className={`badge badge-${layer.source_kind}`}>{layer.source_kind}</span>
                {layer.time && <span className="badge">time</span>}
                <button
                  type="button"
                  disabled={inStack}
                  aria-label={`Add ${layer.title} to map`}
                  onClick={() => addLayer(layer)}
                >
                  {inStack ? "On map" : "Add"}
                </button>
              </div>
              {open && (
                <dl className="details">
                  {layer.abstract && (
                    <>
                      <dt>About</dt>
                      <dd>{layer.abstract}</dd>
                    </>
                  )}
                  <dt>Source</dt>
                  <dd>
                    {layer.source_kind === "terracotta" ? "Terracotta" : layer.source_id} · <code>{layer.id}</code>
                  </dd>
                  <dt>Licence</dt>
                  <dd>{layer.licence ?? "not stated"}</dd>
                  <dt>Attribution</dt>
                  <dd>
                    {layer.attribution_url ? (
                      <a href={layer.attribution_url} target="_blank" rel="noreferrer">
                        {layer.attribution ?? layer.attribution_url}
                      </a>
                    ) : (
                      (layer.attribution ?? "not stated")
                    )}
                  </dd>
                  {layer.value_min !== null && (
                    <>
                      <dt>Values</dt>
                      <dd>
                        {layer.value_min.toFixed(1)} to {layer.value_max?.toFixed(1)} {layer.unit ?? ""}
                      </dd>
                    </>
                  )}
                  {layer.time && (
                    <>
                      <dt>Time</dt>
                      <dd>{layer.time.values.join(", ")}</dd>
                    </>
                  )}
                </dl>
              )}
            </li>
          );
        })}
      </ul>
      {adding && (
        <AddSourceDialog
          onClose={() => setAdding(false)}
          onImported={() => {
            setAdding(false);
            setRefresh((n) => n + 1);
          }}
        />
      )}
    </section>
  );
}
