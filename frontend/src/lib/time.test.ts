import { defaultTime, expandTimes, periodMs } from "./time";

test("expands daily intervals and keeps the newest steps", () => {
  const steps = expandTimes({ values: ["2024-10-25/2024-10-30/P1D"] });
  expect(steps).toEqual(["2024-10-25", "2024-10-26", "2024-10-27", "2024-10-28", "2024-10-29", "2024-10-30"]);
  expect(expandTimes({ values: ["2000-01-01/2024-10-30/P1D"] }, 3)).toEqual(["2024-10-28", "2024-10-29", "2024-10-30"]);
});

test("lists and mixed values are sorted and unique", () => {
  expect(expandTimes({ values: ["2022-01-01", "2018-01-01,2020-01-01", "2022-01-01"] })).toEqual([
    "2018-01-01",
    "2020-01-01",
    "2022-01-01",
  ]);
});

test("periods and defaults", () => {
  expect(periodMs("P8D")).toBe(8 * 86_400_000);
  expect(periodMs("PT1H")).toBe(3_600_000);
  expect(defaultTime({ values: ["2024-01-01/2024-02-01/P1D"] })).toBe("2024-02-01");
  expect(defaultTime({ values: ["2024-01-01"], default: "2023-12-31" })).toBe("2023-12-31");
});
