import { useEffect, useState } from "react";

import { getColormap, type ColormapEntry } from "../api/layerServer";

export function Legend({ colormap, stretch, unit }: { colormap: string; stretch: [number, number]; unit?: string | null }) {
  const [entries, setEntries] = useState<ColormapEntry[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getColormap(colormap, stretch)
      .then((e) => {
        if (!cancelled) {
          setEntries(e);
          setError(false);
        }
      })
      .catch(() => !cancelled && setError(true));
    return () => {
      cancelled = true;
    };
  }, [colormap, stretch]);

  if (error) return <p className="muted">Legend unavailable</p>;
  if (!entries) return null;
  const gradient = entries
    .map((e, i) => `rgba(${e.rgba[0]}, ${e.rgba[1]}, ${e.rgba[2]}, ${e.rgba[3] / 255}) ${(i / (entries.length - 1)) * 100}%`)
    .join(", ");
  return (
    <figure className="legend" data-testid="legend" aria-label={`Legend ${colormap}`}>
      <div className="legend-bar" style={{ background: `linear-gradient(to right, ${gradient})` }} />
      <figcaption>
        <span>{stretch[0]}</span>
        <span>{unit ?? ""}</span>
        <span>{stretch[1]}</span>
      </figcaption>
    </figure>
  );
}
