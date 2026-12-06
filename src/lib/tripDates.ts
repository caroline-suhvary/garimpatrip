// Etapa 1c / 1c2: regras de datas da viagem.
// A Ida e a Volta do Transporte Principal definem o período da viagem:
//   - chegada ao destino  = chegada da Ida (ou saída da Ida, se a chegada não foi informada)
//   - partida do destino  = saída da Volta
// A hospedagem precisa caber entre a chegada ao destino e a partida do destino.
import { toast } from 'sonner';
import type { SupabaseClient } from '@supabase/supabase-js';
import type { PackageItem, Trip } from '@/types';

const day = (v?: string | null) => (v ? v.slice(0, 10) : null);
const minute = (v?: string | null) => (v ? v.replace(' ', 'T').slice(0, 16) : null);

/** "2027-03-16" -> "16/03/2027" */
export const brDate = (v?: string | null) => {
  const d = day(v);
  return d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : '';
};

export interface TripWindow {
  /** Data e hora da chegada ao destino (Ida) */
  arrival: string | null;
  /** Data e hora da partida do destino (Volta) */
  departure: string | null;
  /** Primeiro dia da viagem (saída da Ida) */
  tripStart: string | null;
  /** Último dia da viagem (saída da Volta) */
  tripEnd: string | null;
}

export function getTripWindow(items: PackageItem[]): TripWindow {
  const ida = items.find((i) => i.category_id === 1 && i.trip_leg === 'ida');
  const volta = items.find((i) => i.category_id === 1 && i.trip_leg === 'volta');
  return {
    arrival: minute(ida?.end_at ?? ida?.start_at ?? null),
    departure: minute(volta?.start_at ?? null),
    tripStart: day(ida?.start_at ?? null),
    tripEnd: day(volta?.start_at ?? null),
  };
}

/**
 * Confere se a alteração pode ser salva. Devolve null se estiver tudo certo
 * ou { title, description } com o motivo do bloqueio.
 */
export function validateDates(
  item: PackageItem,
  patch: Partial<PackageItem>,
  items: PackageItem[],
): { title: string; description: string } | null {
  const next = { ...item, ...patch } as PackageItem;
  const others = items.map((i) => (i.id === item.id ? next : i));
  const w = getTripWindow(others);

  // Transporte: Ida / Volta
  if (next.category_id === 1 && next.trip_leg) {
    const s = minute(next.start_at);
    const e = minute(next.end_at);
    if (s && e && e < s) {
      return {
        title: 'A chegada não pode ser antes da saída.',
        description: 'Confira a data e a hora deste trecho. Em voos noturnos, a chegada costuma ser no dia seguinte.',
      };
    }
    if (w.arrival && w.departure && w.departure < w.arrival) {
      return {
        title: 'A Volta não pode sair antes da chegada da Ida.',
        description: `Chegada ao destino: ${brDate(w.arrival)} · Partida do destino: ${brDate(w.departure)}.`,
      };
    }
  }

  // Hospedagem: check-in / check-out
  if (next.category_id === 2) {
    const ci = day(next.start_at);
    const co = day(next.end_at);
    if (ci && co && co <= ci) {
      return {
        title: 'O check-out precisa ser depois do check-in.',
        description: 'Confira as datas desta hospedagem.',
      };
    }
    const arr = day(w.arrival);
    const dep = day(w.departure);
    if ((ci && arr && ci < arr) || (co && arr && co < arr)) {
      return {
        title: 'Hospedagem antes da chegada ao destino.',
        description: `Sua chegada ao destino é em ${brDate(arr)}. Ajuste o check-in ou a Ida no Transporte Principal.`,
      };
    }
    if ((co && dep && co > dep) || (ci && dep && ci > dep)) {
      return {
        title: 'Hospedagem depois da partida do destino.',
        description: `Sua partida do destino é em ${brDate(dep)}. Ajuste o check-out ou a Volta no Transporte Principal.`,
      };
    }
  }
  return null;
}

/** Hospedagens que ficaram fora do período depois de mudar a Ida ou a Volta. */
export function hotelsOutsideWindow(items: PackageItem[]): PackageItem[] {
  const w = getTripWindow(items);
  const arr = day(w.arrival);
  const dep = day(w.departure);
  return items.filter((i) => {
    if (i.category_id !== 2) return false;
    const ci = day(i.start_at);
    const co = day(i.end_at);
    return Boolean((arr && ((ci && ci < arr) || (co && co < arr))) || (dep && ((co && co > dep) || (ci && ci > dep))));
  });
}

/**
 * Etapa 1c2: compara as datas de embarque (saída da Ida e saída da Volta) com as do roteiro.
 * - Roteiro sem datas: preenche sozinho e avisa.
 * - Datas diferentes: toast que fica até a pessoa escolher qual período manter.
 */
export function promptTripDates(
  supabase: SupabaseClient,
  trip: Trip | null | undefined,
  tripStart: string | null,
  tripEnd: string | null,
  onSaved?: () => void | Promise<void>,
) {
  if (!trip || !tripStart || !tripEnd) return;
  if (tripStart === trip.start_date && tripEnd === trip.end_date) return;

  const save = async () => {
    const { error } = await supabase
      .from('trips')
      .update({ start_date: tripStart, end_date: tripEnd })
      .eq('id', trip.id);
    if (error) {
      toast.error('Não foi possível atualizar as datas do roteiro.', { description: error.message });
      return false;
    }
    if (onSaved) await onSaved();
    return true;
  };

  if (!trip.start_date && !trip.end_date) {
    save().then((ok) => {
      if (ok) toast.success(`Datas do roteiro definidas pelas passagens: ${brDate(tripStart)} a ${brDate(tripEnd)}.`);
    });
    return;
  }

  toast('Datas das passagens diferentes das do roteiro', {
    id: `trip-dates-${trip.id}`,
    duration: Infinity,
    className: 'gt-toast-choice',
    description: `Passagens: ${brDate(tripStart)} a ${brDate(tripEnd)}. Roteiro: ${brDate(trip.start_date) || "sem data"} a ${brDate(trip.end_date) || "sem data"}. Qual período manter?`,
    action: {
      label: 'Usar das passagens',
      onClick: () => {
        save().then((ok) => {
          if (ok) toast.success('Datas do roteiro atualizadas.');
        });
      },
    },
    cancel: { label: 'Manter do roteiro', onClick: () => {} },
  });
}

// Etapa 1d: contagem regressiva e noites sem hospedagem.
const dayMs = (d: string) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10));
const todayIso = () => {
  const n = new Date();
  return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-${String(n.getDate()).padStart(2, '0')}`;
};

/** "Faltam 101 dias", "Falta 1 dia", "É hoje!", "Viagem em andamento", "Viagem encerrada" ou null. */
export function tripCountdown(start?: string | null, end?: string | null): string | null {
  const s = day(start);
  if (!s) return null;
  const today = dayMs(todayIso());
  const diff = Math.round((dayMs(s) - today) / 86400000);
  if (diff > 1) return `Faltam ${diff} dias`;
  if (diff === 1) return 'Falta 1 dia';
  if (diff === 0) return 'É hoje!';
  const e = day(end);
  if (e && dayMs(e) >= today) return 'Viagem em andamento';
  return 'Viagem encerrada';
}

/** Noites entre a chegada ao destino e a partida do destino sem hospedagem informada. */
export function nightsWithoutLodging(items: PackageItem[]): number {
  const w = getTripWindow(items);
  const arr = day(w.arrival);
  const dep = day(w.departure);
  if (!arr || !dep || dep <= arr) return 0;
  const covered = new Set<number>();
  items.forEach((i) => {
    if (i.category_id !== 2) return;
    const ci = day(i.start_at);
    const co = day(i.end_at);
    if (!ci || !co || co <= ci) return;
    for (let t = dayMs(ci); t < dayMs(co); t += 86400000) covered.add(t);
  });
  let missing = 0;
  for (let t = dayMs(arr); t < dayMs(dep); t += 86400000) if (!covered.has(t)) missing += 1;
  return missing;
}
