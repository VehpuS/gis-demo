import { useState } from "react";

import { BASEMAPS, PROVIDER_THEME, loadStyle } from "../map/basemaps";
import { useWorkbench, type BasemapGroup, type BasemapTheme } from "../state/store";

const GROUPS: { id: BasemapGroup; label: string }[] = [
  { id: "labels", label: "Labels" },
  { id: "roads", label: "Roads" },
  { id: "boundaries", label: "Boundaries" },
  { id: "buildings", label: "Buildings" },
];

export function BasemapPanel() {
  const basemap = useWorkbench((s) => s.basemap);
  const setBasemap = useWorkbench((s) => s.setBasemap);
  const setGroup = useWorkbench((s) => s.setBasemapGroup);
  const [customUrl, setCustomUrl] = useState(basemap.customUrl ?? "");
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);

  const applyCustom = async (event: React.FormEvent) => {
    event.preventDefault();
    setChecking(true);
    setError(null);
    try {
      await loadStyle(customUrl);
      setBasemap({ provider: "custom", customUrl });
    } catch (err) {
      setError((err as Error).message); // keep the previous basemap
    } finally {
      setChecking(false);
    }
  };

  return (
    <section className="panel" aria-label="Basemap">
      <h2>Basemap</h2>
      <label>
        Style
        <select
          aria-label="Basemap style"
          value={basemap.provider}
          onChange={(e) =>
            setBasemap({ provider: e.target.value, theme: PROVIDER_THEME[e.target.value] ?? "default" })
          }
        >
          {BASEMAPS.map((b) => (
            <option key={b.id} value={b.id}>
              {b.label}
            </option>
          ))}
          {basemap.provider === "custom" && <option value="custom">Custom style</option>}
        </select>
      </label>
      <fieldset className="groups">
        <legend>Show</legend>
        {GROUPS.map((g) => (
          <label key={g.id}>
            <input
              type="checkbox"
              aria-label={`Basemap ${g.label.toLowerCase()}`}
              checked={basemap.groups[g.id]}
              onChange={(e) => setGroup(g.id, e.target.checked)}
            />{" "}
            {g.label}
          </label>
        ))}
      </fieldset>
      <label className="inline">
        Opacity
        <input
          type="range"
          aria-label="Basemap opacity"
          min={0}
          max={1}
          step={0.05}
          value={basemap.opacity}
          onChange={(e) => setBasemap({ opacity: Number(e.target.value) })}
        />
      </label>
      <label className="inline">
        Theme
        <select
          aria-label="Basemap theme"
          value={basemap.theme}
          onChange={(e) => setBasemap({ theme: e.target.value as BasemapTheme })}
        >
          <option value="default">Original</option>
          <option value="dark">Dark</option>
          <option value="muted">Muted</option>
        </select>
      </label>
      <form className="custom-style" onSubmit={applyCustom}>
        <label>
          Custom MapLibre style URL
          <input type="url" value={customUrl} onChange={(e) => setCustomUrl(e.target.value)} />
        </label>
        <button type="submit" disabled={!customUrl || checking}>
          {checking ? "Checking…" : "Use style"}
        </button>
      </form>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
