// Etapa 3d: cotações em reais das moedas do pacote (via /api/currency?codes=...).
// Uma única busca por página; o servidor guarda a resposta em cache por 30 min.
import { useEffect, useState } from "react";

export interface RatesState {
  /** reais por 1 unidade da moeda; null = indisponível */
  rates: Record<string, number | null>;
  updatedAt: string | null;
  source: string | null;
  loading: boolean;
}

export function useRates(codes: string[]): RatesState {
  const key = codes.filter((c) => c !== "BRL").join(",");
  const [state, setState] = useState<RatesState>({ rates: { BRL: 1 }, updatedAt: null, source: null, loading: Boolean(key) });

  useEffect(() => {
    if (!key) {
      setState({ rates: { BRL: 1 }, updatedAt: null, source: null, loading: false });
      return;
    }
    let alive = true;
    setState((s) => ({ ...s, loading: true }));
    fetch(`/api/currency?codes=${encodeURIComponent(key)}`)
      .then((r) => r.json())
      .then((data: { rates?: Record<string, number | null>; updatedAt?: string | null; source?: string | null }) => {
        if (!alive) return;
        setState({ rates: { BRL: 1, ...(data.rates ?? {}) }, updatedAt: data.updatedAt ?? null, source: data.source ?? null, loading: false });
      })
      .catch(() => {
        if (alive) setState({ rates: { BRL: 1 }, updatedAt: null, source: null, loading: false });
      });
    return () => { alive = false; };
  }, [key]);

  return state;
}
