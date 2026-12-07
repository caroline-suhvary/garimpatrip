'use client';
// Etapa 2d: botão "Inserir no calendário" e status do item.
// Regras: só entra quem tem endereço e só quando a viagem tem datas.
// Tirar do calendário devolve o item ao card, sem apagar.
import React, { useState } from 'react';
import { CalendarCheck, CalendarPlus, CalendarX } from 'lucide-react';
import { calendarBlocker } from '@/lib/itemKinds';
import { copiesOf } from '@/lib/calendarCopies'; // Etapa 4c
import { dayLabel, timeLabel, timeProblemFor, type TimeLimits } from '@/lib/calendar';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';

export interface CalendarActions {
  /** Dias da viagem (da chegada ao destino até a partida do destino) */
  days: string[];
  onPlace: (item: PackageItem, date: string, time: string | null) => Promise<boolean> | boolean;
  onRemove: (item: PackageItem) => Promise<boolean> | boolean;
  /** Etapa 2d2: horários permitidos no dia (chegada / partida) */
  limits: (date: string) => TimeLimits;
}

export function CalendarControl({ item, calendar }: { item: PackageItem; calendar: CalendarActions }) {
  const { days, onPlace, onRemove, limits } = calendar;
  const [picking, setPicking] = useState(false);
  const [date, setDate] = useState('');
  const [time, setTime] = useState('');
  const [busy, setBusy] = useState(false);

  const blocker = calendarBlocker(item);
  const inCalendar = Boolean(item.cal_date);
  const insideTrip = inCalendar && days.includes(String(item.cal_date).slice(0, 10));
  // Etapa 2d2: horário fora da chegada / partida
  const placedProblem = inCalendar ? timeProblemFor(limits(String(item.cal_date).slice(0, 10)), item.cal_time) : null;
  const pickLimits = date ? limits(date) : { min: null, max: null };
  const pickProblem = timeProblemFor(pickLimits, time);

  const openPicker = () => {
    setDate(insideTrip ? String(item.cal_date).slice(0, 10) : days[0] ?? '');
    setTime(timeLabel(item.cal_time));
    setPicking(true);
  };

  const confirm = async () => {
    if (!date || pickProblem) return;
    setBusy(true);
    const ok = await onPlace(item, date, time || null);
    setBusy(false);
    if (ok !== false) setPicking(false);
  };

  const remove = async () => {
    setBusy(true);
    await onRemove(item);
    setBusy(false);
    setPicking(false);
  };

  const goToDay = () => {
    // Etapa 2e: o calendário semanal abre a semana do dia e rola até ele
    window.dispatchEvent(new CustomEvent('garimpa:cal-goto', { detail: String(item.cal_date).slice(0, 10) }));
  };

  // Item que não pode ir ao calendário (sem endereço ou passe de transporte)
  if (blocker && !inCalendar) {
    return (
      <div className={styles.calBox}>
        <button type="button" className={`gt-btn gt-btn-sm ${styles.calBtn}`} disabled title={blocker}>
          <CalendarX size={13} /> Inserir no calendário
        </button>
        <span className={styles.calNote}>{blocker}</span>
      </div>
    );
  }

  // Viagem sem datas
  if (days.length === 0 && !inCalendar) {
    return (
      <div className={styles.calBox}>
        <button type="button" className={`gt-btn gt-btn-sm ${styles.calBtn}`} disabled title="Defina o intervalo de datas">
          <CalendarX size={13} /> Inserir no calendário
        </button>
        <span className={styles.calNote}>Defina o intervalo de datas para adicionar ao calendário (Ida e Volta no Transporte Principal).</span>
      </div>
    );
  }

  return (
    <div className={styles.calBox}>
      {inCalendar ? (
        <div className={styles.calStatusRow}>
          <button type="button" className={insideTrip && !placedProblem ? styles.calStatusOn : styles.calStatusOff} onClick={goToDay} title="Ver o dia no calendário">
            <CalendarCheck size={13} />
            {insideTrip
              ? `No calendário · ${dayLabel(item.cal_date)}${item.cal_time ? `, ${timeLabel(item.cal_time)}` : ''}${placedProblem ? ` · ${placedProblem}` : ''}`
              : `Fora do período da viagem (${dayLabel(item.cal_date)})`}
          </button>
          {days.length > 0 && !picking && (
            <button type="button" className={styles.linkButton} onClick={openPicker} disabled={busy}>Mudar dia</button>
          )}
          <button type="button" className={styles.linkButton} onClick={remove} disabled={busy}>Tirar do calendário</button>
        </div>
      ) : (
        !picking && (
          <>
            <button type="button" className={`gt-btn gt-btn-dark gt-btn-sm ${styles.calBtn}`} onClick={openPicker}>
              <CalendarPlus size={13} /> Inserir no calendário
            </button>
            <span className={styles.calNote}>*Não está no calendário, mas pode ficar aqui.{!item.address ? ' Sem endereço: entra no calendário, mas fica fora da organização automática e do mapa.' : ''}{/* Etapa 4b */}</span>
          </>
        )
      )}

      {copiesOf(item).length > 0 && ( /* Etapa 4c */
        <span className={styles.calNote}>
          + {copiesOf(item).length} {copiesOf(item).length === 1 ? 'cópia' : 'cópias'} no calendário (não somam no orçamento).
        </span>
      )}

      {picking && (
        <div className={styles.calPicker}>
          <label className={styles.dateField}>
            <span>Dia</span>
            <select className="gt-input" value={date} onChange={(e) => setDate(e.target.value)}>
              {days.map((d) => <option key={d} value={d}>{dayLabel(d)}</option>)}
            </select>
          </label>
          <label className={styles.dateField}>
            <span>Horário (opcional)</span>
            <input type="time" className="gt-input" value={time} min={pickLimits.min ?? undefined} max={pickLimits.max ?? undefined} onChange={(e) => setTime(e.target.value)} />
          </label>
          {(pickLimits.min || pickLimits.max) && (
            <span className={pickProblem ? styles.calTimeWarn : styles.calNote}>
              {pickProblem
                ? `${pickProblem}: escolha outro horário.`
                : pickLimits.min
                  ? `Chegada às ${pickLimits.min}: escolha a partir desse horário.`
                  : `Partida às ${pickLimits.max}: escolha até esse horário.`}
            </span>
          )}
          <div className={styles.calPickerActions}>
            <button type="button" className="gt-btn gt-btn-dark gt-btn-sm" onClick={confirm} disabled={busy || !date || Boolean(pickProblem)}>
              {inCalendar ? 'Salvar' : 'Inserir'}
            </button>
            <button type="button" className="gt-btn gt-btn-sm" onClick={() => setPicking(false)} disabled={busy}>Cancelar</button>
          </div>
        </div>
      )}
    </div>
  );
}
