'use client';
// Uma linha editável do pacote: status, custos, local e exclusão.
// Etapa 1b: Transporte (área 1) marcado como Ida/Volta tem saída e chegada;
// Hospedagem (área 2) tem check-in e check-out.
import React, { useState } from 'react';
import { ExternalLink, Trash2 } from 'lucide-react';
import { parseMoney } from '@/lib/format';
import type { PackageItem, PackageStatus, TripLeg } from '@/types';
import styles from '@/styles/Package.module.css';
import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';

interface Props {
  item: PackageItem;
  onUpdate: (id: string, patch: Partial<PackageItem>) => void;
  onDelete: (id: string) => void;
}

const toText = (n: number | null) => (n === null || n === undefined ? '' : String(n).replace('.', ','));
/** "2026-12-10T08:30:00" -> "2026-12-10T08:30" (campo data e hora) */
const toDateTimeInput = (v?: string | null) => (v ? v.replace(' ', 'T').slice(0, 16) : '');
/** "2026-12-10T00:00:00" -> "2026-12-10" (campo só data) */
const toDateInput = (v?: string | null) => (v ? v.slice(0, 10) : '');

export function PackageItemRow({ item, onUpdate, onDelete }: Props) {
  const [estimated, setEstimated] = useState(toText(item.estimated_cost));
  const [finalCost, setFinalCost] = useState(toText(item.final_cost));

  const isTransport = item.category_id === 1;
  const isHotel = item.category_id === 2;
  const toInput = isHotel ? toDateInput : toDateTimeInput;
  const [startAt, setStartAt] = useState(toInput(item.start_at));
  const [endAt, setEndAt] = useState(toInput(item.end_at));

  /** Converte o valor do campo para o formato gravado no banco (ou null se vazio). */
  const toDb = (v: string) => (!v ? null : isHotel ? `${v}T00:00:00` : `${v}:00`);

  const saveStart = () => {
    const value = toDb(startAt);
    if (value !== (item.start_at ?? null)) onUpdate(item.id, { start_at: value });
  };
  const saveEnd = () => {
    const value = toDb(endAt);
    if (value !== (item.end_at ?? null)) onUpdate(item.id, { end_at: value });
  };

  return (
    <div className={styles.item}>
      <div className={styles.itemMain}>
        <span className={styles.itemTitle}>{item.title}</span>
        {item.external_url && (
          <a href={item.external_url} target="_blank" rel="noopener noreferrer" className={styles.itemLink} aria-label="Abrir no parceiro">
            <ExternalLink size={12} />
          </a>
        )}
      </div>
      <div className={styles.itemLocation}><LocationAutocomplete value={item.address} onSelect={(place) => onUpdate(item.id, place)} /></div>

      {isTransport && (
        <div className={styles.itemDates}>
          <label className={styles.dateField}>
            <span>Trecho</span>
            <select
              className="gt-input"
              value={item.trip_leg ?? ''}
              onChange={(e) => onUpdate(item.id, { trip_leg: (e.target.value || null) as TripLeg | null })}
            >
              <option value="">Outro trecho</option>
              <option value="ida">Ida (até o destino)</option>
              <option value="volta">Volta (saindo do destino)</option>
            </select>
          </label>
          {item.trip_leg ? (
            <>
              <label className={styles.dateField}>
                <span>Saída</span>
                <input type="datetime-local" className="gt-input" value={startAt} onChange={(e) => setStartAt(e.target.value)} onBlur={saveStart} />
              </label>
              <label className={styles.dateField}>
                <span>Chegada</span>
                <input type="datetime-local" className="gt-input" value={endAt} onChange={(e) => setEndAt(e.target.value)} onBlur={saveEnd} />
              </label>
            </>
          ) : (
            <span className={styles.dateHint}>Marque como Ida ou Volta para informar data e hora.</span>
          )}
        </div>
      )}

      {isHotel && (
        <div className={styles.itemDates}>
          <label className={styles.dateField}>
            <span>Check-in</span>
            <input type="date" className="gt-input" value={startAt} onChange={(e) => setStartAt(e.target.value)} onBlur={saveStart} />
          </label>
          <label className={styles.dateField}>
            <span>Check-out</span>
            <input type="date" className="gt-input" value={endAt} onChange={(e) => setEndAt(e.target.value)} onBlur={saveEnd} />
          </label>
        </div>
      )}

      <div className={styles.itemControls}>
        <select
          className={`gt-input ${styles.statusSelect} ${styles[`status_${item.status}`]}`}
          value={item.status}
          onChange={(e) => onUpdate(item.id, { status: e.target.value as PackageStatus })}
          aria-label="Status"
        >
          <option value="planejado">Planejado</option>
          <option value="reservado">Reservado</option>
          <option value="pago">Pago</option>
        </select>
        <input
          className={`gt-input ${styles.costInput}`}
          value={estimated}
          inputMode="decimal"
          placeholder="Orçado (R$)"
          title="Valor orçado / previsto (R$)"
          onChange={(e) => setEstimated(e.target.value)}
          onBlur={() => onUpdate(item.id, { estimated_cost: parseMoney(estimated) ?? 0 })}
        />
        <input
          className={`gt-input ${styles.costInput}`}
          value={finalCost}
          inputMode="decimal"
          placeholder="Pago (R$)"
          title="Valor efetivamente pago (R$)"
          onChange={(e) => setFinalCost(e.target.value)}
          onBlur={() => onUpdate(item.id, { final_cost: parseMoney(finalCost) })}
        />
        <button type="button" className="gt-btn gt-btn-danger gt-btn-sm" onClick={() => onDelete(item.id)} aria-label="Excluir item">
          <Trash2 size={13} />
        </button>
      </div>
    </div>
  );
}
