#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2g: itens fora do novo período voltam para os cards (Python 3.9+)

O que faz:
  Sempre que as datas da viagem mudarem (Ida/Volta no Transporte Principal,
  horário de chegada ao destino ou de partida do destino):
    1. Itens do calendário que caírem FORA dos novos dias saem do calendário
       e voltam para os cards (o item NÃO é apagado; vai para a bandeja).
    2. Itens que continuam no dia, mas com horário antes da nova chegada ou
       depois da nova partida, perdem só o horário (ficam no mesmo dia).
    3. Um toast avisa quais itens foram afetados.
  Também confere ao abrir o pacote (caso as datas tenham mudado em outra tela).
  Se a viagem ficar sem datas (ex.: apagou a Ida), nada é mexido: as posições
  voltam a aparecer quando as datas forem informadas de novo.

Sem SQL. Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa2g

Uso (na raiz do projeto, depois da Etapa 2f2):
    python garimpatrip_etapa2g_fora_do_periodo.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
LEGENDA = []
MARK = "Etapa 2g"


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, txt):
    bak = p(rel) + ".bak_etapa2g"
    if not os.path.exists(bak):
        shutil.copy2(p(rel), bak)
    with open(p(rel), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    LEGENDA.append("  ALTERADO         " + rel)


def must_replace(txt, old, new, rel, desc):
    if old not in txt:
        print("ERRO: não encontrei o trecho esperado em %s (%s)." % (rel, desc))
        print("      Nada foi alterado neste arquivo.")
        sys.exit(1)
    return txt.replace(old, new, 1)


if not os.path.isfile(p("package.json")):
    print("ERRO: rode na raiz do projeto (onde fica o package.json).")
    sys.exit(1)
if not os.path.isfile(p("src/components/package/MonthCalendar.tsx")):
    print("ERRO: a Etapa 2f ainda não foi aplicada. Rode a 2f antes desta.")
    sys.exit(1)

# ---------------------------------------------------------------- calendar.ts
CAL = "src/lib/calendar.ts"
cal = read(CAL)
CAL_FN = '''

// Etapa 2g: itens do calendário que não cabem mais no período da viagem
/** outside: dia fora do período (voltam para os cards). badTime: dia ok, horário antes da chegada/depois da partida. */
export function calendarConflicts(items: PackageItem[], days: string[]): { outside: PackageItem[]; badTime: PackageItem[] } {
  const valid = new Set(days);
  const outside: PackageItem[] = [];
  const badTime: PackageItem[] = [];
  for (const i of items) {
    const d = day(i.cal_date);
    if (!d) continue;
    if (!valid.has(d)) {
      outside.push(i);
      continue;
    }
    if (i.cal_time && timeProblemFor(timeLimits(items, d), i.cal_time)) badTime.push(i);
  }
  return { outside, badTime };
}
'''
if "export function calendarConflicts" not in cal:
    write(CAL, cal.rstrip("\n") + CAL_FN)

# ---------------------------------------------------------- PackageClient.tsx
PC = "src/components/package/PackageClient.tsx"
pc = read(PC)
orig = pc

if "calendarConflicts" not in pc:
    pc = must_replace(
        pc,
        'import React, { useCallback, useEffect, useState } from "react";',
        'import React, { useCallback, useEffect, useRef, useState } from "react";',
        PC, "import do React")
    pc = must_replace(
        pc,
        'import { calendarDays, dayLabel, timeLimits, timeProblemFor } from "@/lib/calendar"; // Etapa 2d / 2d2',
        'import { calendarConflicts, calendarDays, dayLabel, timeLimits, timeProblemFor } from "@/lib/calendar"; // Etapa 2d / 2d2 / 2g',
        PC, "import do calendar")

    EFFECT = '''  // Etapa 2g: as datas da viagem mudaram -> itens fora do novo período voltam para os cards
  // (o item nunca é apagado). Horário fora da chegada/partida: perde só o horário.
  const reconcilingRef = useRef(false);
  const lastReconcileRef = useRef("");
  useEffect(() => {
    if (!supabase || !selectedId || reconcilingRef.current) return;
    const own = items.filter((i) => i.trip_id === selectedId);
    if (own.length === 0) return;
    const days = calendarDays(own, selectedTrip);
    if (days.length === 0) return; // viagem sem datas: mantém as posições até as datas voltarem
    const { outside, badTime } = calendarConflicts(own, days);
    if (outside.length === 0 && badTime.length === 0) return;
    const signature =
      outside.map((i) => `o${i.id}`).concat(badTime.map((i) => `t${i.id}`)).join(",") +
      `|${days[0]}|${days[days.length - 1]}`;
    if (lastReconcileRef.current === signature) return; // já tentou (não repete se o banco falhar)
    lastReconcileRef.current = signature;
    reconcilingRef.current = true;
    const patches: { id: string; patch: Partial<PackageItem> }[] = [
      ...outside.map((i) => ({ id: i.id, patch: { cal_date: null, cal_time: null, cal_order: null, cal_duration_min: null } })),
      ...badTime.map((i) => ({ id: i.id, patch: { cal_time: null } })),
    ];
    const names = (list: PackageItem[]) => {
      const shown = list.slice(0, 4).map((i) => i.title.slice(0, 40)).join(", ");
      return list.length > 4 ? `${shown} e mais ${list.length - 4}` : shown;
    };
    (async () => {
      const results = await Promise.all(
        patches.map(({ id, patch }) => supabase.from("package_items").update(patch).eq("id", id)),
      );
      reconcilingRef.current = false;
      const failed = results.find((r) => r.error);
      if (failed?.error) {
        toast.error("Não foi possível ajustar o calendário às novas datas.", { description: failed.error.message, duration: 8000 });
        return;
      }
      const map = new Map(patches.map((x) => [x.id, x.patch]));
      setItems((prev) => prev.map((i) => (map.has(i.id) ? { ...i, ...map.get(i.id) } : i)));
      if (outside.length > 0) {
        toast.warning(
          outside.length === 1 ? "1 item voltou para os cards." : `${outside.length} itens voltaram para os cards.`,
          {
            duration: 12000,
            description: `As datas da viagem agora são ${dayLabel(days[0])} a ${dayLabel(days[days.length - 1])}. ${names(outside)}: continuam guardados e podem voltar ao calendário.`,
          },
        );
      }
      if (badTime.length > 0) {
        toast.info(
          badTime.length === 1 ? "Horário removido de 1 item." : `Horário removido de ${badTime.length} itens.`,
          {
            duration: 10000,
            description: `${names(badTime)}: o horário ficou antes da chegada ou depois da partida. Continuam no mesmo dia; use o lápis para escolher outro horário.`,
          },
        );
      }
    })();
  }, [items, selectedTrip, selectedId, supabase]);

  if (!authLoading && !user) {'''
    pc = must_replace(pc, "  if (!authLoading && !user) {", EFFECT, PC, "início da tela de login")

if pc != orig:
    write(PC, pc)

print("-" * 50)
if LEGENDA:
    for l in LEGENDA:
        print(l)
else:
    print("  (nada a fazer: a Etapa 2g já estava aplicada)")
print("-" * 50)
print("Backups: arquivos com final .bak_etapa2g")
print("Banco de dados: nenhuma alteração.")
print("")
print("Teste: npx tsc --noEmit  (sem mensagens = tudo certo)  e depois  npm run dev")
