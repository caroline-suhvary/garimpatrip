// GET /api/currency — cotações do dia.
// Etapa 3d: /api/currency?codes=USD,CLP -> reais por 1 unidade de cada moeda
// (AwesomeAPI; se ela falhar ou não tiver a moeda, usa a ExchangeRate-API aberta).
// Sem "codes", mantém a resposta antiga (dólar, euro e peso argentino).
import { NextResponse } from 'next/server';
import { fetchCurrencyRates, fetchRatesToBRL } from '@/lib/providers';

export async function GET(request: Request) {
  const codes = new URL(request.url).searchParams.get('codes');
  if (codes !== null) {
    const list = codes.split(',').map((c) => c.trim().toUpperCase());
    return NextResponse.json(await fetchRatesToBRL(list));
  }
  return NextResponse.json(await fetchCurrencyRates());
}
