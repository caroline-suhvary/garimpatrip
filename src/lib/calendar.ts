// Etapa 2d: dias do calendário e textos de data.
// Os dias vão da chegada ao destino (Ida) até a partida do destino (Volta).
// Sem Ida/Volta, usa as datas do roteiro (as da pesquisa, provisórias).
import type { PackageItem, Trip } from "@/types";
import { getTripWindow } from "@/lib/tripDates";

const WEEKDAYS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const day = (v?: string | null) => (v ? v.slice(0, 10) : null);
const toUtc = (d: string) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10));
const fromUtc = (t: number) => new Date(t).toISOString().slice(0, 10);

/** Limite de dias exibidos (evita datas digitadas erradas gerarem centenas de dias). */
const MAX_DAYS = 60;

export function calendarDays(items: PackageItem[], trip?: Trip | null): string[] {
  const w = getTripWindow(items);
  let first = day(w.arrival);
  let last = day(w.departure);
  if (!first || !last) {
    first = first || day(trip?.start_date);
    last = last || day(trip?.end_date);
  }
  if (!first || !last || last < first) return [];
  const days: string[] = [];
  for (let t = toUtc(first); t <= toUtc(last) && days.length < MAX_DAYS; t += 86400000) days.push(fromUtc(t));
  return days;
}

/** "2027-02-13" -> "Sáb 13/02" */
export function dayLabel(iso?: string | null): string {
  const d = day(iso);
  if (!d) return "";
  const wd = WEEKDAYS[new Date(toUtc(d)).getUTCDay()];
  return `${wd} ${d.slice(8, 10)}/${d.slice(5, 7)}`;
}

/** "09:30:00" -> "09:30" */
export const timeLabel = (v?: string | null) => (v ? v.slice(0, 5) : "");

/** Ordena os itens de um dia: com horário primeiro (pelo horário), depois pela ordem. */
export function sortDayItems(a: PackageItem, b: PackageItem): number {
  const ta = a.cal_time || "99:99";
  const tb = b.cal_time || "99:99";
  return ta.localeCompare(tb) || (a.cal_order ?? 0) - (b.cal_order ?? 0);
}

/** Âncoras do dia (Ida, Volta e hospedagem), só para mostrar no calendário. */
export function anchorsForDay(items: PackageItem[], iso: string): string[] {
  const out: string[] = [];
  items.forEach((i) => {
    if (i.category_id === 1 && i.trip_leg === "ida" && day(i.end_at ?? i.start_at) === iso) {
      const t = timeLabel((i.end_at ?? i.start_at ?? "").slice(11, 16));
      out.push(`Chegada ao destino${t ? ` · ${t}` : ""}`);
    }
    if (i.category_id === 1 && i.trip_leg === "volta" && day(i.start_at) === iso) {
      const t = timeLabel((i.start_at ?? "").slice(11, 16));
      out.push(`Partida do destino${t ? ` · ${t}` : ""}`);
    }
    if (i.category_id === 2 && day(i.start_at) === iso) out.push(`Check-in: ${i.title}`);
    if (i.category_id === 2 && day(i.end_at) === iso) out.push(`Check-out: ${i.title}`);
  });
  return out;
}

// Etapa 2d2: limite de horário no dia da chegada e no dia da partida.
export interface TimeLimits {
  /** Primeiro horário permitido (dia da chegada ao destino) */
  min: string | null;
  /** Último horário permitido (dia da partida do destino) */
  max: string | null;
}

export function timeLimits(items: PackageItem[], date?: string | null): TimeLimits {
  const d = day(date);
  if (!d) return { min: null, max: null };
  const w = getTripWindow(items);
  const min = w.arrival && w.arrival.slice(0, 10) === d && w.arrival.length >= 16 ? w.arrival.slice(11, 16) : null;
  const max = w.departure && w.departure.slice(0, 10) === d && w.departure.length >= 16 ? w.departure.slice(11, 16) : null;
  return { min, max };
}

/** Texto do problema se o horário estiver antes da chegada ou depois da partida. */
export function timeProblemFor(limits: TimeLimits, time?: string | null): string | null {
  if (!time) return null;
  const t = time.slice(0, 5);
  if (limits.min && t < limits.min) return `Antes da chegada ao destino (${limits.min})`;
  if (limits.max && t > limits.max) return `Depois da partida do destino (${limits.max})`;
  return null;
}

// Etapa 2e: semana estilo Roterin (ordem, duração e semanas)
/** Durações oferecidas no lápis do card (minutos). */
export const DURATION_OPTIONS = [15, 30, 45, 60, 90, 120, 150, 180, 240, 300, 360, 480];

/** 90 -> "1h30", 45 -> "45 min", 120 -> "2h" */
export function durationLabel(min?: number | null): string {
  if (!min || min <= 0) return "";
  const h = Math.floor(min / 60);
  const m = min % 60;
  if (h === 0) return `${m} min`;
  return m ? `${h}h${String(m).padStart(2, "0")}` : `${h}h`;
}

/** Horário de término (início + duração), se couber no mesmo dia. */
export function endTimeLabel(time?: string | null, min?: number | null): string {
  if (!time || !min) return "";
  const total = +time.slice(0, 2) * 60 + +time.slice(3, 5) + min;
  if (total >= 24 * 60) return "";
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

/**
 * Ordem dos cards de um dia: a ordem escolhida pela pessoa (arrastar),
 * mas os itens com horário sempre ficam em ordem cronológica entre si.
 */
export function orderDayItems(list: PackageItem[]): PackageItem[] {
  const byOrder = [...list].sort(
    (a, b) => (a.cal_order ?? 9999) - (b.cal_order ?? 9999) || String(a.created_at).localeCompare(String(b.created_at)),
  );
  const slots: number[] = [];
  byOrder.forEach((i, n) => { if (i.cal_time) slots.push(n); });
  const timed = slots.map((n) => byOrder[n]).sort((a, b) => String(a.cal_time).localeCompare(String(b.cal_time)));
  slots.forEach((n, k) => { byOrder[n] = timed[k]; });
  return byOrder;
}

/** Divide os dias da viagem em semanas de até 7 dias (a partir do primeiro dia). */
export function weekChunks(days: string[]): string[][] {
  const out: string[][] = [];
  for (let n = 0; n < days.length; n += 7) out.push(days.slice(n, n + 7));
  return out;
}

// Etapa 2f: visão mensal (estilo Google)
const MONTHS_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];

/** Meses que a viagem atravessa, como "2027-02". */
export function monthsOfTrip(days: string[]): string[] {
  const out: string[] = [];
  days.forEach((d) => {
    const m = d.slice(0, 7);
    if (!out.includes(m)) out.push(m);
  });
  return out;
}

/** "2027-02" -> "Fevereiro de 2027" */
export function monthLabel(ym: string): string {
  const name = MONTHS_PT[+ym.slice(5, 7) - 1] ?? "";
  return `${name.charAt(0).toUpperCase()}${name.slice(1)} de ${ym.slice(0, 4)}`;
}

/** Grade do mês começando no domingo: datas ISO ou null para as casas vazias. */
export function monthGrid(ym: string): (string | null)[] {
  const y = +ym.slice(0, 4);
  const m = +ym.slice(5, 7) - 1;
  const first = new Date(Date.UTC(y, m, 1)).getUTCDay();
  const total = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const cells: (string | null)[] = Array.from({ length: first }, () => null);
  for (let d = 1; d <= total; d++) cells.push(`${ym}-${String(d).padStart(2, "0")}`);
  while (cells.length % 7) cells.push(null);
  return cells;
}

// Etapa 2g: itens do calendário que não cabem mais no período da viagem
/** outside: dia fora do período (voltam para os cards). badTime: dia ok, horário antes da chegada/depois da partida. */
export function calendarConflicts(items: PackageItem[], days: string[]): { outside: PackageItem[]; badTime: PackageItem[] } {
  const valid = new Set(days);
  const outside: PackageItem[] = [];
  const badTime: PackageItem[] = [];
  for (const i of items) {
    const d = day(i.cal_date);
    if (!d) continue;
    if (!valid.has(d)) {
      outside.push(i);
      continue;
    }
    if (i.cal_time && timeProblemFor(timeLimits(items, d), i.cal_time)) badTime.push(i);
  }
  return { outside, badTime };
}
