// Etapa 2b: detalhes extras dos itens que podem ir ao calendário
// (Passeios, Deslocamento local, Alimentação e Dicas & Guias).
// Os tipos de deslocamento e o endereço de destino ficam em meta_details,
// sem coluna nova no banco.
import type { PackageItem } from "@/types";
import { CALENDAR_CATEGORY_IDS } from "@/lib/categories";

export type TransportKind = "carro" | "transfer" | "app" | "passe" | "outro";

export interface KindOption {
  value: TransportKind;
  label: string;
  /** Texto de exemplo do campo nome */
  example: string;
  /** Rótulo do endereço principal (null = este tipo não tem endereço) */
  addressLabel: string | null;
  /** Rótulo do segundo endereço (destino / devolução), se existir */
  destLabel?: string;
}

export const TRANSPORT_KINDS: KindOption[] = [
  { value: "carro", label: "Aluguel de carro", example: "Ex.: Localiza, retirada no aeroporto", addressLabel: "Endereço de retirada", destLabel: "Endereço de devolução (se for outro)" },
  { value: "transfer", label: "Transfer", example: "Ex.: Transfer aeroporto → hotel", addressLabel: "Origem", destLabel: "Destino" },
  { value: "app", label: "Uber / táxi", example: "Ex.: Uber até o Pelourinho", addressLabel: "Origem", destLabel: "Destino" },
  { value: "passe", label: "Passe de metrô / cartão de transporte", example: "Ex.: Bilhete Único, 7 dias", addressLabel: null },
  { value: "outro", label: "Outro", example: "Ex.: Balsa para a ilha", addressLabel: "Endereço" },
];

export function kindOf(item: Pick<PackageItem, "meta_details">): TransportKind | null {
  const k = item.meta_details && (item.meta_details as Record<string, unknown>).kind;
  return typeof k === "string" && TRANSPORT_KINDS.some((o) => o.value === k) ? (k as TransportKind) : null;
}

export function kindOption(kind: TransportKind | null): KindOption | undefined {
  return TRANSPORT_KINDS.find((o) => o.value === kind);
}

export interface DestPlace {
  address: string;
  latitude: number;
  longitude: number;
}

export function destOf(item: Pick<PackageItem, "meta_details">): DestPlace | null {
  const m = (item.meta_details || {}) as Record<string, unknown>;
  if (typeof m.dest_address !== "string" || !m.dest_address) return null;
  return { address: m.dest_address, latitude: Number(m.dest_lat), longitude: Number(m.dest_lon) };
}

/** Texto e exemplos de cada área com detalhes. */
export const AREA_FORM_TEXT: Record<number, { name: string; address: string }> = {
  3: { name: "Nome da atração (ex.: Cristo Redentor)", address: "Endereço da atração" },
  4: { name: "Descrição do deslocamento", address: "Endereço" },
  5: { name: "Nome (ex.: Seguro viagem, chip de internet)", address: "Endereço (se for um lugar)" }, // Etapa 3c
  6: { name: "Restaurante, café ou bar (ex.: Casa da Feijoada)", address: "Endereço do restaurante" },
  11: { name: "Título da dica ou guia", address: "Endereço (se for um lugar)" },
};

export function hasDetails(categoryId: number): boolean {
  return CALENDAR_CATEGORY_IDS.includes(categoryId);
}

/** O item tem o necessário para ir ao calendário? (regra: precisa de endereço) */
export function calendarBlocker(item: PackageItem): string | null {
  if (!hasDetails(item.category_id)) return null;
  if (item.category_id === 4 && kindOf(item) === "passe") return "Passe de transporte fica fora do calendário (só entra no orçamento).";
  if (!item.address || item.latitude == null || item.longitude == null) return "Falta o endereço para inserir no calendário.";
  return null;
}

/** Link digitado sem http(s) ganha https:// na frente. Vazio vira null. */
export function normalizeUrl(v: string): string | null {
  const t = v.trim();
  if (!t) return null;
  return /^https?:\/\//i.test(t) ? t : `https://${t}`;
}
