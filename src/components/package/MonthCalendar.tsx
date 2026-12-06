'use client';
// Etapa 2f: visão mensal estilo Google Calendar.
// - Uma grade por mês (Dom a Sáb). Os dias da viagem ficam destacados, os outros apagados.
// - Cada item inserido no calendário vira um pontinho na cor da área (Passeios, Deslocamento, Alimentação, Dicas).
// - Chegada ao destino e partida do destino aparecem com um aviãozinho.
// - Clicar num dia da viagem abre a visão Semana já rolada até esse dia.
import React, { useEffect, useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight, PlaneLanding, PlaneTakeoff } from 'lucide-react';
import { dayLabel, monthGrid, monthLabel, monthsOfTrip, orderDayItems, timeLabel } from '@/lib/calendar';
import { CALENDAR_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories';
import { getTripWindow } from '@/lib/tripDates';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';

const WEEK_HEAD = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const MAX_DOTS = 5;
const dateOf = (i: PackageItem) => (i.cal_date ? String(i.cal_date).slice(0, 10) : null);

interface Props {
  days: string[];
  items: PackageItem[];
  onPickDay: (date: string) => void;
}

export function MonthCalendar({ days, items, onPickDay }: Props) {
  const months = useMemo(() => monthsOfTrip(days), [days]);
  const [idx, setIdx] = useState(0);
  useEffect(() => {
    if (idx > months.length - 1) setIdx(Math.max(0, months.length - 1));
  }, [months.length, idx]);

  const tripSet = useMemo(() => new Set(days), [days]);
  const byDay = useMemo(() => {
    const map: Record<string, PackageItem[]> = {};
    items.forEach((i) => {
      const d = dateOf(i);
      if (!d || !tripSet.has(d) || !CALENDAR_CATEGORY_IDS.includes(i.category_id)) return;
      (map[d] = map[d] || []).push(i);
    });
    Object.keys(map).forEach((d) => { map[d] = orderDayItems(map[d]); });
    return map;
  }, [items, tripSet]);

  const win = getTripWindow(items);
  const arrivalDay = win.arrival ? win.arrival.slice(0, 10) : days[0];
  const departureDay = win.departure ? win.departure.slice(0, 10) : days[days.length - 1];
  const today = new Date().toISOString().slice(0, 10);

  const used = useMemo(() => {
    const ids = new Set<number>();
    Object.values(byDay).forEach((l) => l.forEach((i) => ids.add(i.category_id)));
    return CALENDAR_CATEGORY_IDS.filter((id) => ids.has(id));
  }, [byDay]);
  const placed = Object.values(byDay).reduce((n, l) => n + l.length, 0);
  const freeDays = days.filter((d) => !byDay[d]?.length).length;

  if (months.length === 0) return null;
  const month = months[Math.min(idx, months.length - 1)];
  const cells = monthGrid(month);

  return (
    <div className={styles.moWrap}>
      <div className={styles.moNav}>
        <button type="button" className="gt-btn gt-btn-sm" onClick={() => setIdx((n) => n - 1)} disabled={idx === 0} aria-label="Mês anterior">
          <ChevronLeft size={14} />
        </button>
        <span className={styles.moNavLabel}>{monthLabel(month)}</span>
        <button type="button" className="gt-btn gt-btn-sm" onClick={() => setIdx((n) => n + 1)} disabled={idx >= months.length - 1} aria-label="Próximo mês">
          <ChevronRight size={14} />
        </button>
      </div>

      <div className={styles.moGrid}>
        {WEEK_HEAD.map((w) => <span key={w} className={styles.moHead}>{w}</span>)}
        {cells.map((d, n) => {
          if (!d) return <span key={`x${n}`} className={styles.moBlank} />;
          const inTrip = tripSet.has(d);
          const list = byDay[d] ?? [];
          const tip = inTrip
            ? [dayLabel(d), ...list.map((i) => `${i.cal_time ? timeLabel(i.cal_time) + ' ' : ''}${i.title}`)].join('\n')
            : undefined;
          const cls = [
            styles.moDay,
            inTrip ? styles.moTrip : styles.moOut,
            d === arrivalDay ? styles.moStart : '',
            d === departureDay ? styles.moEnd : '',
          ].join(' ');
          const body = (
            <>
              <span className={`${styles.moNum} ${d === today ? styles.moToday : ''}`}>{+d.slice(8, 10)}</span>
              {inTrip && d === arrivalDay && (
                <span className={styles.moAnchor}><PlaneLanding size={11} aria-hidden /> <em>Chegada</em></span>
              )}
              {inTrip && d === departureDay && (
                <span className={styles.moAnchor}><PlaneTakeoff size={11} aria-hidden /> <em>Partida</em></span>
              )}
              {list.length > 0 && (
                <span className={styles.moDots} aria-label={`${list.length} ${list.length === 1 ? 'item' : 'itens'}`}>
                  {list.slice(0, MAX_DOTS).map((i) => (
                    <i key={i.id} style={{ background: categoryById(i.category_id)?.color }} />
                  ))}
                  {list.length > MAX_DOTS && <b>+{list.length - MAX_DOTS}</b>}
                </span>
              )}
            </>
          );
          return inTrip ? (
            <button key={d} type="button" className={cls} title={tip} onClick={() => onPickDay(d)}>
              {body}
            </button>
          ) : (
            <span key={d} className={cls}>{body}</span>
          );
        })}
      </div>

      <div className={styles.moFoot}>
        <span>
          {placed} {placed === 1 ? 'item no calendário' : 'itens no calendário'} · {freeDays} {freeDays === 1 ? 'dia livre' : 'dias livres'}
        </span>
        {used.length > 0 && (
          <span className={styles.moLegend}>
            {used.map((id) => {
              const c = categoryById(id);
              return (
                <span key={id}><i style={{ background: c?.color }} /> {areaNumber(id)} · {c?.title}</span>
              );
            })}
          </span>
        )}
      </div>
      <p className={styles.wkHint}>Toque num dia da viagem para abrir a semana e organizar os cards.</p>
    </div>
  );
}
