'use client';
// Etapa 2d: prévia simples do calendário (lista por dia).
// A grade semanal com arrastar chega na Etapa 2e e substitui esta lista.
import React from 'react';
import { anchorsForDay, dayLabel, sortDayItems, timeLabel, timeLimits, timeProblemFor } from '@/lib/calendar';
import { categoryById, areaNumber } from '@/lib/categories';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';

export function CalendarPreview({ days, items }: { days: string[]; items: PackageItem[] }) {
  if (days.length === 0) {
    return (
      <p className={styles.calendarSoon}>
        Defina as datas da viagem (Ida e Volta no Transporte Principal) para montar o calendário.
      </p>
    );
  }
  const placed = items.filter((i) => i.cal_date);
  return (
    <div>
      <p className={styles.calPreviewNote}>
        Prévia do calendário: use o botão &quot;Inserir no calendário&quot; nos itens dos cards.
        Em breve, a visão semanal com arrastar e soltar.
      </p>
      <div className={styles.calDays}>
        {days.map((d) => {
          const dayItems = placed.filter((i) => String(i.cal_date).slice(0, 10) === d).sort(sortDayItems);
          const anchors = anchorsForDay(items, d);
          const lim = timeLimits(items, d); // Etapa 2d2
          return (
            <div key={d} id={`cal-day-${d}`} className={styles.calDay}>
              <strong className={styles.calDayTitle}>{dayLabel(d)}</strong>
              {anchors.map((a) => <span key={a} className={styles.calAnchor}>{a}</span>)}
              {dayItems.map((i) => {
                const cat = categoryById(i.category_id);
                const problem = timeProblemFor(lim, i.cal_time);
                return (
                  <span key={i.id} className={styles.calEntry} style={{ background: cat?.bg, borderColor: cat?.border }}>
                    {i.cal_time ? <b>{timeLabel(i.cal_time)}</b> : null} {i.title}
                    <small> · área {areaNumber(i.category_id)}</small>
                    {problem && <span className={styles.calTimeWarn}>{problem}</span>}
                  </span>
                );
              })}
              {anchors.length === 0 && dayItems.length === 0 && <span className={styles.calEmpty}>Dia livre</span>}
            </div>
          );
        })}
      </div>
    </div>
  );
}
