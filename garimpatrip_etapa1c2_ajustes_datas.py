# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1c2: ajustes das regras de datas e do toast com botões.
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 1c:

    python garimpatrip_etapa1c2_ajustes_datas.py

O que faz:
  1. src/lib/tripDates.ts: o período do roteiro passa a ser SAÍDA da Ida -> SAÍDA da Volta
     (datas de embarque). Roteiro sem datas é preenchido sozinho; se já tiver datas
     diferentes, aparece o toast com escolha.
  2. PackageClient.tsx: o toast de "datas diferentes" só aparece quando você muda a
     SAÍDA (embarque) da Ida ou da Volta, não mais ao preencher a chegada.
  3. PackageItemRow.tsx: na hospedagem, a data é conferida e salva assim que você
     escolhe no calendário (sem precisar clicar fora).
  4. DiscoverClient.tsx: ao guardar um voo, o roteiro recebe as datas de embarque
     (ou pergunta, se já tiver outras).
  5. globals.css: toast com botões fica legível (texto em cima, botões embaixo).

Não mexe no banco. Cria backup .bak_etapa1c2 e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import re
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1c2"
MARK = "Etapa 1c2"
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


LIB = '// Etapa 1c / 1c2: regras de datas da viagem.\n// A Ida e a Volta do Transporte Principal definem o período da viagem:\n//   - chegada ao destino  = chegada da Ida (ou saída da Ida, se a chegada não foi informada)\n//   - partida do destino  = saída da Volta\n// A hospedagem precisa caber entre a chegada ao destino e a partida do destino.\nimport { toast } from \'sonner\';\nimport type { SupabaseClient } from \'@supabase/supabase-js\';\nimport type { PackageItem, Trip } from \'@/types\';\n\nconst day = (v?: string | null) => (v ? v.slice(0, 10) : null);\nconst minute = (v?: string | null) => (v ? v.replace(\' \', \'T\').slice(0, 16) : null);\n\n/** "2027-03-16" -> "16/03/2027" */\nexport const brDate = (v?: string | null) => {\n  const d = day(v);\n  return d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : \'\';\n};\n\nexport interface TripWindow {\n  /** Data e hora da chegada ao destino (Ida) */\n  arrival: string | null;\n  /** Data e hora da partida do destino (Volta) */\n  departure: string | null;\n  /** Primeiro dia da viagem (saída da Ida) */\n  tripStart: string | null;\n  /** Último dia da viagem (saída da Volta) */\n  tripEnd: string | null;\n}\n\nexport function getTripWindow(items: PackageItem[]): TripWindow {\n  const ida = items.find((i) => i.category_id === 1 && i.trip_leg === \'ida\');\n  const volta = items.find((i) => i.category_id === 1 && i.trip_leg === \'volta\');\n  return {\n    arrival: minute(ida?.end_at ?? ida?.start_at ?? null),\n    departure: minute(volta?.start_at ?? null),\n    tripStart: day(ida?.start_at ?? null),\n    tripEnd: day(volta?.start_at ?? null),\n  };\n}\n\n/**\n * Confere se a alteração pode ser salva. Devolve null se estiver tudo certo\n * ou { title, description } com o motivo do bloqueio.\n */\nexport function validateDates(\n  item: PackageItem,\n  patch: Partial<PackageItem>,\n  items: PackageItem[],\n): { title: string; description: string } | null {\n  const next = { ...item, ...patch } as PackageItem;\n  const others = items.map((i) => (i.id === item.id ? next : i));\n  const w = getTripWindow(others);\n\n  // Transporte: Ida / Volta\n  if (next.category_id === 1 && next.trip_leg) {\n    const s = minute(next.start_at);\n    const e = minute(next.end_at);\n    if (s && e && e < s) {\n      return {\n        title: \'A chegada não pode ser antes da saída.\',\n        description: \'Confira a data e a hora deste trecho. Em voos noturnos, a chegada costuma ser no dia seguinte.\',\n      };\n    }\n    if (w.arrival && w.departure && w.departure < w.arrival) {\n      return {\n        title: \'A Volta não pode sair antes da chegada da Ida.\',\n        description: `Chegada ao destino: ${brDate(w.arrival)} · Partida do destino: ${brDate(w.departure)}.`,\n      };\n    }\n  }\n\n  // Hospedagem: check-in / check-out\n  if (next.category_id === 2) {\n    const ci = day(next.start_at);\n    const co = day(next.end_at);\n    if (ci && co && co <= ci) {\n      return {\n        title: \'O check-out precisa ser depois do check-in.\',\n        description: \'Confira as datas desta hospedagem.\',\n      };\n    }\n    const arr = day(w.arrival);\n    const dep = day(w.departure);\n    if ((ci && arr && ci < arr) || (co && arr && co < arr)) {\n      return {\n        title: \'Hospedagem antes da chegada ao destino.\',\n        description: `Sua chegada ao destino é em ${brDate(arr)}. Ajuste o check-in ou a Ida no Transporte Principal.`,\n      };\n    }\n    if ((co && dep && co > dep) || (ci && dep && ci > dep)) {\n      return {\n        title: \'Hospedagem depois da partida do destino.\',\n        description: `Sua partida do destino é em ${brDate(dep)}. Ajuste o check-out ou a Volta no Transporte Principal.`,\n      };\n    }\n  }\n  return null;\n}\n\n/** Hospedagens que ficaram fora do período depois de mudar a Ida ou a Volta. */\nexport function hotelsOutsideWindow(items: PackageItem[]): PackageItem[] {\n  const w = getTripWindow(items);\n  const arr = day(w.arrival);\n  const dep = day(w.departure);\n  return items.filter((i) => {\n    if (i.category_id !== 2) return false;\n    const ci = day(i.start_at);\n    const co = day(i.end_at);\n    return Boolean((arr && ((ci && ci < arr) || (co && co < arr))) || (dep && ((co && co > dep) || (ci && ci > dep))));\n  });\n}\n\n/**\n * Etapa 1c2: compara as datas de embarque (saída da Ida e saída da Volta) com as do roteiro.\n * - Roteiro sem datas: preenche sozinho e avisa.\n * - Datas diferentes: toast que fica até a pessoa escolher qual período manter.\n */\nexport function promptTripDates(\n  supabase: SupabaseClient,\n  trip: Trip | null | undefined,\n  tripStart: string | null,\n  tripEnd: string | null,\n  onSaved?: () => void | Promise<void>,\n) {\n  if (!trip || !tripStart || !tripEnd) return;\n  if (tripStart === trip.start_date && tripEnd === trip.end_date) return;\n\n  const save = async () => {\n    const { error } = await supabase\n      .from(\'trips\')\n      .update({ start_date: tripStart, end_date: tripEnd })\n      .eq(\'id\', trip.id);\n    if (error) {\n      toast.error(\'Não foi possível atualizar as datas do roteiro.\', { description: error.message });\n      return false;\n    }\n    if (onSaved) await onSaved();\n    return true;\n  };\n\n  if (!trip.start_date && !trip.end_date) {\n    save().then((ok) => {\n      if (ok) toast.success(`Datas do roteiro definidas pelas passagens: ${brDate(tripStart)} a ${brDate(tripEnd)}.`);\n    });\n    return;\n  }\n\n  toast(\'Datas das passagens diferentes das do roteiro\', {\n    id: `trip-dates-${trip.id}`,\n    duration: Infinity,\n    className: \'gt-toast-choice\',\n    description: `Passagens: ${brDate(tripStart)} a ${brDate(tripEnd)}. Roteiro: ${brDate(trip.start_date) || "sem data"} a ${brDate(trip.end_date) || "sem data"}. Qual período manter?`,\n    action: {\n      label: \'Usar das passagens\',\n      onClick: () => {\n        save().then((ok) => {\n          if (ok) toast.success(\'Datas do roteiro atualizadas.\');\n        });\n      },\n    },\n    cancel: { label: \'Manter do roteiro\', onClick: () => {} },\n  });\n}\n'

ASK_NEW = """  // Etapa 1c2: pergunta sobre as datas do roteiro (só quando muda o embarque)
  const askTripDates = (nextItems: PackageItem[]) => {
    if (!supabase || !selectedTrip) return;
    const w = getTripWindow(nextItems);
    promptTripDates(supabase, selectedTrip, w.tripStart, w.tripEnd, reloadTrips);
  };

"""

TRIGGER_OLD = """      askTripDates(nextItems);"""
TRIGGER_NEW = """      if ("start_at" in patch || "trip_leg" in patch) askTripDates(nextItems);"""

PICK = """  // Etapa 1c2: na hospedagem, confere e salva assim que a data é escolhida
  const pickDate = async (which: 'start' | 'end', v: string) => {
    if (which === 'start') setStartAt(v);
    else setEndAt(v);
    if (v && Number(v.slice(0, 4)) < 1900) return; // ainda digitando o ano
    const value = toDb(v);
    const prev = (which === 'start' ? item.start_at : item.end_at) ?? null;
    if (value === prev) return;
    const ok = await onUpdate(item.id, which === 'start' ? { start_at: value } : { end_at: value });
    if (ok === false) (which === 'start' ? setStartAt : setEndAt)(toInput(prev));
  };
"""

DISCOVER_OLD = re.compile(r"(\n[ \t]*toast\.success\(`Ida e Volta guardadas em[^\n]*\n.*?\n[ \t]*\}\);\r?\n)", re.S)
DISCOVER_ADD = """      // Etapa 1c2: o roteiro recebe as datas de embarque da cotação
      if (activeTrip) {
        promptTripDates(supabase, activeTrip, departAt ? departAt.slice(0, 10) : null, returnAt ? returnAt.slice(0, 10) : null, reload);
      }
"""

CSS_MARKER = "/* ===== Etapa 1c2: toast com botões legível ===== */"
CSS = CSS_MARKER + """
[data-sonner-toast][data-styled="true"]:has([data-button]) {
  flex-wrap: wrap;
  align-items: flex-start;
  row-gap: 0.75rem;
  padding: 1rem 1.1rem;
}
[data-sonner-toast][data-styled="true"]:has([data-button]) [data-content] {
  flex: 1 1 100%;
  gap: 0.3rem;
}
[data-sonner-toast][data-styled="true"]:has([data-button]) [data-description] {
  line-height: 1.4;
}
[data-sonner-toast][data-styled="true"]:has([data-button]) [data-button][data-cancel] {
  margin-left: auto;
}
[data-sonner-toast][data-styled="true"] [data-button] {
  height: 2rem;
  white-space: nowrap;
  font-size: 0.8rem;
}
"""


def step_lib():
    p = path("src", "lib", "tripDates.ts")
    if not os.path.exists(p):
        results.append("ERRO             src/lib/tripDates.ts não encontrado - rode a 1c antes")
        return
    t = read(p)
    if MARK in t:
        results.append("OK (já feito)    src/lib/tripDates.ts")
        return
    backup(p)
    write(p, fix_nl(LIB, nl_of(t)))
    results.append("ALTERADO         src/lib/tripDates.ts")


def step_client():
    p = path("src", "components", "package", "PackageClient.tsx")
    t = read(p) if os.path.exists(p) else ""
    if MARK in t:
        results.append("OK (já feito)    src/components/package/PackageClient.tsx")
        return
    nl = nl_of(t)
    pat = re.compile(r"[ \t]*// Etapa 1c: confere as regras de datas antes de salvar\r?\n.*?(?=[ \t]*const updateItem = async)", re.S)
    if not pat.search(t) or TRIGGER_OLD not in t:
        results.append("ERRO             PackageClient.tsx diferente do esperado - rode a 1c antes (nada trocado)")
        return
    t = pat.sub(lambda m: fix_nl(ASK_NEW, nl), t, count=1)
    t = t.replace(TRIGGER_OLD, TRIGGER_NEW, 1)
    t = t.replace(
        'import { brDate, getTripWindow, hotelsOutsideWindow, validateDates } from "@/lib/tripDates";',
        'import { getTripWindow, hotelsOutsideWindow, promptTripDates, validateDates } from "@/lib/tripDates";',
    )
    backup(p)
    write(p, t)
    results.append("ALTERADO         src/components/package/PackageClient.tsx")


def step_row():
    p = path("src", "components", "package", "PackageItemRow.tsx")
    t = read(p) if os.path.exists(p) else ""
    if MARK in t:
        results.append("OK (já feito)    src/components/package/PackageItemRow.tsx")
        return
    nl = nl_of(t)
    old_s = 'onChange={(e) => setStartAt(e.target.value)} onBlur={saveStart} />'
    old_e = 'onChange={(e) => setEndAt(e.target.value)} onBlur={saveEnd} />'
    lines = t.split(nl)
    changed = 0
    for i, ln in enumerate(lines):
        if 'type="date"' in ln and old_s in ln:
            lines[i] = ln.replace(old_s, "onChange={(e) => pickDate('start', e.target.value)} />")
            changed += 1
        elif 'type="date"' in ln and old_e in ln:
            lines[i] = ln.replace(old_e, "onChange={(e) => pickDate('end', e.target.value)} />")
            changed += 1
    t2 = nl.join(lines)
    anchor = re.search(r"\n[ \t]*return \(\r?\n[ \t]*<div className=\{styles\.item\}>", t2)
    if changed != 2 or not anchor:
        results.append("ERRO             PackageItemRow.tsx diferente do esperado - rode a 1c antes (nada trocado)")
        return
    t2 = t2[: anchor.start() + 1] + fix_nl(PICK, nl) + nl + t2[anchor.start() + 1:]
    backup(p)
    write(p, t2)
    results.append("ALTERADO         src/components/package/PackageItemRow.tsx")


def step_discover():
    p = path("src", "components", "discover", "DiscoverClient.tsx")
    t = read(p) if os.path.exists(p) else ""
    if MARK in t:
        results.append("OK (já feito)    src/components/discover/DiscoverClient.tsx")
        return
    nl = nl_of(t)
    m = DISCOVER_OLD.search(t)
    if not m or "Etapa 1b2" not in t:
        results.append("ERRO             DiscoverClient.tsx diferente do esperado - rode a 1b2 antes (nada trocado)")
        return
    t = t[: m.end()] + fix_nl(DISCOVER_ADD, nl) + t[m.end():]
    imp = re.search(r'import \{ formatBRL[^\n]*\n', t)
    if not imp:
        results.append("ERRO             DiscoverClient.tsx: não achei o import de format")
        return
    t = t[: imp.end()] + 'import { promptTripDates } from "@/lib/tripDates";' + nl + t[imp.end():]
    backup(p)
    write(p, t)
    results.append("ALTERADO         src/components/discover/DiscoverClient.tsx")


def step_css():
    p = path("src", "styles", "globals.css")
    t = read(p) if os.path.exists(p) else ""
    if CSS_MARKER in t:
        results.append("OK (já feito)    src/styles/globals.css")
        return
    if not t:
        results.append("ERRO             src/styles/globals.css não encontrado")
        return
    nl = nl_of(t)
    backup(p)
    if not t.endswith(("\n", "\r\n")):
        t += nl
    t += nl + fix_nl(CSS, nl)
    write(p, t)
    results.append("ALTERADO         src/styles/globals.css")


def main():
    if not os.path.exists(path("package.json")):
        print("Rode este script na pasta raiz do projeto (onde fica o package.json).")
        sys.exit(1)
    step_lib()
    step_client()
    step_row()
    step_discover()
    step_css()
    print("Etapa 1c2 - resultado:")
    for r in results:
        print("  " + r)
    if any(r.startswith("ERRO") for r in results):
        print("\nAlgum passo falhou. Me mande esta saída.")
    else:
        print("\nPronto! Agora rode:  npm run dev")


if __name__ == "__main__":
    main()
