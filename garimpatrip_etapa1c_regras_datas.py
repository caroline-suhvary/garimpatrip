# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1c: regras de datas da viagem.
Compatível com Python 3.9+. Rode na pasta raiz do projeto (onde fica o package.json),
DEPOIS das etapas 1b e 1b2:

    python garimpatrip_etapa1c_regras_datas.py

O que faz:
  1. Cria src/lib/tripDates.ts com as regras:
       - chegada ao destino = chegada da Ida; partida do destino = saída da Volta
       - chegada do trecho não pode ser antes da saída
       - Volta não pode sair antes da chegada da Ida
       - check-out depois do check-in
       - hospedagem só entre a chegada ao destino e a partida do destino
  2. PackageClient.tsx: bloqueia o salvamento com toast quando a regra é quebrada;
     ao mudar Ida/Volta, avisa hospedagens que ficaram fora do período e pergunta
     (toast que fica até você escolher) se o roteiro deve usar as datas das passagens.
  3. PackageItemRow.tsx: se o salvamento for bloqueado, o campo volta ao valor anterior.

Não mexe no banco. Cria backup .bak_etapa1c e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import re
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1c"
MARK = "Etapa 1c"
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


LIB = '// Etapa 1c: regras de datas da viagem.\n// A Ida e a Volta do Transporte Principal definem o período da viagem:\n//   - chegada ao destino  = chegada da Ida (ou saída da Ida, se a chegada não foi informada)\n//   - partida do destino  = saída da Volta\n// A hospedagem precisa caber entre a chegada ao destino e a partida do destino.\nimport type { PackageItem } from \'@/types\';\n\nconst day = (v?: string | null) => (v ? v.slice(0, 10) : null);\nconst minute = (v?: string | null) => (v ? v.replace(\' \', \'T\').slice(0, 16) : null);\n\n/** "2027-03-16" -> "16/03/2027" */\nexport const brDate = (v?: string | null) => {\n  const d = day(v);\n  return d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : \'\';\n};\n\nexport interface TripWindow {\n  /** Data e hora da chegada ao destino (Ida) */\n  arrival: string | null;\n  /** Data e hora da partida do destino (Volta) */\n  departure: string | null;\n  /** Primeiro dia da viagem (saída da Ida) */\n  tripStart: string | null;\n  /** Último dia da viagem (chegada da Volta ou, se vazia, saída da Volta) */\n  tripEnd: string | null;\n}\n\nexport function getTripWindow(items: PackageItem[]): TripWindow {\n  const ida = items.find((i) => i.category_id === 1 && i.trip_leg === \'ida\');\n  const volta = items.find((i) => i.category_id === 1 && i.trip_leg === \'volta\');\n  return {\n    arrival: minute(ida?.end_at ?? ida?.start_at ?? null),\n    departure: minute(volta?.start_at ?? null),\n    tripStart: day(ida?.start_at ?? null),\n    tripEnd: day(volta?.end_at ?? volta?.start_at ?? null),\n  };\n}\n\n/**\n * Confere se a alteração pode ser salva. Devolve null se estiver tudo certo\n * ou { title, description } com o motivo do bloqueio.\n */\nexport function validateDates(\n  item: PackageItem,\n  patch: Partial<PackageItem>,\n  items: PackageItem[],\n): { title: string; description: string } | null {\n  const next = { ...item, ...patch } as PackageItem;\n  const others = items.map((i) => (i.id === item.id ? next : i));\n  const w = getTripWindow(others);\n\n  // Transporte: Ida / Volta\n  if (next.category_id === 1 && next.trip_leg) {\n    const s = minute(next.start_at);\n    const e = minute(next.end_at);\n    if (s && e && e < s) {\n      return {\n        title: \'A chegada não pode ser antes da saída.\',\n        description: \'Confira a data e a hora deste trecho. Em voos noturnos, a chegada costuma ser no dia seguinte.\',\n      };\n    }\n    if (w.arrival && w.departure && w.departure < w.arrival) {\n      return {\n        title: \'A Volta não pode sair antes da chegada da Ida.\',\n        description: `Chegada ao destino: ${brDate(w.arrival)} · Partida do destino: ${brDate(w.departure)}.`,\n      };\n    }\n  }\n\n  // Hospedagem: check-in / check-out\n  if (next.category_id === 2) {\n    const ci = day(next.start_at);\n    const co = day(next.end_at);\n    if (ci && co && co <= ci) {\n      return {\n        title: \'O check-out precisa ser depois do check-in.\',\n        description: \'Confira as datas desta hospedagem.\',\n      };\n    }\n    const arr = day(w.arrival);\n    const dep = day(w.departure);\n    if ((ci && arr && ci < arr) || (co && arr && co < arr)) {\n      return {\n        title: \'Hospedagem antes da chegada ao destino.\',\n        description: `Sua chegada ao destino é em ${brDate(arr)}. Ajuste o check-in ou a Ida no Transporte Principal.`,\n      };\n    }\n    if ((co && dep && co > dep) || (ci && dep && ci > dep)) {\n      return {\n        title: \'Hospedagem depois da partida do destino.\',\n        description: `Sua partida do destino é em ${brDate(dep)}. Ajuste o check-out ou a Volta no Transporte Principal.`,\n      };\n    }\n  }\n  return null;\n}\n\n/** Hospedagens que ficaram fora do período depois de mudar a Ida ou a Volta. */\nexport function hotelsOutsideWindow(items: PackageItem[]): PackageItem[] {\n  const w = getTripWindow(items);\n  const arr = day(w.arrival);\n  const dep = day(w.departure);\n  return items.filter((i) => {\n    if (i.category_id !== 2) return false;\n    const ci = day(i.start_at);\n    const co = day(i.end_at);\n    return Boolean((arr && ((ci && ci < arr) || (co && co < arr))) || (dep && ((co && co > dep) || (ci && ci > dep))));\n  });\n}\n'

UPDATE = '  // Etapa 1c: confere as regras de datas antes de salvar\n  const askTripDates = (nextItems: PackageItem[]) => {\n    if (!supabase || !selectedTrip) return;\n    const w = getTripWindow(nextItems);\n    if (!w.tripStart || !w.tripEnd) return;\n    if (w.tripStart === selectedTrip.start_date && w.tripEnd === selectedTrip.end_date) return;\n    const tripId = selectedTrip.id;\n    toast("As datas das passagens são diferentes das datas do roteiro.", {\n      id: `trip-dates-${tripId}`,\n      duration: Infinity,\n      description: `Passagens: ${brDate(w.tripStart)} a ${brDate(w.tripEnd)} · Roteiro: ${\n        selectedTrip.start_date ? brDate(selectedTrip.start_date) : "sem data"\n      } a ${selectedTrip.end_date ? brDate(selectedTrip.end_date) : "sem data"}. Qual período você quer manter?`,\n      action: {\n        label: "Usar das passagens",\n        onClick: async () => {\n          const { error: err } = await supabase\n            .from("trips")\n            .update({ start_date: w.tripStart, end_date: w.tripEnd })\n            .eq("id", tripId);\n          if (err) return toast.error("Não foi possível atualizar as datas.", { description: err.message });\n          await reloadTrips();\n          toast.success("Datas do roteiro atualizadas.");\n        },\n      },\n      cancel: { label: "Manter do roteiro", onClick: () => {} },\n    });\n  };\n\n  const updateItem = async (id: string, patch: Partial<PackageItem>): Promise<boolean> => {\n    if (!supabase) return false;\n    const current = items.find((i) => i.id === id);\n    if (current) {\n      const problem = validateDates(current, patch, items);\n      if (problem) {\n        toast.error(problem.title, { description: problem.description, duration: 8000 });\n        return false;\n      }\n    }\n    const { error: err } = await supabase\n      .from("package_items")\n      .update(patch)\n      .eq("id", id);\n    if (err) {\n      // Etapa 1b: o banco só aceita uma Ida e uma Volta por viagem\n      if (err.code === "23505" && patch.trip_leg) {\n        toast.warning(\n          `Esta viagem já tem um trecho de ${patch.trip_leg === "ida" ? "Ida" : "Volta"}.`,\n          { description: "Mude o outro trecho para \\"Outro trecho\\" antes de marcar este." },\n        );\n        load();\n        return false;\n      }\n      setError(err.message);\n      return false;\n    }\n    const nextItems = items.map((i) => (i.id === id ? { ...i, ...patch } : i));\n    setItems(nextItems);\n\n    const touchedLeg =\n      current?.category_id === 1 &&\n      ("start_at" in patch || "end_at" in patch || "trip_leg" in patch);\n    if (touchedLeg) {\n      const outside = hotelsOutsideWindow(nextItems);\n      if (outside.length > 0) {\n        toast.warning("Hospedagem fora do período da viagem.", {\n          duration: 10000,\n          description: `${outside.map((h) => h.title).join(", ")}: ajuste o check-in e o check-out.`,\n        });\n      }\n      askTripDates(nextItems);\n    }\n    return true;\n  };\n'

ROW_SAVE_OLD = re.compile(
    r"[ \t]*const saveStart = \(\) => \{.*?\n[ \t]*\};\r?\n[ \t]*const saveEnd = \(\) => \{.*?\n[ \t]*\};\r?\n",
    re.S,
)
ROW_SAVE_NEW = """  // Etapa 1c: se a regra de datas bloquear, o campo volta ao valor anterior
  const saveStart = async () => {
    const value = toDb(startAt);
    if (value === (item.start_at ?? null)) return;
    const ok = await onUpdate(item.id, { start_at: value });
    if (ok === false) setStartAt(toInput(item.start_at));
  };
  const saveEnd = async () => {
    const value = toDb(endAt);
    if (value === (item.end_at ?? null)) return;
    const ok = await onUpdate(item.id, { end_at: value });
    if (ok === false) setEndAt(toInput(item.end_at));
  };
"""


def step_lib():
    p = path("src", "lib", "tripDates.ts")
    if os.path.exists(p):
        results.append("OK (já existia)  src/lib/tripDates.ts")
        return
    write(p, LIB)
    results.append("CRIADO           src/lib/tripDates.ts")


def step_row():
    p = path("src", "components", "package", "PackageItemRow.tsx")
    if not os.path.exists(p):
        results.append("ERRO             PackageItemRow.tsx não encontrado")
        return
    t = read(p)
    if MARK in t:
        results.append("OK (já feito)    src/components/package/PackageItemRow.tsx")
        return
    nl = nl_of(t)
    old_type = "onUpdate: (id: string, patch: Partial<PackageItem>) => void;"
    if old_type not in t or not ROW_SAVE_OLD.search(t):
        results.append("ERRO             PackageItemRow.tsx diferente do esperado - rode a 1b antes (nada trocado)")
        return
    t = t.replace(old_type, "onUpdate: (id: string, patch: Partial<PackageItem>) => Promise<boolean> | boolean | void;")
    t = ROW_SAVE_OLD.sub(lambda m: fix_nl(ROW_SAVE_NEW, nl), t, count=1)
    backup(p)
    write(p, t)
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
        r"[ \t]*const updateItem = async \(id: string, patch: Partial<PackageItem>\) => \{.*?\r?\n  \};\r?\n",
        re.S,
    )
    if not pat.search(t) or "Etapa 1b" not in t:
        results.append("ERRO             PackageClient.tsx: updateItem diferente do esperado - rode a 1b antes (nada trocado)")
        return
    t = pat.sub(lambda m: fix_nl(UPDATE, nl), t, count=1)

    # reload das viagens (para atualizar as datas do roteiro)
    hook = re.search(r"(\n[ \t]*loading: tripsLoading,\r?\n)", t)
    if not hook:
        results.append("ERRO             PackageClient.tsx: não achei o useTrips (nada trocado)")
        return
    t = t[: hook.end()] + "    reload: reloadTrips," + nl + t[hook.end():]

    imp = re.search(r'import \{ formatBRL[^\n]*\n', t)
    if not imp:
        results.append("ERRO             PackageClient.tsx: não achei o import de format")
        return
    t = (t[: imp.end()]
         + 'import { brDate, getTripWindow, hotelsOutsideWindow, validateDates } from "@/lib/tripDates";' + nl
         + t[imp.end():])
    backup(p)
    write(p, t)
    results.append("ALTERADO         src/components/package/PackageClient.tsx")


def main():
    if not os.path.exists(path("package.json")):
        print("Rode este script na pasta raiz do projeto (onde fica o package.json).")
        sys.exit(1)
    step_lib()
    step_row()
    step_client()
    print("Etapa 1c - resultado:")
    for r in results:
        print("  " + r)
    if any(r.startswith("ERRO") for r in results):
        print("\nAlgum passo falhou. Me mande esta saída.")
    else:
        print("\nPronto! Agora rode:  npm run dev")


if __name__ == "__main__":
    main()
