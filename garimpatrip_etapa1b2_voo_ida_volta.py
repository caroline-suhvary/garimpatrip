# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1b2: "Guardar" voo cria Ida + Volta com datas, e campo de hora legível.
Compatível com Python 3.9+. Rode na pasta raiz do projeto (onde fica o package.json),
DEPOIS de ter rodado a Etapa 1b:

    python garimpatrip_etapa1b2_voo_ida_volta.py

O que faz:
  1. DiscoverClient.tsx: ao guardar um voo da busca, cria DOIS itens no Transporte Principal:
       - Ida  (origem -> destino): saída com data/hora da cotação + preço total
       - Volta (destino -> origem): saída com data/hora da cotação + R$ 0 ("incluído na Ida")
     Chegada fica em branco para você confirmar. Status: Planejado.
     Se a viagem já tiver Ida ou Volta, não salva e mostra um toast explicando.
  2. Package.module.css: "Trecho" ocupa a linha inteira e Saída/Chegada ficam mais largos,
     para os minutos não ficarem escondidos atrás do ícone do calendário.

Não mexe no banco (usa as colunas criadas na 1b). Cria backup .bak_etapa1b2 e pode
ser rodado de novo sem duplicar nada.
"""
import io
import os
import re
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1b2"
MARK = "Etapa 1b2"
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


FLIGHT_FN = """  // Etapa 1b2: voo da busca vira dois trechos (Ida e Volta) com datas da cotação
  const toLocalDateTime = (v: unknown): string | null => {
    if (!v || typeof v !== "string") return null;
    const m = v.match(/^(\\d{4}-\\d{2}-\\d{2})[T ](\\d{2}:\\d{2})/);
    if (m) return `${m[1]}T${m[2]}:00`;
    const d = v.match(/^(\\d{4}-\\d{2}-\\d{2})$/);
    return d ? `${d[1]}T00:00:00` : null;
  };

  const saveFlightRoundTrip = async (item: SearchResult, itemKey: string) => {
    if (!supabase || !selectedId) return;
    const raw = (item.raw || {}) as any;
    const origin = String(raw.origin || "").toUpperCase();
    const dest = String(raw.destination || "").toUpperCase();
    const airline = raw.airline ? String(raw.airline) : "Cia Aérea";
    const departAt = toLocalDateTime(raw.departure_at);
    const returnAt = toLocalDateTime(raw.return_at);

    try {
      await ensureProfile();

      // O banco aceita uma única Ida e uma única Volta por viagem
      const { data: legs, error: legErr } = await supabase
        .from("package_items")
        .select("trip_leg")
        .eq("trip_id", selectedId)
        .not("trip_leg", "is", null);
      if (legErr) throw legErr;
      if (legs && legs.length > 0) {
        toast.warning(`${activeTrip?.title || "Este roteiro"} já tem trecho de Ida ou Volta.`, {
          description:
            "Exclua o voo atual no Transporte Principal (ou mude para \\"Outro trecho\\") antes de guardar outra cotação.",
        });
        return;
      }

      const common = {
        trip_id: selectedId,
        category_id: 1,
        status: "planejado",
        currency: item.currency || "BRL",
        external_url: item.url || null,
        meta_details: {
          provider: item.source,
          category_code: item.category,
          source_type: item.source_type,
          raw_payload: raw,
        },
      };

      const { error } = await supabase.from("package_items").insert([
        {
          ...common,
          title: `${origin} → ${dest} (${airline})`.slice(0, 200),
          trip_leg: "ida",
          start_at: departAt,
          end_at: null,
          estimated_cost: item.price ? Number(item.price) : 0,
          notes: `Ida • ${item.description || ""}`.slice(0, 500),
          address: dest ? `Aeroporto de ${cleanDest} (${dest})` : null,
        },
        {
          ...common,
          title: `${dest} → ${origin} (${airline})`.slice(0, 200),
          trip_leg: "volta",
          start_at: returnAt,
          end_at: null,
          estimated_cost: 0,
          notes: "Volta • Valor incluído no item de Ida (passagem ida e volta).",
          address: origin ? `Aeroporto de origem (${origin})` : null,
        },
      ]);
      if (error) throw error;

      setSavedUrls((prev) => new Set(prev).add(itemKey));
      toast.success(`Ida e Volta guardadas em ${activeTrip?.title || "seu Roteiro"}!`, {
        description:
          "Horários vêm da cotação e podem mudar. Confira a chegada quando comprar a passagem.",
      });
    } catch (err: any) {
      toast.error("Não foi possível guardar o voo.", {
        description: err?.message || "Tente novamente.",
      });
    }
  };

"""

DISPATCH = """    // Etapa 1b2: voos viram Ida + Volta
    if (item.category === "flight") return saveFlightRoundTrip(item, itemKey);

"""

CSS_MARKER = "/* ===== Etapa 1b2: campos de data e hora mais largos ===== */"
CSS = CSS_MARKER + """
.itemDates > .dateField:has(select) {
  flex: 1 1 100%;
}
.dateField:has(input[type="datetime-local"]) {
  flex: 1 1 195px;
  min-width: 195px;
}
.dateField input[type="datetime-local"] {
  width: 100%;
  min-width: 0;
  padding-right: 0.35rem;
}
"""


def step_discover():
    p = path("src", "components", "discover", "DiscoverClient.tsx")
    if not os.path.exists(p):
        results.append("ERRO             DiscoverClient.tsx não encontrado")
        return
    t = read(p)
    if MARK in t:
        results.append("OK (já feito)    src/components/discover/DiscoverClient.tsx")
        return
    nl = nl_of(t)
    anchor = re.search(r"[ \t]*// Salva no Pacote Oficial[^\n]*\n[ \t]*const saveToPackage = async \(item: SearchResult\) => \{", t)
    if not anchor:
        anchor = re.search(r"[ \t]*const saveToPackage = async \(item: SearchResult\) => \{", t)
    if not anchor:
        results.append("ERRO             DiscoverClient.tsx: não achei saveToPackage (nada trocado)")
        return
    t = t[: anchor.start()] + fix_nl(FLIGHT_FN, nl) + t[anchor.start():]

    disp = re.search(r"([ \t]*if \(savedUrls\.has\(itemKey\)\) return;\r?\n)", t)
    if not disp:
        results.append("ERRO             DiscoverClient.tsx: não achei a checagem de duplicado (nada trocado)")
        return
    t = t[: disp.end()] + nl + fix_nl(DISPATCH, nl) + t[disp.end():]

    if 'from "sonner"' not in t and "from 'sonner'" not in t:
        imp = re.search(r"import React[^\n]*\n", t)
        if not imp:
            results.append("ERRO             DiscoverClient.tsx: não achei o import do React")
            return
        t = t[: imp.end()] + 'import { toast } from "sonner";' + nl + t[imp.end():]

    backup(p)
    write(p, t)
    results.append("ALTERADO         src/components/discover/DiscoverClient.tsx")


def step_css():
    p = path("src", "styles", "Package.module.css")
    if not os.path.exists(p):
        results.append("ERRO             Package.module.css não encontrado")
        return
    t = read(p)
    if CSS_MARKER in t:
        results.append("OK (já feito)    src/styles/Package.module.css")
        return
    if ".dateField" not in t:
        results.append("ERRO             Package.module.css: rode a Etapa 1b antes desta")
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
    step_discover()
    step_css()
    print("Etapa 1b2 - resultado:")
    for r in results:
        print("  " + r)
    if any(r.startswith("ERRO") for r in results):
        print("\nAlgum passo falhou. Me mande esta saída.")
    else:
        print("\nPronto! Agora rode:  npm run dev")


if __name__ == "__main__":
    main()
