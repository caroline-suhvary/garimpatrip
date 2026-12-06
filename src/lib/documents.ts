// Etapa 3b (documentos): documentos do Checklist (nome + checkbox "na bolsa").
// Ficam em package_items (área Checklist, category_id 10) com meta_details.kind = "documento".
import type { PackageItem } from '@/types';

export interface DefaultDocument {
  key: string;
  label: string;
  /** Só faz sentido em viagem internacional (fica opaco em viagem nacional). */
  internationalOnly?: boolean;
}

export const DEFAULT_DOCUMENTS: DefaultDocument[] = [
  { key: 'passaporte', label: 'Passaporte', internationalOnly: true },
  { key: 'rg', label: 'RG' },
  { key: 'cnh', label: 'CNH' },
  { key: 'cnh_internacional', label: 'CNH internacional (PID)', internationalOnly: true },
  { key: 'visto', label: 'Visto do país de destino', internationalOnly: true },
  { key: 'febre_amarela', label: 'Certificado de vacina contra febre amarela' },
];

export const CUSTOM_DOC_KEY = 'outro';

const metaOf = (i: Pick<PackageItem, 'meta_details'>) => (i.meta_details ?? {}) as Record<string, unknown>;

export function isDocItem(i: Pick<PackageItem, 'category_id' | 'meta_details'>): boolean {
  return i.category_id === 10 && metaOf(i).kind === 'documento';
}

export function docKeyOf(i: Pick<PackageItem, 'meta_details'>): string {
  return String(metaOf(i).doc_key ?? CUSTOM_DOC_KEY);
}

export function isDocHidden(i: Pick<PackageItem, 'meta_details'>): boolean {
  return metaOf(i).hidden === true;
}

/** "Na bolsa" = status pago (o mesmo campo das tarefas, sem coluna nova). */
export function isPacked(i?: Pick<PackageItem, 'status'> | null): boolean {
  return i?.status === 'pago';
}
