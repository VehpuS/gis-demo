import { useMemo } from "react";

import type { TimeDimension } from "../api/layerServer";
import { defaultTime, expandTimes } from "../lib/time";

export function TimeControl({
  dimension,
  value,
  onChange,
  label,
}: {
  dimension: TimeDimension;
  value: string | undefined;
  onChange: (time: string) => void;
  label: string;
}) {
  const steps = useMemo(() => expandTimes(dimension), [dimension]);
  const current = value ?? defaultTime(dimension) ?? steps[steps.length - 1];
  const index = Math.max(0, steps.indexOf(current));
  if (steps.length === 0) return null;
  return (
    <div className="time-control">
      <input
        type="range"
        aria-label={`Time for ${label}`}
        min={0}
        max={steps.length - 1}
        value={index}
        onChange={(e) => onChange(steps[Number(e.target.value)])}
      />
      <output>{current}</output>
    </div>
  );
}
