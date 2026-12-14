import { useWorkbench } from "../state/store";

export function SwipeControls() {
  const stack = useWorkbench((s) => s.stack);
  const info = useWorkbench((s) => s.layerInfo);
  const swipe = useWorkbench((s) => s.setSwipe);
  const state = useWorkbench((s) => s.swipe);
  const options = stack.map((item) => ({ id: item.id, title: info[item.id]?.title ?? item.id }));
  const canSwipe = stack.length >= 2;

  return (
    <section className="panel" aria-label="Compare">
      <h2>Compare</h2>
      <label>
        <input
          type="checkbox"
          disabled={!canSwipe}
          checked={state.enabled}
          onChange={(e) =>
            swipe({
              enabled: e.target.checked,
              left: state.left ?? options[0]?.id,
              right: state.right ?? options[1]?.id,
            })
          }
        />{" "}
        Swipe between two layers {canSwipe ? "" : "(add two layers first)"}
      </label>
      {state.enabled && (
        <div className="swipe-pick">
          <label>
            Left
            <select aria-label="Left layer" value={state.left} onChange={(e) => swipe({ left: e.target.value })}>
              {options.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Right
            <select aria-label="Right layer" value={state.right} onChange={(e) => swipe({ right: e.target.value })}>
              {options.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.title}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
    </section>
  );
}
