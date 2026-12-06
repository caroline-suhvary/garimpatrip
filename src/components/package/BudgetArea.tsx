'use client';
// Área 9: orçamento consolidado por área, comparado ao teto da viagem.
import React from 'react';
import type { BudgetSummary } from '@/lib/budget';
import { BUDGET_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories'; // Etapa 2c2
import { formatBRL } from '@/lib/format';
import styles from '@/styles/Package.module.css';

export function BudgetArea({ summary, budgetLimit }: { summary: BudgetSummary; budgetLimit: number }) {
  const max = Math.max(...BUDGET_CATEGORY_IDS.map((id) => summary.byCategory[id] ?? 0), 1);
  return (
    <div className={styles.budget}>
      {budgetLimit > 0 && (
        <div>
          <div className={styles.progressLabel}>
            <span>{summary.usedPct}% do teto</span>
            <span>{formatBRL(summary.projectedTotal)} de {formatBRL(budgetLimit)}</span>
          </div>
          <div className={styles.progress}>
            <div
              className={summary.overBudget ? styles.progressOver : styles.progressFill}
              style={{ width: `${Math.min(summary.usedPct, 100)}%` }}
            />
          </div>
        </div>
      )}
      <div className={styles.budgetRows}>
        {BUDGET_CATEGORY_IDS.map((id) => {
          const cat = categoryById(id)!;
          const value = summary.byCategory[id] ?? 0;
          return (
            <div key={id} className={styles.budgetRow}>
              <span className={styles.budgetName}>{areaNumber(id)}. {cat.title}</span>
              <div className={styles.budgetBarTrack}>
                <div className={styles.budgetBar} style={{ width: `${(value / max) * 100}%`, background: cat.border }} />
              </div>
              <span className={styles.budgetValue}>{formatBRL(value)}</span>
            </div>
          );
        })}
      </div>
      {/* Etapa 3a (checkbox) */}
      {summary.excludedCount > 0 && (
        <p className={styles.budgetExcluded}>
          <strong>Fora do orçamento: {formatBRL(summary.excludedTotal)}</strong>{' '}
          ({summary.excludedCount} {summary.excludedCount === 1 ? 'item desmarcado' : 'itens desmarcados'} em “Somar no orçamento”).
        </p>
      )}
      <p className="gt-muted">
        Só entram no total os itens com “Somar no orçamento” marcado.{' '}
        Soma dos previstos: {formatBRL(summary.estimatedTotal)} · Em cada item, o valor final prevalece; o previsto só conta quando o valor final está vazio. {/* Etapa 3c */}
      </p>
    </div>
  );
}
