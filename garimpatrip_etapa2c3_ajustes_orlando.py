#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2c3: ajustes vistos no pacote de Orlando (Python 3.9+)

O que faz:
  1. Mapa: o número de cada bolinha passa a ser o número do card na tela
     (Passeios = 4, Deslocamento = 5...), e não o código interno do banco.
  2. Descobrir > Rota: terminal náutico e locadora guardados ganham endereço pelo ponto
     no mapa (antes ficavam só com o ponto e "Falta o endereço").
  3. Deslocamento guardado do Descobrir já vem com o tipo certo:
     locadora = "Aluguel de carro"; terminal náutico = "Outro".
  4. Endereço sem o nome repetido na frente ("Ichiban, 19 South..." vira "19 South...")
     e a observação não repete o endereço.

Sem SQL. Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa2c3

Uso (na raiz do projeto, onde fica o package.json):
    python garimpatrip_etapa2c3_ajustes_orlando.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
MARK = "Etapa 2c3"
LEGENDA = []  # (acao, caminho)


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, text, acao):
    path = p(rel)
    if os.path.exists(path):
        bak = path + ".bak_etapa2c3"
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


# ---------------------------------------------------------------- 1. Número do card no mapa
patch("src/components/package/ConsolidatedTripMap.tsx", [
    ('import type { PackageItem, ScheduleItem, Trip } from "@/types";\n',
     'import type { PackageItem, ScheduleItem, Trip } from "@/types";\n'
     'import { areaNumber } from "@/lib/categories"; // Etapa 2c3\n',
     "import"),
    ('font-weight: 700;">${pt.categoryId}</div>`',
     'font-weight: 700;">${areaNumber(pt.categoryId)}</div>`',
     "número da bolinha"),
])

# ---------------------------------------------------------------- 2/3/4. Descobrir: guardar
OLD_COND = '      (item.category === "tour" || item.category === "food" || item.category === "hotel")\n    ) {'
NEW_COND = '      (item.category === "tour" || item.category === "food" || item.category === "hotel" || item.category === "transport") // Etapa 2c3: + transporte\n    ) {'

OLD_PLACE = "    if (raw.place_id || raw.xid) {"
NEW_PLACE = """    // Etapa 2c3: endereço sem o nome do lugar repetido na frente
    if (address && address.toLowerCase().startsWith(`${item.title}, `.toLowerCase())) {
      address = address.slice(item.title.length + 2).trim() || address;
    }
    // Etapa 2c3: observação não repete o endereço
    const noteText =
      item.description && !(address && address.toLowerCase().includes(item.description.trim().toLowerCase()))
        ? item.description.slice(0, 500)
        : null;
    // Etapa 2c3: tipo do deslocamento (card 5)
    const transportKind =
      catInfo.id === 4 ? (item.source === "Locadora de veículos" ? "carro" : "outro") : null;

    if (raw.place_id || raw.xid) {"""

OLD_NOTES = "        notes: item.description ? item.description.slice(0, 500) : null,\n        address,"
NEW_NOTES = "        notes: noteText, // Etapa 2c3\n        address,"

OLD_META = "        place_id: placeId,\n        meta_details: {\n"
NEW_META = "        place_id: placeId,\n        meta_details: {\n          ...(transportKind ? { kind: transportKind } : {}), // Etapa 2c3\n"

patch("src/components/discover/DiscoverClient.tsx", [
    (OLD_COND, NEW_COND, "endereço pelo ponto no mapa"),
    (OLD_PLACE, NEW_PLACE, "antes do place_id"),
    (OLD_NOTES, NEW_NOTES, "observação no insert"),
    (OLD_META, NEW_META, "tipo no meta_details"),
])

# ---------------------------------------------------------------- legenda
print("")
print("GarimpaTrip - %s concluída." % MARK)
if LEGENDA:
    for acao, rel in LEGENDA:
        print("  %-16s %s" % (acao, rel))
else:
    print("  Nada a alterar: a etapa 2c3 já estava aplicada.")
print("")
print("Teste: npx tsc --noEmit  (sem mensagens = tudo certo)  e depois  npm run dev")
