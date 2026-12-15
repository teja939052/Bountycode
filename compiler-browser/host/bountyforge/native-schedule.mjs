// Conservative scheduling limits simultaneous large native compiler allocations.
// It changes scheduling only; compilation flags and guest isolation are unchanged.
export function conservativeNativeSchedule(navigatorLike) {
  const ua = String(navigatorLike?.userAgent ?? "");
  const ios = /iPhone|iPad|iPod/i.test(ua) ||
    (navigatorLike?.platform === "MacIntel" && Number(navigatorLike?.maxTouchPoints) > 1);
  const webkit = /AppleWebKit/i.test(ua) &&
    !/Chrome\/|Chromium\/|Edg\/|OPR\/|Android/i.test(ua);
  const memory = Number(navigatorLike?.deviceMemory);
  return ios || webkit || (Number.isFinite(memory) && memory > 0 && memory <= 4);
}
