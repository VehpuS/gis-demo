import { useState } from "react";

import { importLayers, registerSource, type SourceInfo } from "../api/layerServer";

export interface AddSourceDialogProps {
  onClose: () => void;
  onImported: (ids: string[]) => void;
}

export function AddSourceDialog({ onClose, onImported }: AddSourceDialogProps) {
  const [url, setUrl] = useState("");
  const [kind, setKind] = useState<"" | "wms" | "wmts">("");
  const [licence, setLicence] = useState("");
  const [attribution, setAttribution] = useState("");
  const [source, setSource] = useState<SourceInfo | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const preview = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const info = await registerSource({
        url,
        kind: kind || undefined,
        licence: licence || undefined,
        attribution: attribution || undefined,
      });
      setSource(info);
      setSelected(new Set());
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const doImport = async () => {
    if (!source) return;
    setBusy(true);
    setError(null);
    try {
      const layers = await importLayers(source.id, [...selected]);
      onImported(layers.map((l) => l.id));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const toggle = (name: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });

  return (
    <div className="dialog-backdrop">
      <div role="dialog" aria-modal="true" aria-label="Add a WMS or WMTS source" className="dialog">
        <h2>Add a WMS or WMTS source</h2>
        <form onSubmit={preview}>
          <label>
            Capabilities URL
            <input
              type="url"
              required
              value={url}
              placeholder="https://example.org/wms"
              onChange={(e) => setUrl(e.target.value)}
            />
          </label>
          <label>
            Service type
            <select value={kind} onChange={(e) => setKind(e.target.value as "" | "wms" | "wmts")}>
              <option value="">Detect</option>
              <option value="wms">WMS</option>
              <option value="wmts">WMTS</option>
            </select>
          </label>
          <label>
            Licence (if the service does not state one)
            <input value={licence} onChange={(e) => setLicence(e.target.value)} />
          </label>
          <label>
            Attribution (if the service does not state one)
            <input value={attribution} onChange={(e) => setAttribution(e.target.value)} />
          </label>
          <div className="actions">
            <button type="submit" disabled={busy || !url}>
              {busy && !source ? "Loading…" : "Preview layers"}
            </button>
            <button type="button" onClick={onClose}>
              Cancel
            </button>
          </div>
        </form>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {source && (
          <div className="preview">
            <h3>
              {source.title} <span className="muted">({source.kind.toUpperCase()})</span>
            </h3>
            <p className="muted">
              {source.licence} · {source.attribution}
            </p>
            <ul className="preview-list">
              {source.layers.map((layer) => (
                <li key={layer.name}>
                  <label>
                    <input
                      type="checkbox"
                      disabled={layer.imported}
                      checked={layer.imported || selected.has(layer.name)}
                      onChange={() => toggle(layer.name)}
                    />{" "}
                    {layer.title} {layer.has_time && <span className="badge">time</span>}
                    {layer.imported && <span className="muted"> (in catalog)</span>}
                  </label>
                </li>
              ))}
            </ul>
            <button type="button" disabled={busy || selected.size === 0} onClick={doImport}>
              Import {selected.size || ""} layer{selected.size === 1 ? "" : "s"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
