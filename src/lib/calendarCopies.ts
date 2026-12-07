// Etapa 4c: cópias de cardzinhos no calendário (ex.: o mesmo restaurante em dois dias,
// o carro alugado em vários dias). As cópias ficam guardadas em meta_details.cal_copies
// do item original, sem tabela nova no banco. Elas não aparecem nos cards das áreas
// e não somam no orçamento: existem só no calendário (dias ou bandeja).
import type { PackageItem } from "@/types";

export interface CalCopy {
  /** identificador curto da cópia */
  cid: string;
  date: string | null;
  order: number | null;
  time: string | null;
  dur: number | null;
  note: string | null;
}

/** Mudança de posição no calendário (mesmo formato do calendário semanal). */
export interface CopyChange {
  id: string;
  cal_date: string | null;
  cal_order: number | null;
  cal_time?: string | null;
  cal_duration_min?: number | null;
}

const SEP = "~c~";
const meta = (i: Pick<PackageItem, "meta_details">) => (i.meta_details ?? {}) as Record<string, unknown>;

export const copyId = (parentId: string, cid: string) => `${parentId}${SEP}${cid}`;
export const isCopyId = (id: string) => id.includes(SEP);
export function splitCopyId(id: string): { parentId: string; cid: string } | null {
  const n = id.indexOf(SEP);
  return n < 0 ? null : { parentId: id.slice(0, n), cid: id.slice(n + SEP.length) };
}
export const isCopy = (i: Pick<PackageItem, "id">) => isCopyId(i.id);
/** id do item original (para cópias) ou o próprio id */
export const originalId = (id: string) => splitCopyId(id)?.parentId ?? id;

export function copiesOf(i: Pick<PackageItem, "meta_details">): CalCopy[] {
  const raw = meta(i).cal_copies;
  if (!Array.isArray(raw)) return [];
  return raw
    .filter((c): c is Record<string, unknown> => Boolean(c) && typeof c === "object" && typeof (c as Record<string, unknown>).cid === "string")
    .map((c) => ({
      cid: String(c.cid),
      date: typeof c.date === "string" && c.date ? c.date.slice(0, 10) : null,
      order: typeof c.order === "number" ? c.order : null,
      time: typeof c.time === "string" && c.time ? c.time : null,
      dur: typeof c.dur === "number" ? c.dur : null,
      note: typeof c.note === "string" && c.note ? c.note : null,
    }));
}

export const newCid = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;

/** Item "virtual" que representa a cópia no calendário. */
export function copyAsItem(parent: PackageItem, c: CalCopy): PackageItem {
  const { cal_copies: _drop, ...rest } = meta(parent);
  return {
    ...parent,
    id: copyId(parent.id, c.cid),
    cal_date: c.date,
    cal_order: c.order,
    cal_time: c.time,
    cal_duration_min: c.dur,
    meta_details: { ...rest, cal_note: c.note, copy_of: parent.id },
  };
}

/** Itens do calendário: os itens originais + as cópias de cada um. */
export function withCalendarCopies(items: PackageItem[]): PackageItem[] {
  const out: PackageItem[] = [];
  for (const i of items) {
    out.push(i);
    for (const c of copiesOf(i)) out.push(copyAsItem(i, c));
  }
  return out;
}

/** Aplica mudanças (só as de cópias) e devolve o novo cal_copies de cada item original alterado. */
export function applyCopyChanges(items: PackageItem[], changes: CopyChange[]): Map<string, CalCopy[]> {
  const out = new Map<string, CalCopy[]>();
  for (const ch of changes) {
    const ref = splitCopyId(ch.id);
    if (!ref) continue;
    const parent = items.find((i) => i.id === ref.parentId);
    if (!parent) continue;
    const list = out.get(ref.parentId) ?? copiesOf(parent);
    const k = list.findIndex((c) => c.cid === ref.cid);
    if (k < 0) continue;
    const cur = list[k];
    list[k] = {
      ...cur,
      date: ch.cal_date ? String(ch.cal_date).slice(0, 10) : null,
      order: ch.cal_order ?? null,
      time: "cal_time" in ch ? ch.cal_time ?? null : ch.cal_date ? cur.time : null,
      dur: "cal_duration_min" in ch ? ch.cal_duration_min ?? null : ch.cal_date ? cur.dur : null,
    };
    out.set(ref.parentId, list);
  }
  return out;
}

/** meta_details do item original com a nova lista de cópias. */
export function metaWithCopies(parent: PackageItem, list: CalCopy[]): Record<string, unknown> {
  const m = { ...meta(parent) };
  if (list.length) m.cal_copies = list;
  else delete m.cal_copies;
  return m;
}
