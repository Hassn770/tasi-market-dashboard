// Tadawul session calendar: Sunday-Thursday, 10:00-15:00 Asia/Riyadh (UTC+3, no DST).

export const RIYADH_TZ = "Asia/Riyadh";
const OPEN_MINUTES = 10 * 60;
const CLOSE_MINUTES = 15 * 60;
const TRADING_DAYS = new Set(["Sun", "Mon", "Tue", "Wed", "Thu"]);

interface RiyadhParts {
  weekday: string;
  minutes: number;
  time: string;
}

export function riyadhParts(date: Date): RiyadhParts {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: RIYADH_TZ,
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "";
  const hour = Number(get("hour"));
  const minute = Number(get("minute"));
  return {
    weekday: get("weekday"),
    minutes: hour * 60 + minute,
    time: `${get("hour")}:${get("minute")}`,
  };
}

export function isMarketOpen(date: Date = new Date()): boolean {
  const { weekday, minutes } = riyadhParts(date);
  return TRADING_DAYS.has(weekday) && minutes >= OPEN_MINUTES && minutes < CLOSE_MINUTES;
}

export function riyadhTime(date: Date = new Date()): string {
  return riyadhParts(date).time;
}
