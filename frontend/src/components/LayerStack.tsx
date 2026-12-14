import { COLORMAPS } from "../api/layerServer";
import { useWorkbench, type StackItem } from "../state/store";
import { Legend } from "./Legend";
import { TimeControl } from "./TimeControl";

function StackRow({ item, index, count }: { item: StackItem; index: number; count: number }) {
  const info = useWorkbench((s) => s.layerInfo[item.id]);
  const { updateLayer, removeLayer, moveLayer } = useWorkbench.getState();
  const title = info?.title ?? item.id;
  const isValueLayer = info?.source_kind === "terracotta";

  return (
    <li className="stack-item" data-testid="stack-item">
      <div className="row">
        <input
          type="checkbox"
          aria-label={`Show ${title}`}
          checked={item.visible}
          onChange={(e) => updateLayer(item.id, { visible: e.target.checked })}
        />
        <span className="stack-title" title={item.id}>
          {title}
        </span>
        <button type="button" aria-label={`Move ${title} up`} disabled={index === 0} onClick={() => moveLayer(item.id, -1)}>
          ↑
        </button>
        <button
          type="button"
          aria-label={`Move ${title} down`}
          disabled={index === count - 1}
          onClick={() => moveLayer(item.id, 1)}
        >
          ↓
        </button>
        <button type="button" aria-label={`Remove ${title}`} onClick={() => removeLayer(item.id)}>
          ✕
        </button>
      </div>
      <label className="inline">
        Opacity
        <input
          type="range"
          aria-label={`Opacity of ${title}`}
          min={0}
          max={1}
          step={0.05}
          value={item.opacity}
          onChange={(e) => updateLayer(item.id, { opacity: Number(e.target.value) })}
        />
      </label>
      {info?.time && (
        <TimeControl
          dimension={info.time}
          value={item.time}
          label={title}
          onChange={(time) => updateLayer(item.id, { time })}
        />
      )}
      {info && info.styles.length > 1 && (
        <label className="inline">
          Style
          <select value={item.style ?? info.styles[0]} onChange={(e) => updateLayer(item.id, { style: e.target.value })}>
            {info.styles.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
      )}
      {isValueLayer && item.colormap && (
        <div className="styling">
          <label className="inline">
            Colormap
            <select
              aria-label={`Colormap of ${title}`}
              value={item.colormap}
              onChange={(e) => updateLayer(item.id, { colormap: e.target.value })}
            >
              {COLORMAPS.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          {item.stretch && (
            <div className="stretch">
              <label>
                Min
                <input
                  type="number"
                  aria-label={`Stretch minimum of ${title}`}
                  value={item.stretch[0]}
                  step="any"
                  onChange={(e) => updateLayer(item.id, { stretch: [Number(e.target.value), item.stretch![1]] })}
                />
              </label>
              <label>
                Max
                <input
                  type="number"
                  aria-label={`Stretch maximum of ${title}`}
                  value={item.stretch[1]}
                  step="any"
                  onChange={(e) => updateLayer(item.id, { stretch: [item.stretch![0], Number(e.target.value)] })}
                />
              </label>
            </div>
          )}
          {item.stretch && <Legend colormap={item.colormap} stretch={item.stretch} unit={info?.unit} />}
        </div>
      )}
    </li>
  );
}

export function LayerStack() {
  const stack = useWorkbench((s) => s.stack);
  return (
    <section className="panel" aria-label="Map layers">
      <h2>Map layers</h2>
      {stack.length === 0 ? (
        <p className="muted">Add layers from the catalog.</p>
      ) : (
        <ol className="stack">
          {stack.map((item, i) => (
            <StackRow key={item.id} item={item} index={i} count={stack.length} />
          ))}
        </ol>
      )}
    </section>
  );
}
