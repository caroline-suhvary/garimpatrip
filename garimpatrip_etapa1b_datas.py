# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1b: datas de Transporte (Ida/Volta) e Hospedagem (check-in/check-out).
Compatível com Python 3.9+. Rode na pasta raiz do projeto (onde fica o package.json):

    python garimpatrip_etapa1b_datas.py

O que faz:
  1. Cria sql/04_etapa1b_datas_transporte_hospedagem.sql (você roda no Supabase)
  2. Adiciona os campos trip_leg, start_at e end_at no tipo PackageItem
  3. Reescreve PackageItemRow.tsx com os campos de data (resto da linha igual)
  4. Mostra toast amigável no PackageClient.tsx ao marcar duas Idas ou duas Voltas
  5. Adiciona os estilos dos campos de data em Package.module.css

Cria backup .bak_etapa1b de cada arquivo alterado e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import re
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1b"
MARK = "Etapa 1b"
results = []


def path(*parts):
    return os.path.join(ROOT, *parts)


def read(p):
    with io.open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(p, text):
    d = os.path.dirname(p)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def backup(p):
    b = p + SUFFIX
    if os.path.exists(p) and not os.path.exists(b):
        shutil.copy2(p, b)


def nl_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def fix_nl(block, nl):
    return block.replace("\r\n", "\n").replace("\n", nl)


# ---------------------------------------------------------------- SQL
SQL = """-- ==============================================================================
-- GarimpaTrip - Etapa 1b: datas de Transporte (Ida/Volta) e Hospedagem
-- Apenas ADICIONA colunas, regra e índice. Não apaga nem altera dados existentes.
-- Pode ser executado mais de uma vez sem problema.
-- ==============================================================================

ALTER TABLE public.package_items
  ADD COLUMN IF NOT EXISTS trip_leg VARCHAR(10),
  ADD COLUMN IF NOT EXISTS start_at TIMESTAMP,
  ADD COLUMN IF NOT EXISTS end_at   TIMESTAMP;

COMMENT ON COLUMN public.package_items.trip_leg IS 'ida = viagem até o destino; volta = viagem de retorno; NULL = outro item';
COMMENT ON COLUMN public.package_items.start_at IS 'Transporte: saída (data e hora local). Hospedagem: check-in.';
COMMENT ON COLUMN public.package_items.end_at   IS 'Transporte: chegada (data e hora local). Hospedagem: check-out.';

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'package_items_trip_leg_check'
  ) THEN
    ALTER TABLE public.package_items
      ADD CONSTRAINT package_items_trip_leg_check
      CHECK (trip_leg IS NULL OR trip_leg IN ('ida', 'volta'));
  END IF;
END $$;

-- Uma única Ida e uma única Volta por viagem
CREATE UNIQUE INDEX IF NOT EXISTS uq_package_items_trip_leg
  ON public.package_items (trip_id, trip_leg)
  WHERE trip_leg IS NOT NULL;
"""

# ---------------------------------------------------------------- ROW
ROW = """'use client';
// Uma linha editável do pacote: status, custos, local e exclusão.
// Etapa 1b: Transporte (área 1) marcado como Ida/Volta tem saída e chegada;
// Hospedagem (área 2) tem check-in e check-out.
import React, { useState } from 'react';
import { ExternalLink, Trash2 } from 'lucide-react';
import { parseMoney } from '@/lib/format';
import type { PackageItem, PackageStatus, TripLeg } from '@/types';
import styles from '@/styles/Package.module.css';
import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';

interface Props {
  item: PackageItem;
  onUpdate: (id: string, patch: Partial<PackageItem>) => void;
  onDelete: (id: string) => void;
}

const toText = (n: number | null) => (n === null || n === undefined ? '' : String(n).replace('.', ','));
/** "2026-12-10T08:30:00" -> "2026-12-10T08:30" (campo data e hora) */
const toDateTimeInput = (v?: string | null) => (v ? v.replace(' ', 'T').slice(0, 16) : '');
/** "2026-12-10T00:00:00" -> "2026-12-10" (campo só data) */
const toDateInput = (v?: string | null) => (v ? v.slice(0, 10) : '');

export function PackageItemRow({ item, onUpdate, onDelete }: Props) {
  const [estimated, setEstimated] = useState(toText(item.estimated_cost));
  const [finalCost, setFinalCost] = useState(toText(item.final_cost));

  const isTransport = item.category_id === 1;
  const isHotel = item.category_id === 2;
  const toInput = isHotel ? toDateInput : toDateTimeInput;
  const [startAt, setStartAt] = useState(toInput(item.start_at));
  const [endAt, setEndAt] = useState(toInput(item.end_at));

  /** Converte o valor do campo para o formato gravado no banco (ou null se vazio). */
  const toDb = (v: string) => (!v ? null : isHotel ? `${v}T00:00:00` : `${v}:00`);

  const saveStart = () => {
    const value = toDb(startAt);
    if (value !== (item.start_at ?? null)) onUpdate(item.id, { start_at: value });
  };
  const saveEnd = () => {
    const value = toDb(endAt);
    if (value !== (item.end_at ?? null)) onUpdate(item.id, { end_at: value });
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
      <div className={styles.itemLocation}><LocationAutocomplete value={item.address} onSelect={(place) => onUpdate(item.id, place)} /></div>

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
            <input type="date" className="gt-input" value={startAt} onChange={(e) => setStartAt(e.target.value)} onBlur={saveStart} />
          </label>
          <label className={styles.dateField}>
            <span>Check-out</span>
            <input type="date" className="gt-input" value={endAt} onChange={(e) => setEndAt(e.target.value)} onBlur={saveEnd} />
          </label>
        </div>
      )}

      <div className={styles.itemControls}>
        <select
          className={`gt-input ${styles.statusSelect} ${styles[`status_${item.status}`]}`}
          value={item.status}
          onChange={(e) => onUpdate(item.id, { status: e.target.value as PackageStatus })}
          aria-label="Status"
        >
          <option value="planejado">Planejado</option>
          <option value="reservado">Reservado</option>
          <option value="pago">Pago</option>
        </select>
        <input
          className={`gt-input ${styles.costInput}`}
          value={estimated}
          inputMode="decimal"
          placeholder="Orçado (R$)"
          title="Valor orçado / previsto (R$)"
          onChange={(e) => setEstimated(e.target.value)}
          onBlur={() => onUpdate(item.id, { estimated_cost: parseMoney(estimated) ?? 0 })}
        />
        <input
          className={`gt-input ${styles.costInput}`}
          value={finalCost}
          inputMode="decimal"
          placeholder="Pago (R$)"
          title="Valor efetivamente pago (R$)"
          onChange={(e) => setFinalCost(e.target.value)}
          onBlur={() => onUpdate(item.id, { final_cost: parseMoney(finalCost) })}
        />
        <button type="button" className="gt-btn gt-btn-danger gt-btn-sm" onClick={() => onDelete(item.id)} aria-label="Excluir item">
          <Trash2 size={13} />
        </button>
      </div>
    </div>
  );
}
"""

TYPES_ADD = """  // Etapa 1b: datas de transporte (ida/volta) e hospedagem
  trip_leg?: TripLeg | null;
  start_at?: string | null;
  end_at?: string | null;
"""

CSS_MARKER = "/* ===== Etapa 1b: datas de transporte e hospedagem ===== */"
CSS = CSS_MARKER + """
.itemDates {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: flex-end;
  padding: 0.55rem 0.6rem;
  border: 1px dashed var(--bg-sand-300);
  border-radius: 10px;
  background: var(--bg-sand-100);
}
.dateField {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  flex: 1 1 150px;
  min-width: 140px;
}
.dateField > span {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--text-muted);
}
.dateField .gt-input {
  padding: 0.45rem 0.6rem;
  font-size: 0.85rem;
}
.dateHint {
  flex: 1 1 180px;
  font-size: 0.8rem;
  color: var(--text-muted);
  font-style: italic;
  align-self: center;
}
"""

UPDATE_NEW = """    if (err) {
      // Etapa 1b: o banco só aceita uma Ida e uma Volta por viagem
      if (err.code === "23505" && patch.trip_leg) {
        toast.warning(
          `Esta viagem já tem um trecho de ${patch.trip_leg === "ida" ? "Ida" : "Volta"}.`,
          { description: "Mude o outro trecho para \\"Outro trecho\\" antes de marcar este." },
        );
        return load();
      }
      return setError(err.message);
    }"""


def step_sql():
    p = path("sql", "04_etapa1b_datas_transporte_hospedagem.sql")
    if os.path.exists(p):
        results.append("OK (já existia)  sql/04_etapa1b_datas_transporte_hospedagem.sql")
        return
    write(p, SQL)
    results.append("CRIADO           sql/04_etapa1b_datas_transporte_hospedagem.sql")


def step_types():
    p = path("src", "types", "index.ts")
    if not os.path.exists(p):
        results.append("ERRO             src/types/index.ts não encontrado")
        return
    t = read(p)
    if "trip_leg?:" in t:
        results.append("OK (já feito)    src/types/index.ts")
        return
    nl = nl_of(t)
    m = re.search(r"export interface PackageItem \{.*?\n\}", t, re.S)
    if not m:
        results.append("ERRO             types: não achei a interface PackageItem")
        return
    block = m.group(0)
    anchor = re.search(r"[ \t]*created_at: string;\r?\n", block)
    if not anchor:
        results.append("ERRO             types: não achei created_at em PackageItem")
        return
    new_block = block[: anchor.start()] + fix_nl(TYPES_ADD, nl) + block[anchor.start():]
    t = t[: m.start()] + new_block + t[m.end():]
    if "export type TripLeg" not in t:
        pm = re.search(r"export type PackageStatus[^;]*;\r?\n", t)
        if not pm:
            results.append("ERRO             types: não achei PackageStatus")
            return
        t = t[: pm.end()] + 'export type TripLeg = "ida" | "volta";' + nl + t[pm.end():]
    backup(p)
    write(p, t)
    results.append("ALTERADO         src/types/index.ts")


def step_row():
    p = path("src", "components", "package", "PackageItemRow.tsx")
    if not os.path.exists(p):
        results.append("ERRO             PackageItemRow.tsx não encontrado")
        return
    t = read(p)
    if MARK in t:
        results.append("OK (já feito)    src/components/package/PackageItemRow.tsx")
        return
    if "LocationAutocomplete" not in t or "statusSelect" not in t:
        results.append("ERRO             PackageItemRow.tsx diferente do esperado (nada trocado)")
        return
    backup(p)
    write(p, fix_nl(ROW, nl_of(t)))
    results.append("ALTERADO         src/components/package/PackageItemRow.tsx")


def step_client():
    p = path("src", "components", "package", "PackageClient.tsx")
    if not os.path.exists(p):
        results.append("ERRO             PackageClient.tsx não encontrado")
        return
    t = read(p)
    if MARK in t:
        results.append("OK (já feito)    src/components/package/PackageClient.tsx")
        return
    nl = nl_of(t)
    pat = re.compile(
        r"(const updateItem = async \(id: string, patch: Partial<PackageItem>\) => \{.*?\.eq\(\"id\", id\);\s*?\r?\n)"
        r"[ \t]*if \(err\) return setError\(err\.message\);",
        re.S,
    )
    if not pat.search(t):
        results.append("ERRO             PackageClient.tsx: updateItem diferente do esperado (nada trocado)")
        return
    t = pat.sub(lambda m: m.group(1) + fix_nl(UPDATE_NEW, nl), t, count=1)
    if "from \"sonner\"" not in t and "from 'sonner'" not in t:
        anchor = re.search(r'import React[^\n]*\n', t)
        if not anchor:
            results.append("ERRO             PackageClient.tsx: não achei o import do React")
            return
        t = t[: anchor.end()] + 'import { toast } from "sonner";' + nl + t[anchor.end():]
    backup(p)
    write(p, t)
    results.append("ALTERADO         src/components/package/PackageClient.tsx")


def step_css():
    p = path("src", "styles", "Package.module.css")
    if not os.path.exists(p):
        results.append("ERRO             Package.module.css não encontrado")
        return
    t = read(p)
    if CSS_MARKER in t:
        results.append("OK (já feito)    src/styles/Package.module.css")
        return
    nl = nl_of(t)
    backup(p)
    if not t.endswith(("\n", "\r\n")):
        t += nl
    t += nl + fix_nl(CSS, nl)
    write(p, t)
    results.append("ALTERADO         src/styles/Package.module.css")


def main():
    if not os.path.exists(path("package.json")):
        print("Rode este script na pasta raiz do projeto (onde fica o package.json).")
        sys.exit(1)
    step_sql()
    step_types()
    step_row()
    step_client()
    step_css()
    print("Etapa 1b - resultado:")
    for r in results:
        print("  " + r)
    if any(r.startswith("ERRO") for r in results):
        print("\nAlgum passo falhou. Me mande esta saída.")
    else:
        print("\nPronto! Agora rode o SQL no Supabase e depois:  npm run dev")


if __name__ == "__main__":
    main()
