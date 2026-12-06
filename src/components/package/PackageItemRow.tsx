'use client';
// Uma linha editável do pacote: status, custos, local e exclusão.
// Etapa 1b: Transporte (área 1) marcado como Ida/Volta tem saída e chegada;
// Hospedagem (área 2) tem check-in e check-out.
import React, { useEffect, useState } from 'react';
import { ExternalLink, Trash2 } from 'lucide-react';
import { parseMoney } from '@/lib/format';
import type { PackageItem, PackageStatus, TripLeg } from '@/types';
import styles from '@/styles/Package.module.css';
import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';
import { ItemDetails } from '@/components/package/ItemDetails'; // Etapa 2b
import { hasDetails } from '@/lib/itemKinds';
import { CalendarControl, type CalendarActions } from '@/components/package/CalendarControl'; // Etapa 2d
import { inBudget } from '@/lib/budget'; // Etapa 3a (checkbox)

interface Props {
  item: PackageItem;
  onUpdate: (id: string, patch: Partial<PackageItem>) => Promise<boolean> | boolean | void;
  onDelete: (id: string) => void;
  /** Etapa 2d: dias da viagem e ações do calendário (só áreas que vão ao calendário) */
  calendar?: CalendarActions;
}

const toText = (n: number | null) => (n === null || n === undefined ? '' : String(n).replace('.', ','));
/** "2026-12-10T08:30:00" -> "2026-12-10T08:30" (campo data e hora) */
const toDateTimeInput = (v?: string | null) => (v ? v.replace(' ', 'T').slice(0, 16) : '');
/** "2026-12-10T00:00:00" -> "2026-12-10" (campo só data) */
const toDateInput = (v?: string | null) => (v ? v.slice(0, 10) : '');

export function PackageItemRow({ item, onUpdate, onDelete, calendar }: Props) {
  const [estimated, setEstimated] = useState(toText(item.estimated_cost));
  const [finalCost, setFinalCost] = useState(toText(item.final_cost));

  const isTransport = item.category_id === 1;
  const isHotel = item.category_id === 2;
  const toInput = isHotel ? toDateInput : toDateTimeInput;
  // Etapa 2d: rótulo do endereço no Transporte Principal
  const isFlight = (item.meta_details as Record<string, unknown> | undefined)?.category_code === 'flight';
  const placeLabel = item.trip_leg === 'ida'
    ? (isFlight ? 'Aeroporto de chegada no destino' : 'Local de chegada no destino')
    : item.trip_leg === 'volta'
      ? (isFlight ? 'Aeroporto de saída do destino' : 'Local de saída do destino')
      : isHotel ? 'Endereço da hospedagem' : 'Endereço (opcional)';
  const [startAt, setStartAt] = useState(toInput(item.start_at));
  const [endAt, setEndAt] = useState(toInput(item.end_at));

  // Etapa 1c3: se a data mudar por regra automática (ex.: chegada apagada), o campo atualiza
  useEffect(() => {
    setStartAt(toInput(item.start_at));
    setEndAt(toInput(item.end_at));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item.start_at, item.end_at]);

  /** Converte o valor do campo para o formato gravado no banco (ou null se vazio). */
  const toDb = (v: string) => (!v ? null : isHotel ? `${v}T00:00:00` : `${v}:00`);

  // Etapa 1c: se a regra de datas bloquear, o campo volta ao valor anterior
  const saveStart = async () => {
    const value = toDb(startAt);
    if (value === (item.start_at ?? null)) return;
    const ok = await onUpdate(item.id, { start_at: value });
    if (ok === false) setStartAt(toInput(item.start_at));
  };
  const saveEnd = async () => {
    const value = toDb(endAt);
    if (value === (item.end_at ?? null)) return;
    const ok = await onUpdate(item.id, { end_at: value });
    if (ok === false) setEndAt(toInput(item.end_at));
  };

  // Etapa 1c2: na hospedagem, confere e salva assim que a data é escolhida
  const pickDate = async (which: 'start' | 'end', v: string) => {
    if (which === 'start') setStartAt(v);
    else setEndAt(v);
    if (v && Number(v.slice(0, 4)) < 1900) return; // ainda digitando o ano
    const value = toDb(v);
    const prev = (which === 'start' ? item.start_at : item.end_at) ?? null;
    if (value === prev) return;
    const ok = await onUpdate(item.id, which === 'start' ? { start_at: value } : { end_at: value });
    if (ok === false) (which === 'start' ? setStartAt : setEndAt)(toInput(prev));
  };

  // Etapa 3a (checkbox): checkbox "Somar no orçamento" (guardado em meta_details.in_budget)
  const meta = (item.meta_details ?? {}) as Record<string, unknown>;
  const hasValue = Number(item.estimated_cost ?? 0) > 0 || Number(item.final_cost ?? 0) > 0;
  const counted = hasValue && inBudget(item);
  const setCounted = (v: boolean) => onUpdate(item.id, { meta_details: { ...meta, in_budget: v } });
  /** Grava um valor; se o item estava sem valor e agora tem, marca "Somar no orçamento". */
  const saveCost = (patch: Partial<PackageItem>) => {
    const next = { estimated_cost: item.estimated_cost, final_cost: item.final_cost, ...patch };
    const nowHasValue = Number(next.estimated_cost ?? 0) > 0 || Number(next.final_cost ?? 0) > 0;
    if (!hasValue && nowHasValue) return onUpdate(item.id, { ...patch, meta_details: { ...meta, in_budget: true } });
    return onUpdate(item.id, patch);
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
      {/* Etapa 2b: endereço simples só no Transporte e na Hospedagem; Passeios,
          Deslocamento, Alimentação e Dicas têm os detalhes completos */}
      {(isTransport || isHotel) && (
        <div className={styles.itemLocation}><span className={styles.fieldLabel}>{placeLabel}</span><LocationAutocomplete value={item.address} onSelect={(place) => onUpdate(item.id, place)} /></div>
      )}
      {hasDetails(item.category_id) && <ItemDetails item={item} onUpdate={onUpdate} />}
      {hasDetails(item.category_id) && calendar && <CalendarControl item={item} calendar={calendar} />}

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
            <input type="date" className="gt-input" value={startAt} onChange={(e) => pickDate('start', e.target.value)} />
          </label>
          <label className={styles.dateField}>
            <span>Check-out</span>
            <input type="date" className="gt-input" value={endAt} onChange={(e) => pickDate('end', e.target.value)} />
          </label>
        </div>
      )}

      {/* Etapa 2c4: Volta de passagem ida e volta */}
      {isTransport && item.trip_leg === 'volta' && !Number(item.estimated_cost) &&
        String(item.notes || '').includes('incluído no item de Ida') && (
        <p className={styles.includedHint}>Valor incluído na passagem de Ida.</p>
      )}

      <div className={styles.itemControls}>
        <select
          className={`gt-input ${styles.statusSelect} ${styles[`status_${item.status}`]}`}
          value={item.status}
          onChange={(e) => onUpdate(item.id, { status: e.target.value as PackageStatus })}
          aria-label="Status"
        >
          {/* Etapa 2c2: no Checklist o status vira tarefa */}
          <option value="planejado">{item.category_id === 10 ? 'A fazer' : 'Planejado'}</option>
          <option value="reservado">{item.category_id === 10 ? 'Em andamento' : 'Reservado'}</option>
          <option value="pago">{item.category_id === 10 ? 'Feito' : 'Pago'}</option>
        </select>
        {item.category_id !== 10 && (<>
        {/* Etapa 3c: nomes visíveis nos campos de preço */}
        <label className={styles.costField}>
          <span>Previsto</span>
          <input
            className={`gt-input ${styles.costInput}`}
            value={estimated}
            inputMode="decimal"
            placeholder="R$"
            title="Quanto você acha que vai custar. Só conta se o valor final estiver vazio."
            onChange={(e) => setEstimated(e.target.value)}
            onBlur={() => saveCost({ estimated_cost: parseMoney(estimated) ?? 0 })}
          />
        </label>
        <label className={styles.costField}>
          <span>Valor final</span>
          <input
            className={`gt-input ${styles.costInput}`}
            value={finalCost}
            inputMode="decimal"
            placeholder="R$"
            title="Quanto custou de verdade. Quando preenchido, prevalece sobre o previsto."
            onChange={(e) => setFinalCost(e.target.value)}
            onBlur={() => saveCost({ final_cost: parseMoney(finalCost) })}
          />
        </label>
        <label className={`${styles.budgetCheck} ${hasValue ? '' : styles.budgetCheckOff}`} title={hasValue ? 'Desmarque para o valor não entrar no Total previsto' : 'Preencha o valor para somar no orçamento'}>
          <input type="checkbox" checked={counted} disabled={!hasValue} onChange={(e) => setCounted(e.target.checked)} />
          <span>Somar no orçamento</span>
        </label>
        </>)}
        <button type="button" className="gt-btn gt-btn-danger gt-btn-sm" onClick={() => onDelete(item.id)} aria-label="Excluir item">
          <Trash2 size={13} />
        </button>
      </div>
    </div>
  );
}
