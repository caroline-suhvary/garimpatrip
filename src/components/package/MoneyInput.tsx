'use client';
// Etapa 3d: campo de valor com moeda. Real é o padrão; em viagem internacional aparece
// um seletor com Real, Dólar e a moeda local. O valor em reais (o que o orçamento soma)
// é calculado com a cotação do momento e fica congelado.
import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { formatBRL, parseMoney } from '@/lib/format';
import { currencyName, formatMoney, formatRateBRL, toBRL, type FxEntry, type MoneyContext } from '@/lib/currency';
import styles from '@/styles/Package.module.css';

const toText = (n: number | null | undefined) => (n === null || n === undefined ? '' : String(n).replace('.', ','));
const dmy = (iso: string) => (iso ? iso.slice(0, 10).split('-').reverse().join('/') : '');

/** Seletor de moeda (só aparece quando há mais de uma opção). */
export function CurrencySelect({ value, currencies, onChange }: { value: string; currencies: string[]; onChange: (c: string) => void }) {
  const list = currencies.includes(value) ? currencies : [...currencies, value];
  if (list.length <= 1) return null;
  return (
    <select className={`gt-input ${styles.currencySelect}`} value={value} onChange={(e) => onChange(e.target.value)} aria-label="Moeda" title="Moeda do valor">
      {list.map((c) => <option key={c} value={c} title={currencyName(c)}>{c}</option>)}
    </select>
  );
}

interface Props {
  label: string;
  /** valor gravado em reais */
  valueBRL: number | null | undefined;
  /** valor original, quando foi digitado em outra moeda */
  fx: FxEntry | null;
  money: MoneyContext;
  /** campo vazio grava 0 (previsto) ou null (valor final) */
  emptyAs: 0 | null;
  title?: string;
  onSave: (brl: number | null, fx: FxEntry | null) => unknown;
}

export function MoneyInput({ label, valueBRL, fx, money, emptyAs, title, onSave }: Props) {
  const savedCur = fx?.currency ?? 'BRL';
  const savedText = fx ? toText(fx.amount) : toText(valueBRL ?? null);
  const [cur, setCur] = useState(savedCur);
  const [text, setText] = useState(savedText);

  // se o item mudar por fora (outra regra, recarga), o campo acompanha
  useEffect(() => { setCur(savedCur); setText(savedText); }, [savedCur, savedText]);

  const commit = (nextCur: string, nextText: string) => {
    if (nextCur === savedCur && nextText.trim() === savedText.trim()) return; // nada mudou
    const amount = parseMoney(nextText);
    if (amount === null && !savedText.trim()) return; // continua vazio
    const res = toBRL(amount, nextCur, money.rates);
    if ('error' in res) {
      toast.error('Não deu para converter o valor.', { description: res.error, duration: 8000 });
      setCur(savedCur); setText(savedText);
      return;
    }
    onSave(res.brl === null ? emptyAs : res.brl, res.fx);
  };

  const amount = parseMoney(text);
  const foreign = cur !== 'BRL' && amount !== null;
  // valor salvo: mostra a cotação congelada; digitando: prévia com a cotação de agora
  const frozen = fx && fx.currency === cur && amount === fx.amount ? fx : null;
  const rate = frozen ? frozen.rate : money.rates[cur] ?? null;

  return (
    <label className={styles.costField}>
      <span>{label}</span>
      <span className={styles.moneyRow}>
        <input
          className={`gt-input ${styles.costInput}`}
          value={text}
          inputMode="decimal"
          placeholder={cur === 'BRL' ? 'R$' : cur}
          title={title}
          onChange={(e) => setText(e.target.value)}
          onBlur={() => commit(cur, text)}
        />
        <CurrencySelect value={cur} currencies={money.currencies} onChange={(c) => { setCur(c); if (parseMoney(text) !== null) commit(c, text); }} />
      </span>
      {foreign && (
        <small className={styles.fxHint} title={rate ? `${formatMoney(1, cur)} = ${formatRateBRL(rate)}` : undefined}>
          {rate ? `≈ ${formatBRL(Math.round(amount * rate * 100) / 100)}` : 'cotação indisponível'}
          {frozen?.at ? ` · cotação de ${dmy(frozen.at)}` : ''}
        </small>
      )}
    </label>
  );
}
