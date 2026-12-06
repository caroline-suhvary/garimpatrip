#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2c2: ajustes no Meu Pacote e no Descobrir (Python 3.9+)

O que faz:
  1. Campo de endereço não estica mais quando você aumenta a caixa de observação
     (cards Passeios, Deslocamento, Alimentação e Dicas).
  2. Checklist Final sai do Orçamento Consolidado e do total do topo da página.
     No card do Checklist some o campo R$ e o status vira "A fazer / Em andamento / Feito".
     Dicas de Roteiro continuam com preço e endereço opcionais e seguem no orçamento.
  3. Guias do Wikivoyage chegam sem o índice da página e sem "[ editar | editar código ]".
  4. Ao guardar passeio/hospedagem sem ponto no mapa, o site procura o lugar pelo nome
     (Geoapify). Se não achar na cidade certa, deixa o endereço vazio em vez de gravar
     "nome, cidade" como texto (que parecia endereço, mas não ia ao calendário).
  5. Legenda do mapa sem "Cronograma" (antiga área 8).

Sem SQL. Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa2c2

Uso (na raiz do projeto, onde fica o package.json):
    python garimpatrip_etapa2c2_ajustes_pacote.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
MARK = "Etapa 2c2"
LEGENDA = []  # (acao, caminho)


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, text, acao):
    path = p(rel)
    if os.path.exists(path):
        bak = path + ".bak_etapa2c2"
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    LEGENDA.append((acao, rel))


def replace_once(text, old, new, rel, desc):
    if new in text:
        return text  # já aplicado
    if old not in text:
        print("ERRO: não encontrei o trecho esperado em %s (%s)." % (rel, desc))
        print("      Nada foi gravado neste arquivo. Me mande o arquivo para eu ajustar.")
        sys.exit(1)
    return text.replace(old, new, 1)


def patch(rel, pairs):
    original = read(rel).replace("\r\n", "\n")
    text = original
    for old, new, desc in pairs:
        text = replace_once(text, old, new, rel, desc)
    if text != original:
        write(rel, text, "ALTERADO")


if not os.path.exists(p("package.json")) or not os.path.exists(p("src/components/package/PackageClient.tsx")):
    print("ERRO: rode este script na raiz do projeto GarimpaTrip (onde fica o package.json).")
    sys.exit(1)

# ---------------------------------------------------------------- 1. CSS
patch("src/styles/Package.module.css", [(
    ".details .itemLocation { margin-top: 0; }",
    ".details .itemLocation { margin-top: 0; flex: 0 0 auto; } /* Etapa 2c2: não estica junto com a observação */",
    "regra .details .itemLocation",
)])

# ---------------------------------------------------------------- 2. Checklist fora do orçamento
patch("src/lib/categories.ts", [(
    "export const ITEM_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 10, 11];\n",
    "export const ITEM_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 10, 11];\n\n"
    "/** Etapa 2c2: áreas que somam no orçamento. O Checklist (10) é lista de tarefas, sem valor. */\n"
    "export const BUDGET_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 11];\n",
    "ITEM_CATEGORY_IDS",
)])

patch("src/lib/budget.ts", [
    ("import type { PackageItem } from '@/types';\n",
     "import type { PackageItem } from '@/types';\n"
     "import { BUDGET_CATEGORY_IDS } from '@/lib/categories'; // Etapa 2c2\n",
     "import"),
    ("  for (const it of items) {\n    estimatedTotal",
     "  for (const it of items) {\n"
     "    if (!BUDGET_CATEGORY_IDS.includes(it.category_id)) continue; // Etapa 2c2: Checklist não soma\n"
     "    estimatedTotal",
     "laço do resumo"),
])

patch("src/components/package/BudgetArea.tsx", [
    ("import { ITEM_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories'; // Etapa 2a",
     "import { BUDGET_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories'; // Etapa 2c2",
     "import"),
    ("Math.max(...ITEM_CATEGORY_IDS.map(", "Math.max(...BUDGET_CATEGORY_IDS.map(", "máximo"),
    ("        {ITEM_CATEGORY_IDS.map((id) => {", "        {BUDGET_CATEGORY_IDS.map((id) => {", "linhas"),
])

patch("src/components/package/PackageClient.tsx", [
    ("{cat.id !== 8 && cat.id !== 9 && areaItems.length > 0 && (\n                        <span className={styles.areaTotal}>",
     "{cat.id !== 8 && cat.id !== 9 && cat.id !== 10 && areaItems.length > 0 && (\n                        <span className={styles.areaTotal}>",
     "total no topo do card"),
    ("""                          <input
                            className={`gt-input ${styles.costInput}`}
                            placeholder="R$"
                            inputMode="decimal"
                            value={draft.cost}
                            onChange={(e) =>
                              setDrafts((p) => ({
                                ...p,
                                [cat.id]: { ...draft, cost: e.target.value },
                              }))
                            }
                          />
""",
     """                          {cat.id !== 10 && ( /* Etapa 2c2: Checklist sem valor */
                          <input
                            className={`gt-input ${styles.costInput}`}
                            placeholder="R$"
                            inputMode="decimal"
                            value={draft.cost}
                            onChange={(e) =>
                              setDrafts((p) => ({
                                ...p,
                                [cat.id]: { ...draft, cost: e.target.value },
                              }))
                            }
                          />
                          )}
""",
     "campo R$ do formulário simples"),
])

patch("src/components/package/PackageItemRow.tsx", [
    ("""          <option value="planejado">Planejado</option>
          <option value="reservado">Reservado</option>
          <option value="pago">Pago</option>
        </select>
        <input
          className={`gt-input ${styles.costInput}`}
          value={estimated}""",
     """          {/* Etapa 2c2: no Checklist o status vira tarefa */}
          <option value="planejado">{item.category_id === 10 ? 'A fazer' : 'Planejado'}</option>
          <option value="reservado">{item.category_id === 10 ? 'Em andamento' : 'Reservado'}</option>
          <option value="pago">{item.category_id === 10 ? 'Feito' : 'Pago'}</option>
        </select>
        {item.category_id !== 10 && (<>
        <input
          className={`gt-input ${styles.costInput}`}
          value={estimated}""",
     "status e início dos valores"),
    ("""          onBlur={() => onUpdate(item.id, { final_cost: parseMoney(finalCost) })}
        />
        <button""",
     """          onBlur={() => onUpdate(item.id, { final_cost: parseMoney(finalCost) })}
        />
        </>)}
        <button""",
     "fim dos valores"),
])

# ---------------------------------------------------------------- 3. Wikivoyage limpo
patch("src/lib/providers.ts", [
    ("    .replace(/\\[editar\\]/gi, \" \")\n",
     "    .replace(/\\[editar\\]/gi, \" \")\n"
     "    .replace(/\\[\\s*editar[^\\]]*\\]/gi, \" \") // Etapa 2c2: [ editar | editar código ]\n",
     "wikiHtmlToText"),
    ("&section=${encodeURIComponent(selected.index)}&prop=text&origin=*`",
     "&section=${encodeURIComponent(selected.index)}&prop=text&disabletoc=1&disableeditsection=1&origin=*` /* Etapa 2c2: sem índice */",
     "URL da seção do Wikivoyage"),
])

# ---------------------------------------------------------------- 4. Busca do lugar pelo nome
SEARCH_ROUTE = "src/app/api/geo/search/route.ts"
if not os.path.exists(p(SEARCH_ROUTE)):
    write(SEARCH_ROUTE, r'''// Etapa 2c2: procura um lugar pelo nome (Geoapify geocoding).
// Usado ao guardar passeio/hospedagem que veio sem ponto no mapa.
// GET /api/geo/search?text=Tabu, Orlando&city=Orlando
//   -> { address, lat, lon } ou { address: null } se não achar um lugar dentro da cidade.
import { NextResponse } from "next/server";
import { logApiTelemetry } from "@/lib/providers";

const norm = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const text = (searchParams.get("text") || "").trim().slice(0, 200);
  const city = (searchParams.get("city") || "").trim();
  if (text.length < 3) return NextResponse.json({ address: null });
  const key = process.env.GEOAPIFY_API_KEY;
  if (!key) return NextResponse.json({ address: null });

  const t0 = Date.now();
  try {
    // type=amenity: só lugares (estabelecimentos, atrações), nunca o centro da cidade
    const res = await fetch(
      `https://api.geoapify.com/v1/geocode/search?text=${encodeURIComponent(text)}&type=amenity&limit=3&lang=pt&apiKey=${key}`,
      { signal: AbortSignal.timeout(8000), next: { revalidate: 86400 } },
    );
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as {
      features?: { properties?: { formatted?: string; lat?: number; lon?: number } }[];
    };
    const cityKey = norm(city.split(",")[0] || "");
    const hit = (data.features || [])
      .map((f) => f.properties || {})
      .find((pr) => pr.formatted && pr.lat != null && pr.lon != null &&
        (!cityKey || norm(pr.formatted).includes(cityKey)));
    logApiTelemetry("geoapify", "search", "success", city || undefined, Date.now() - t0, { found: Boolean(hit) });
    if (!hit) return NextResponse.json({ address: null });
    return NextResponse.json({ address: hit.formatted, lat: hit.lat, lon: hit.lon });
  } catch (err: any) {
    logApiTelemetry("geoapify", "search", "error", city || undefined, Date.now() - t0, {
      error: String(err?.message || ""),
    });
    return NextResponse.json({ address: null });
  }
}
''', "CRIADO")

patch("src/components/discover/DiscoverClient.tsx", [(
    """    } else if (item.category === "hotel" || item.category === "tour") {
      address = `${item.title}, ${cleanDest}`;
    }""",
    """    } else if (item.category === "hotel" || item.category === "tour") {
      // Etapa 2c2: sem ponto no mapa, procura o lugar pelo nome; se não achar, fica vazio
      try {
        const q = new URLSearchParams({ text: `${item.title}, ${cleanDest}`, city: cleanDest });
        const r = await fetch(`/api/geo/search?${q.toString()}`);
        const j = await r.json();
        if (j?.address && j.lat != null && j.lon != null) {
          address = String(j.address).slice(0, 300);
          lat = Number(j.lat);
          lon = Number(j.lon);
        }
      } catch {}
    }""",
    "endereço de passeio/hospedagem sem coordenadas",
)])

# ---------------------------------------------------------------- 5. Legenda do mapa
patch("src/components/package/ConsolidatedTripMap.tsx", [(
    """          [6, "Alimentação"],
          [8, "Cronograma"],
          [11, "Dicas"],""",
    """          [6, "Alimentação"],
          [11, "Dicas"],""",
    "legenda do mapa",
)])

# ---------------------------------------------------------------- legenda
print("")
print("GarimpaTrip - %s concluída." % MARK)
if LEGENDA:
    for acao, rel in LEGENDA:
        print("  %-16s %s" % (acao, rel))
else:
    print("  Nada a alterar: a etapa 2c2 já estava aplicada.")
print("")
print("Próximo passo: npx tsc --noEmit  e depois  npm run dev")
