#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 3c: ajustes depois da 3a/3b  (Python 3.9+)

Rode depois da Etapa 3b.

O que muda no Meu Pacote:
  1. Área 6 "Seguros e Outros Gastos" ganha os mesmos campos dos outros cards
     (nome, endereço com autocomplete, link, preço e observação) e o botão
     "Adicionar ao calendário" quando tiver endereço.
  2. Campos de preço com nome visível em todos os itens:
       "Previsto" e "Valor final".
     Cada card com itens mostra a explicação: o valor final prevalece;
     o previsto só conta quando o valor final está vazio.
  3. Área 11 passa a se chamar "Checklist de Documentação" e fica só com os
     documentos: sai o subtítulo "Tarefas", o "Nenhum item ainda" e o campo
     de nova tarefa. Continua o campo "Outro documento".
     (Se alguma tarefa antiga já existir nessa área, ela continua aparecendo
     embaixo dos documentos, para nada sumir sem você ver.)
  4. Mapa: a legenda ganha "Seguros e Outros" (cor cinza).

Banco de dados: nenhuma alteração (as colunas de endereço, link etc. já existem).
Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa3c
Uso (na raiz do projeto):
    python garimpatrip_etapa3c_ajustes.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
SUF = ".bak_etapa3c"
LEGENDA = []
MARK = "Etapa 3c"


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8", newline="") as f:
        return f.read()


def norm(txt):
    return txt.replace("\r\n", "\n")


def back(txt, original):
    return txt.replace("\n", "\r\n") if "\r\n" in original else txt


def rep(txt, old, new, rel, desc):
    if old not in txt:
        print("ERRO: não encontrei o trecho esperado em %s (%s)." % (rel, desc))
        print("      Nenhum arquivo foi alterado. Me mande este arquivo para eu ajustar.")
        sys.exit(1)
    return txt.replace(old, new, 1)


if not os.path.isfile(p("package.json")):
    print("ERRO: rode na raiz do projeto (onde fica o package.json).")
    sys.exit(1)
if not os.path.isfile(p("src/components/package/ChecklistDocuments.tsx")):
    print("ERRO: a Etapa 3b ainda não foi aplicada. Rode a 3b antes desta.")
    sys.exit(1)

pending = []


def edit(rel, changes):
    """changes: lista de (antigo, novo, descrição). Só aplica se MARK ainda não estiver no arquivo."""
    raw = read(rel)
    t = norm(raw)
    if MARK in t:
        return
    for old, new, desc in changes:
        t = rep(t, old, new, rel, desc)
    pending.append((rel, back(t, raw)))


# ------------------------------------------------------------ categories.ts
edit("src/lib/categories.ts", [
    ('    title: "Checklist Final",\n'
     '    description: "Tudo que falta resolver antes de embarcar.",',
     '    title: "Checklist de Documentação", // ' + MARK + '\n'
     '    description: "Documentos para levar: marque quando estiverem na bolsa.",',
     "título do Checklist"),
    ("export const CALENDAR_CATEGORY_IDS = [3, 4, 6, 11];",
     "export const CALENDAR_CATEGORY_IDS = [3, 4, 5, 6, 11]; // " + MARK + ": Seguros e Outros Gastos (5) também",
     "áreas do calendário"),
])

# ------------------------------------------------------------ itemKinds.ts
edit("src/lib/itemKinds.ts", [
    ('  4: { name: "Descrição do deslocamento", address: "Endereço" },\n',
     '  4: { name: "Descrição do deslocamento", address: "Endereço" },\n'
     '  5: { name: "Nome (ex.: Seguro viagem, chip de internet)", address: "Endereço (se for um lugar)" }, // ' + MARK + '\n',
     "textos do formulário"),
])

# ------------------------------------------------------------ AddItemForm.tsx
edit("src/components/package/AddItemForm.tsx", [
    ('placeholder="R$" inputMode="decimal" value={cost} onChange={(e) => setCost(e.target.value)} aria-label="Preço" />',
     'placeholder="Previsto (R$)" inputMode="decimal" value={cost} onChange={(e) => setCost(e.target.value)} aria-label="Valor previsto" /> {/* ' + MARK + ' */}',
     "campo de preço"),
])

# ---------------------------------------------------------- PackageItemRow.tsx
edit("src/components/package/PackageItemRow.tsx", [
    ("        <input\n"
     "          className={`gt-input ${styles.costInput}`}\n"
     "          value={estimated}\n"
     "          inputMode=\"decimal\"\n"
     "          placeholder=\"Orçado (R$)\"\n"
     "          title=\"Valor orçado / previsto (R$)\"\n"
     "          onChange={(e) => setEstimated(e.target.value)}\n"
     "          onBlur={() => saveCost({ estimated_cost: parseMoney(estimated) ?? 0 })}\n"
     "        />\n"
     "        <input\n"
     "          className={`gt-input ${styles.costInput}`}\n"
     "          value={finalCost}\n"
     "          inputMode=\"decimal\"\n"
     "          placeholder=\"Pago (R$)\"\n"
     "          title=\"Valor efetivamente pago (R$)\"\n"
     "          onChange={(e) => setFinalCost(e.target.value)}\n"
     "          onBlur={() => saveCost({ final_cost: parseMoney(finalCost) })}\n"
     "        />\n",
     "        {/* " + MARK + ": nomes visíveis nos campos de preço */}\n"
     "        <label className={styles.costField}>\n"
     "          <span>Previsto</span>\n"
     "          <input\n"
     "            className={`gt-input ${styles.costInput}`}\n"
     "            value={estimated}\n"
     "            inputMode=\"decimal\"\n"
     "            placeholder=\"R$\"\n"
     "            title=\"Quanto você acha que vai custar. Só conta se o valor final estiver vazio.\"\n"
     "            onChange={(e) => setEstimated(e.target.value)}\n"
     "            onBlur={() => saveCost({ estimated_cost: parseMoney(estimated) ?? 0 })}\n"
     "          />\n"
     "        </label>\n"
     "        <label className={styles.costField}>\n"
     "          <span>Valor final</span>\n"
     "          <input\n"
     "            className={`gt-input ${styles.costInput}`}\n"
     "            value={finalCost}\n"
     "            inputMode=\"decimal\"\n"
     "            placeholder=\"R$\"\n"
     "            title=\"Quanto custou de verdade. Quando preenchido, prevalece sobre o previsto.\"\n"
     "            onChange={(e) => setFinalCost(e.target.value)}\n"
     "            onBlur={() => saveCost({ final_cost: parseMoney(finalCost) })}\n"
     "          />\n"
     "        </label>\n",
     "campos de preço"),
])

# ---------------------------------------------------------- PackageClient.tsx
edit("src/components/package/PackageClient.tsx", [
    ("                          {areaItems.length === 0 && (\n"
     "                            <p className={styles.empty}>Nenhum item ainda.</p>\n"
     "                          )}\n",
     "                          {areaItems.length === 0 && cat.id !== 10 && ( /* " + MARK + " */\n"
     "                            <p className={styles.empty}>Nenhum item ainda.</p>\n"
     "                          )}\n",
     "mensagem de área vazia"),
    ("                        </div>\n"
     "                        {CALENDAR_CATEGORY_IDS.includes(cat.id) ? (\n",
     "                        </div>\n"
     "                        {/* " + MARK + ": explicação dos dois campos de preço */}\n"
     "                        {cat.id !== 10 && areaItems.length > 0 && (\n"
     "                          <p className={styles.costHint}>\n"
     "                            O <strong>valor final</strong> prevalece. O <strong>previsto</strong> só conta quando o valor final está vazio.\n"
     "                          </p>\n"
     "                        )}\n"
     "                        {cat.id === 10 ? null : CALENDAR_CATEGORY_IDS.includes(cat.id) ? (\n",
     "formulários das áreas"),
    ('                            placeholder="R$"\n'
     '                            inputMode="decimal"\n'
     '                            value={draft.cost}\n',
     '                            placeholder="Previsto (R$)"\n'
     '                            inputMode="decimal"\n'
     '                            value={draft.cost}\n',
     "preço do formulário simples"),
])

# ------------------------------------------------------ ChecklistDocuments.tsx
edit("src/components/package/ChecklistDocuments.tsx", [
    ("      <span className={styles.docTitle}>Tarefas</span>\n",
     "      {/* " + MARK + ": sem bloco de tarefas */}\n",
     "subtítulo Tarefas"),
])

# ------------------------------------------------------------ BudgetArea.tsx
edit("src/components/package/BudgetArea.tsx", [
    ("        Estimado original: {formatBRL(summary.estimatedTotal)} · O total previsto usa o custo final quando você o preenche.",
     "        Soma dos previstos: {formatBRL(summary.estimatedTotal)} · Em cada item, o valor final prevalece; o previsto só conta quando o valor final está vazio. {/* " + MARK + " */}",
     "rodapé do orçamento"),
])

# ----------------------------------------------------- ConsolidatedTripMap.tsx
edit("src/components/package/ConsolidatedTripMap.tsx", [
    ('  5: { bg: "#718096", label: "Documentação" },',
     '  5: { bg: "#718096", label: "Seguros e Outros Gastos" }, // ' + MARK,
     "cor da área 6"),
    ('          [4, "Deslocamento"],\n'
     '          [6, "Alimentação"],',
     '          [4, "Deslocamento"],\n'
     '          [5, "Seguros e Outros"],\n'
     '          [6, "Alimentação"],',
     "legenda do mapa"),
])

# ------------------------------------------------------- Package.module.css
CSS = "src/styles/Package.module.css"
raw = read(CSS)
t = norm(raw)
CSS_MARK = "/* " + MARK + " */"
if CSS_MARK not in t:
    t = t.rstrip("\n") + "\n\n" + CSS_MARK + """
/* com os nomes em cima dos campos de preço, a linha alinha pela base */
.itemControls {
  align-items: flex-end;
}
.budgetCheck {
  min-height: 34px;
}
.costField {
  display: inline-flex;
  flex-direction: column;
  gap: 0.15rem;
}
.costField > span {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  color: var(--text-muted);
}
.costHint {
  margin: 0.35rem 0 0;
  font-size: 0.75rem;
  color: var(--text-muted);
}
"""
    pending.append((CSS, back(t, raw)))

for rel, txt in pending:
    bak = p(rel) + SUF
    if not os.path.exists(bak):
        shutil.copy2(p(rel), bak)
    with open(p(rel), "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    LEGENDA.append("  ALTERADO         " + rel)

print("-" * 50)
if LEGENDA:
    for l in LEGENDA:
        print(l)
else:
    print("  (nada a fazer: esta etapa já estava aplicada)")
print("-" * 50)
print("Backups: arquivos com final " + SUF)
print("Banco de dados: nenhuma alteração.")
print("")
print("Teste: npx tsc --noEmit  (sem mensagens = tudo certo)  e depois  npm run dev")
