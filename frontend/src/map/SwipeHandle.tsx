import { useRef } from "react";

import { useWorkbench } from "../state/store";

/** Draggable vertical divider for swipe comparison. */
export function SwipeHandle() {
  const position = useWorkbench((s) => s.swipe.position);
  const setSwipe = useWorkbench((s) => s.setSwipe);
  const dragging = useRef(false);

  const onPointerMove = (event: React.PointerEvent<HTMLDivElement>) => {
    if (!dragging.current) return;
    const parent = event.currentTarget.parentElement!.getBoundingClientRect();
    const fraction = (event.clientX - parent.left) / parent.width;
    setSwipe({ position: Math.min(0.98, Math.max(0.02, fraction)) });
  };

  return (
    <div
      className="swipe-handle"
      data-testid="swipe-handle"
      role="slider"
      aria-label="Swipe divider"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(position * 100)}
      tabIndex={0}
      style={{ left: `${position * 100}%` }}
      onPointerDown={(e) => {
        dragging.current = true;
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={onPointerMove}
      onPointerUp={() => (dragging.current = false)}
      onKeyDown={(e) => {
        if (e.key === "ArrowLeft") setSwipe({ position: Math.max(0.02, position - 0.02) });
        if (e.key === "ArrowRight") setSwipe({ position: Math.min(0.98, position + 0.02) });
      }}
    >
      <span className="swipe-grip">⇔</span>
    </div>
  );
}
