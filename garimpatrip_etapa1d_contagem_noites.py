# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1d: contagem regressiva e noites sem hospedagem.
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 1c3:

    python garimpatrip_etapa1d_contagem_noites.py

O que faz:
  1. src/lib/tripDates.ts: funções tripCountdown (quantos dias faltam) e
     nightsWithoutLodging (noites entre a chegada ao destino e a partida do destino
     que nenhuma hospedagem cobre).
  2. PackageClient.tsx: no card "Rota" do topo aparece "Faltam X dias" (ou "É hoje!",
     "Viagem em andamento", "Viagem encerrada"). Na área Hospedagem aparece um aviso
     leve "X noites sem hospedagem informada" (não bloqueia nada).
  3. Package.module.css: estilos dos dois avisos, na paleta do Garimpa.

Não mexe no banco. Cria backup .bak_etapa1d e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1d"
MARK = "Etapa 1d"
results = []


def path(*parts):
    return os.path.join(ROOT, *parts)


def read(p):
    with io.open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(p, text):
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


def patch_file(rel, replacements):
    p = path(*rel.split("/"))
    if not os.path.exists(p):
        print("ERRO: arquivo não encontrado: " + rel)
        sys.exit(1)
    text = read(p)
    if MARK in text:
        results.append(("JÁ ESTAVA OK", rel))
        return
    nl = nl_of(text)
    new = text
    for old, rep in replacements:
        o = fix_nl(old, nl)
        if o not in new:
            print("ERRO: trecho esperado não encontrado em " + rel + ":\n" + old[:200])
            print("Nada foi alterado. Confira se a Etapa 1c3 foi aplicada.")
            sys.exit(1)
        new = new.replace(o, fix_nl(rep, nl), 1)
    backup(p)
    write(p, new)
    results.append(("ALTERADO", rel))



def append_file(rel, block):
    p = path(*rel.split("/"))
    if not os.path.exists(p):
        print("ERRO: arquivo não encontrado: " + rel)
        sys.exit(1)
    text = read(p)
    if MARK in text:
        results.append(("JÁ ESTAVA OK", rel))
        return
    nl = nl_of(text)
    backup(p)
    sep = "" if text.endswith(("\n", "\r\n")) else nl
    write(p, text + sep + fix_nl(block, nl))
    results.append(("ALTERADO", rel))


# ---------- 1. tripDates.ts ----------
LIB_ADD = """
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
"""

# ---------- 2. PackageClient.tsx ----------
PC_IMPORT_OLD = """import { getTripWindow, hotelsOutsideWindow, promptTripDates, validateDates } from "@/lib/tripDates";"""
PC_IMPORT_NEW = """import { getTripWindow, hotelsOutsideWindow, nightsWithoutLodging, promptTripDates, tripCountdown, validateDates } from "@/lib/tripDates";"""

PC_CALC_OLD = """  const summary = summarizeBudget(
    items,
    Number(selectedTrip?.budget_limit ?? 0),
  );
"""
PC_CALC_NEW = """  const summary = summarizeBudget(
    items,
    Number(selectedTrip?.budget_limit ?? 0),
  );
  // Etapa 1d: contagem regressiva e noites sem hospedagem
  const countdown = tripCountdown(selectedTrip?.start_date, selectedTrip?.end_date);
  const missingNights = nightsWithoutLodging(items);
"""

PC_ROTA_OLD = """                  {selectedTrip.travelers_count} viajante(s)
                </span>
"""
PC_ROTA_NEW = """                  {selectedTrip.travelers_count} viajante(s)
                </span>
                {countdown && (
                  <span className={styles.countdown}>{countdown}</span>
                )}
"""

PC_AREA_OLD = """                    {cat.id === 7 && <CurrencyRates />}
"""
PC_AREA_NEW = """                    {cat.id === 7 && <CurrencyRates />}
                    {cat.id === 2 && missingNights > 0 && (
                      <p className={styles.lodgingGap}>
                        {missingNights === 1
                          ? "1 noite sem hospedagem informada"
                          : `${missingNights} noites sem hospedagem informada`}
                      </p>
                    )}
"""

# ---------- 3. Package.module.css ----------
CSS_ADD = """
/* Etapa 1d: contagem regressiva e noites sem hospedagem */
.countdown {
  align-self: flex-start;
  margin-top: 0.35rem;
  padding: 0.15rem 0.6rem;
  border-radius: 999px;
  background: var(--brand-yellow-soft);
  border: 1px solid var(--brand-yellow);
  color: var(--text-dark);
  font-size: 0.75rem;
  font-weight: 800;
}

.lodgingGap {
  margin: 0 0 0.6rem;
  padding: 0.35rem 0.7rem;
  border-radius: 8px;
  background: var(--cat-hotel-bg);
  border: 1px dashed var(--cat-hotel-border);
  color: var(--cat-hotel-text);
  font-size: 0.78rem;
  font-weight: 700;
}
"""

if not os.path.exists(path("package.json")):
    print("ERRO: rode este script na pasta raiz do projeto (onde fica o package.json).")
    sys.exit(1)

append_file("src/lib/tripDates.ts", LIB_ADD)
patch_file("src/components/package/PackageClient.tsx", [
    (PC_IMPORT_OLD, PC_IMPORT_NEW), (PC_CALC_OLD, PC_CALC_NEW),
    (PC_ROTA_OLD, PC_ROTA_NEW), (PC_AREA_OLD, PC_AREA_NEW)])
append_file("src/styles/Package.module.css", CSS_ADD)

print("")
print("GarimpaTrip - Etapa 1d concluída")
print("-" * 50)
for status, rel in results:
    print("  {:<16} {}".format(status, rel))
print("-" * 50)
print("Backups: arquivos com final " + SUFFIX)
print("Banco de dados: nenhuma alteração.")
