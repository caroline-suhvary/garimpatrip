'use client';
// Etapa 4a: botão "Organizar por proximidade" (topo do Calendário da Viagem, etapa 4a2).
// Etapa 4d: organiza Passeios & Atrações e Alimentação (almoço, café da tarde e jantar),
// incluindo as cópias que estão na bandeja. O que já está no calendário não muda.
// Dá para desfazer pelo aviso.
import React, { useRef, useState } from 'react';
import { toast } from 'sonner';
import { Wand2 } from 'lucide-react';
import { AUTO_CATEGORY_IDS, planAutoOrganize } from '@/lib/autoOrganize';
import { dayLabel, type TimeLimits } from '@/lib/calendar';
import type { CalendarChange } from '@/components/package/WeekCalendar';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';

interface Props {
  days: string[];
  items: PackageItem[];
  limits: (date: string) => TimeLimits;
  onArrange: (changes: CalendarChange[]) => Promise<boolean>;
}

const names = (list: PackageItem[]) => {
  const shown = list.slice(0, 3).map((i) => i.title.slice(0, 40)).join(', ');
  return list.length > 3 ? `${shown} e mais ${list.length - 3}` : shown;
};
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

export function AutoOrganizeButton({ days, items, limits, onArrange }: Props) {
  const [busy, setBusy] = useState(false);
  // o "Desfazer" do aviso roda depois; usa sempre a versão mais nova do onArrange
  const arrangeRef = useRef(onArrange);
  arrangeRef.current = onArrange;

  const pending = items.filter((i) => AUTO_CATEGORY_IDS.includes(i.category_id) && !i.cal_date);
  const withAddress = pending.filter((i) => i.address && i.latitude != null && i.longitude != null);
  const nTours = withAddress.filter((i) => i.category_id === 3).length;
  const nFood = withAddress.filter((i) => i.category_id === 6).length;

  let blocker: string | null = null;
  if (days.length === 0) blocker = 'Defina o intervalo de datas (Ida e Volta no Transporte Principal) para organizar automaticamente.';
  else if (pending.length === 0) blocker = 'Os passeios e lugares de comer já estão todos no calendário.';
  else if (withAddress.length === 0) blocker = 'Os passeios e lugares de comer fora do calendário estão sem endereço. Informe o endereço para organizar.';

  const run = async () => {
    if (blocker || busy) return;
    const plan = planAutoOrganize(items, days, limits);
    if (plan.changes.length === 0) {
      toast.info('Não sobrou horário livre.', {
        duration: 10000,
        description: 'Os dias da viagem já estão cheios. Os itens continuam nos cards e na bandeja.',
      });
      return;
    }
    setBusy(true);
    const ok = await onArrange(plan.changes);
    setBusy(false);
    if (!ok) return;
    const extra: string[] = [];
    if (plan.noRoom.length) extra.push(`Não couberam: ${names(plan.noRoom)}.`);
    if (plan.noAddress.length) extra.push(`Sem endereço: ${names(plan.noAddress)}.`);
    const parts: string[] = [];
    if (plan.tours) parts.push(plural(plan.tours, 'passeio', 'passeios'));
    if (plan.meals) parts.push(plural(plan.meals, 'refeição', 'refeições'));
    toast.success(`${parts.join(' e ')} em ${plural(plan.daysUsed.length, 'dia', 'dias')}.`, {
      duration: 15000,
      description: `Horários e durações são sugestões: arraste ou use o lápis para ajustar.${extra.length ? ` ${extra.join(' ')} Eles continuam nos cards.` : ''}`,
      action: {
        label: 'Desfazer',
        onClick: () => {
          arrangeRef.current(plan.changes.map((c) => ({ id: c.id, cal_date: null, cal_order: null, cal_time: null, cal_duration_min: null })))
            .then((undone) => { if (undone) toast.info('Organização desfeita.', { description: 'Os itens voltaram para os cards e para a bandeja.' }); });
        },
      },
    });
    if (plan.daysUsed[0]) {
      window.dispatchEvent(new CustomEvent('garimpa:cal-goto', { detail: plan.daysUsed[0] }));
      document.getElementById('area-8')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const what = [nTours ? plural(nTours, 'passeio', 'passeios') : '', nFood ? plural(nFood, 'lugar de comer', 'lugares de comer') : '']
    .filter(Boolean)
    .join(' e ');

  return (
    <div className={styles.autoBox}>
      <button
        type="button"
        className={`gt-btn gt-btn-dark gt-btn-sm ${styles.calBtn}`}
        onClick={run}
        disabled={Boolean(blocker) || busy}
        title={blocker ?? 'Distribui passeios e refeições pelos dias livres, agrupando o que fica perto'}>
        <Wand2 size={13} /> {busy ? 'Organizando…' : 'Organizar por proximidade'}
      </button>
      <span className={styles.calNote}>
        {blocker ?? `Distribui ${what} (Passeios & Atrações e Alimentação, cópias incluídas) pelos dias livres (${dayLabel(days[0])} a ${dayLabel(days[days.length - 1])}), saindo da hospedagem. Refeições: almoço 12h–14h, café da tarde 15h30–17h30 e jantar 19h–22h. O que já está no calendário não muda.`}
      </span>
    </div>
  );
}
