import { providerById } from "../map/basemaps";
import { useWorkbench } from "../state/store";

export function AttributionFooter() {
  const stack = useWorkbench((s) => s.stack);
  const info = useWorkbench((s) => s.layerInfo);
  const basemap = useWorkbench((s) => s.basemap);
  const visible = stack.filter((item) => item.visible).map((item) => info[item.id]).filter(Boolean);
  const basemapAttribution =
    basemap.provider === "custom" ? `Basemap: ${basemap.customUrl}` : providerById(basemap.provider)?.attribution;
  const seen = new Set<string>();
  return (
    <footer className="attribution" role="contentinfo" aria-label="Attribution">
      {visible.map((layer) => {
        const text = layer.attribution ?? layer.title;
        if (seen.has(text)) return null;
        seen.add(text);
        return (
          <span key={layer.id} data-testid="attribution-item">
            {layer.attribution_url ? (
              <a href={layer.attribution_url} target="_blank" rel="noreferrer">
                {text}
              </a>
            ) : (
              text
            )}
            {layer.licence ? ` (${layer.licence})` : ""}
          </span>
        );
      })}
      {basemapAttribution && <span>{basemapAttribution}</span>}
    </footer>
  );
}
