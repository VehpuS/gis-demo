import type { TimeDimension } from "../api/layerServer";

const DAY = 86_400_000;

function parseDate(text: string): number {
  const value = Date.parse(text.length === 10 ? `${text}T00:00:00Z` : text);
  if (Number.isNaN(value)) throw new Error(`Bad date ${text}`);
  return value;
}

/** Step in milliseconds for simple ISO 8601 periods (P1D, P8D, PT1H, P1M ~ 30 days, P1Y ~ 365). */
export function periodMs(period: string): number {
  const m = /^P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$/.exec(period);
  if (!m) return DAY;
  const [, y, mo, d, h, mi] = m.map((v) => Number(v ?? 0));
  return y * 365 * DAY + mo * 30 * DAY + d * DAY + h * 3_600_000 + mi * 60_000 || DAY;
}

function format(ms: number, dateOnly: boolean): string {
  const iso = new Date(ms).toISOString();
  return dateOnly ? iso.slice(0, 10) : iso.replace(".000Z", "Z");
}

/**
 * Expand a time dimension into the discrete instants a slider can step through, newest last.
 * Intervals keep their most recent ``cap`` steps so long daily archives stay responsive.
 */
export function expandTimes(dim: TimeDimension, cap = 3660): string[] {
  const out: string[] = [];
  for (const value of dim.values) {
    const parts = value.split("/");
    if (parts.length >= 2) {
      const dateOnly = parts[0].length === 10;
      const start = parseDate(parts[0]);
      const end = parseDate(parts[1]);
      const step = periodMs(parts[2] ?? "P1D");
      const first = Math.max(start, end - (cap - 1) * step);
      for (let t = first; t <= end; t += step) out.push(format(t, dateOnly));
    } else {
      out.push(...value.split(",").map((v) => v.trim()).filter(Boolean));
    }
  }
  const unique = [...new Set(out)].sort();
  return unique.slice(-cap);
}

export function defaultTime(dim: TimeDimension): string | undefined {
  if (dim.default) return dim.default;
  const all = expandTimes(dim, 1);
  return all[all.length - 1];
}
