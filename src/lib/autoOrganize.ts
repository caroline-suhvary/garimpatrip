// Etapa 4a: organização automática por proximidade.
// Regras combinadas:
// - Só entram os passeios (área Passeios & Atrações) que estão nos cards, com endereço.
// - O que já está no calendário fica onde está; os novos ocupam horários e dias livres.
// - A rota de cada dia começa na hospedagem daquela noite (se tiver endereço).
// - Cada passeio ganha dia, horário sugerido e duração sugerida (dá para arrastar depois).
// - Distâncias em linha reta (estimativa). Ilhas e barcos: sem rota por terra (mapa, etapa 4b).
import type { PackageItem } from "@/types";
import type { TimeLimits } from "@/lib/calendar";

export interface AutoChange {
  id: string;
  cal_date: string;
  cal_order: number;
  cal_time: string;
  cal_duration_min: number;
}

export interface AutoPlan {
  changes: AutoChange[];
  /** passeios sem endereço (ficam no card) */
  noAddress: PackageItem[];
  /** passeios que não couberam nos horários livres (ficam no card) */
  noRoom: PackageItem[];
  /** dias que receberam passeios */
  daysUsed: string[];
}

const DAY_START = 9 * 60; // 09:00
const DAY_END = 19 * 60; // 19:00
const ARRIVAL_REST = 90; // depois de chegar ao destino
const DEPARTURE_GAP = 180; // antes de partir do destino
const DEFAULT_FIXED = 60; // item já agendado sem duração
const NEAR_KM = 15; // passeios do mesmo dia ficam a até 15 km um do outro

const d10 = (v?: string | null) => (v ? String(v).slice(0, 10) : "");
const toMin = (t?: string | null) => (t ? +t.slice(0, 2) * 60 + +t.slice(3, 5) : null);
const toTime = (m: number) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}:00`;
const up15 = (m: number) => Math.ceil(m / 15) * 15;
const hasPoint = (i: PackageItem) => i.latitude != null && i.longitude != null && i.address;

interface Pt { lat: number; lon: number }
const pt = (i: PackageItem): Pt => ({ lat: Number(i.latitude), lon: Number(i.longitude) });

export function km(a: Pt, b: Pt): number {
  const R = 6371;
  const dLat = ((b.lat - a.lat) * Math.PI) / 180;
  const dLon = ((b.lon - a.lon) * Math.PI) / 180;
  const s = Math.sin(dLat / 2) ** 2 + Math.cos((a.lat * Math.PI) / 180) * Math.cos((b.lat * Math.PI) / 180) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}

/** Tempo de deslocamento estimado (minutos, múltiplo de 15). */
export function travelMin(a: Pt | null, b: Pt): number {
  if (!a) return 0;
  const d = km(a, b) * 1.3; // linha reta -> ruas
  const speed = d <= 15 ? 25 : 60; // cidade x estrada (km/h)
  return up15(10 + (d / speed) * 60);
}

const THEME_PARK = /(disney|magic kingdom|epcot|hollywood studios|animal kingdom|universal|islands of adventure|volcano bay|epic universe|seaworld|sea world|busch gardens|legoland|aquatica|typhoon lagoon|blizzard beach|beto carrero|hopi hari|parque tem[aá]tico|theme park|six flags|port ?aventura|europa.?park|disneyland|thermas dos laranjais|beach park|wet.?n.?wild)/i;

/** Duração sugerida pelo tipo do passeio (minutos, uma das opções do lápis). */
export function suggestDuration(i: PackageItem): number {
  if (i.cal_duration_min) return i.cal_duration_min;
  const t = `${i.title} ${i.notes ?? ""}`;
  if (/(disney springs|citywalk|city walk)/i.test(t)) return 180; // compras e restaurantes, não é parque
  if (THEME_PARK.test(t)) return 480;
  if (/(museu|museum|museo|galeria|gallery|pinacoteca|aqu[aá]rio|aquarium|zool[oó]gico|zoo)/i.test(t)) return 120;
  if (/(trilha|trail|cachoeira|waterfall|praia|beach|playa|ilha|island|passeio de barco|boat|parque|park|jardim|garden|bot[aâ]nico|vin[ií]cola|winery|tour)/i.test(t)) return 180;
  if (/(mirante|viewpoint|igreja|church|catedral|cathedral|bas[ií]lica|monumento|monument|pra[cç]a|square|est[aá]tua|statue|feira|mercado|market|rua |street)/i.test(t)) return 60;
  return 90;
}

/** Hospedagem da noite do dia (check-in <= dia < check-out); no último dia, a do check-out. */
function hotelFor(items: PackageItem[], date: string): Pt | null {
  const hotels = items.filter((i) => i.category_id === 2 && hasPoint(i));
  const night = hotels.find((h) => d10(h.start_at) && d10(h.end_at) && d10(h.start_at) <= date && date < d10(h.end_at));
  const out = night ?? hotels.find((h) => d10(h.end_at) === date) ?? hotels[0];
  return out ? pt(out) : null;
}

interface DaySlot {
  date: string;
  start: number;
  end: number;
  hotel: Pt | null;
  /** intervalos ocupados por itens com horário */
  busy: [number, number][];
  /** minutos já usados por itens sem horário */
  untimed: number;
  maxOrder: number;
  /** já tem parque temático (dia cheio) */
  full: boolean;
}

function buildDays(items: PackageItem[], days: string[], limits: (d: string) => TimeLimits): DaySlot[] {
  return days.map((date) => {
    const lim = limits(date);
    const start = Math.max(DAY_START, lim.min ? up15(toMin(lim.min)! + ARRIVAL_REST) : DAY_START);
    const end = Math.min(DAY_END, lim.max ? toMin(lim.max)! - DEPARTURE_GAP : DAY_END);
    const placed = items.filter((i) => d10(i.cal_date) === date);
    const busy: [number, number][] = [];
    let untimed = 0;
    let full = false;
    placed.forEach((i) => {
      const dur = i.cal_duration_min || (i.category_id === 3 ? suggestDuration(i) : DEFAULT_FIXED);
      const t = toMin(i.cal_time);
      if (t !== null) busy.push([t, t + dur]);
      else untimed += dur;
      if (dur >= 360) full = true;
    });
    busy.sort((a, b) => a[0] - b[0]);
    const maxOrder = placed.reduce((m, i) => Math.max(m, i.cal_order ?? 0), 0);
    return { date, start, end, hotel: hotelFor(items, date), busy, untimed, maxOrder, full };
  });
}

/** Primeiro horário >= from em que [t, t+dur] não bate com nada ocupado. */
function firstFree(day: DaySlot, from: number, dur: number): number | null {
  let t = up15(from);
  for (const [a, b] of day.busy) {
    if (t + dur <= a) break;
    if (t < b) t = up15(b + 15);
  }
  return t + dur <= day.end ? t : null;
}

const freeMinutes = (day: DaySlot) =>
  Math.max(0, day.end - day.start - day.untimed - day.busy.reduce((s, [a, b]) => s + Math.max(0, Math.min(b, day.end) - Math.max(a, day.start)), 0));

/** Ordem de visita: sempre o mais próximo do ponto anterior, saindo da hospedagem. */
function routeOrder(list: PackageItem[], start: Pt | null): PackageItem[] {
  const rest = [...list];
  const out: PackageItem[] = [];
  let cur = start ?? (rest.length ? pt(rest[0]) : null);
  while (rest.length) {
    let best = 0;
    rest.forEach((i, n) => { if (cur && km(cur, pt(i)) < km(cur, pt(rest[best]))) best = n; });
    const [next] = rest.splice(best, 1);
    out.push(next);
    cur = pt(next);
  }
  return out;
}

/** Tenta encaixar os passeios no dia, na ordem dada. Devolve os que entraram. */
function schedule(day: DaySlot, list: PackageItem[]): AutoChange[] {
  const out: AutoChange[] = [];
  let cursor = day.start;
  let prev: Pt | null = day.hotel;
  for (const i of routeOrder(list, day.hotel)) {
    const dur = suggestDuration(i);
    const t = firstFree(day, cursor + travelMin(prev, pt(i)), dur);
    if (t === null) continue;
    day.busy.push([t, t + dur]);
    day.busy.sort((a, b) => a[0] - b[0]);
    day.maxOrder += 1;
    out.push({ id: i.id, cal_date: day.date, cal_order: day.maxOrder, cal_time: toTime(t), cal_duration_min: dur });
    cursor = t + dur;
    prev = pt(i);
  }
  return out;
}

export function planAutoOrganize(items: PackageItem[], days: string[], limits: (d: string) => TimeLimits): AutoPlan {
  const pending = items.filter((i) => i.category_id === 3 && !i.cal_date);
  const noAddress = pending.filter((i) => !hasPoint(i));
  let pool = pending.filter((i) => hasPoint(i));
  const slots = buildDays(items, days, limits).filter((d) => d.end - d.start >= 60);
  const changes: AutoChange[] = [];
  const take = (got: AutoChange[]) => {
    const ids = new Set(got.map((c) => c.id));
    pool = pool.filter((i) => !ids.has(i.id));
    changes.push(...got);
  };

  // 1) Parques temáticos: um por dia livre (sem outro parque), do dia mais vazio para o mais cheio
  const parks = pool.filter((i) => suggestDuration(i) >= 360);
  for (const park of parks) {
    const day = slots
      .filter((d) => !d.full && freeMinutes(d) >= suggestDuration(park))
      .sort((a, b) => freeMinutes(b) - freeMinutes(a))[0];
    if (!day) continue;
    const got = schedule(day, [park]);
    if (got.length) day.full = true;
    take(got);
  }

  // 2) Demais passeios: grupos por proximidade, um grupo por dia, espalhando pelos dias livres
  const open = () => slots.filter((d) => !d.full && freeMinutes(d) >= 60);
  let guard = 0;
  while (pool.length && open().length && guard++ < 200) {
    const targets = open().sort((a, b) => freeMinutes(b) - freeMinutes(a) || a.date.localeCompare(b.date));
    const perDay = Math.max(1, Math.ceil(pool.length / targets.length));
    let placedThisRound = 0;
    for (const day of targets) {
      if (!pool.length) break;
      const center = day.hotel ?? pt(pool[0]);
      // semente: o passeio mais distante da hospedagem; depois os mais próximos dele
      const seed = [...pool].sort((a, b) => km(center, pt(b)) - km(center, pt(a)))[0];
      const group = [...pool]
        .filter((i) => i === seed || km(pt(seed), pt(i)) <= NEAR_KM)
        .sort((a, b) => km(pt(seed), pt(a)) - km(pt(seed), pt(b)))
        .slice(0, perDay);
      const got = schedule(day, group);
      placedThisRound += got.length;
      take(got);
    }
    if (placedThisRound === 0) break;
  }

  const daysUsed = Array.from(new Set(changes.map((c) => c.cal_date))).sort();
  return { changes, noAddress, noRoom: pool, daysUsed };
}
