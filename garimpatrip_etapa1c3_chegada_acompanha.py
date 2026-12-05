# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1c3: mudou o embarque, a chegada fica em branco.
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 1c2:

    python garimpatrip_etapa1c3_chegada_acompanha.py

Problema: ao mudar a saída da Ida (ex.: 17 -> 10), a chegada continuava no dia 17,
e a hospedagem era comparada com essa chegada antiga.

O que faz:
  1. PackageClient.tsx: ao mudar o embarque (saída) de Ida/Volta que já tem chegada,
     a chegada é apagada e um toast pede para informar a nova chegada da passagem.
     Enquanto a chegada estiver em branco, a hospedagem é comparada com o dia do embarque
     e, ao salvar a hospedagem, aparece só um toast de alerta pedindo a chegada.
  2. PackageItemRow.tsx: os campos de data se atualizam na tela quando o valor
     muda por regra automática.

Não mexe no banco. Cria backup .bak_etapa1c3 e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1c3"
MARK = "Etapa 1c3"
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
            print("Nada foi alterado. Confira se a Etapa 1c2 foi aplicada.")
            sys.exit(1)
        new = new.replace(o, fix_nl(rep, nl), 1)
    backup(p)
    write(p, new)
    results.append(("ALTERADO", rel))


# ---------- 1. PackageClient.tsx ----------
PC_VALIDATE_OLD = """    const current = items.find((i) => i.id === id);
    if (current) {
      const problem = validateDates(current, patch, items);"""
PC_VALIDATE_NEW = """    const current = items.find((i) => i.id === id);
    // Etapa 1c3: mudou o embarque de Ida/Volta -> a chegada antiga é apagada
    // (a chegada é informada manualmente pela passagem)
    let clearedArrival = false;
    if (
      current && current.category_id === 1 && current.trip_leg &&
      "start_at" in patch && !("end_at" in patch) && current.end_at &&
      (patch.start_at ?? null) !== (current.start_at ?? null)
    ) {
      patch = { ...patch, end_at: null };
      clearedArrival = true;
    }
    if (current) {
      const problem = validateDates(current, patch, items);"""

PC_TOAST_OLD = """    const nextItems = items.map((i) => (i.id === id ? { ...i, ...patch } : i));
    setItems(nextItems);
"""
PC_TOAST_NEW = """    const nextItems = items.map((i) => (i.id === id ? { ...i, ...patch } : i));
    setItems(nextItems);
    if (clearedArrival) {
      toast.info("Chegada apagada.", {
        duration: 8000,
        description: "Você mudou o embarque. Informe a nova data e hora de chegada da passagem.",
      });
    }
    // Etapa 1c3: hospedagem salva com a chegada da Ida em branco -> só um alerta
    if (current?.category_id === 2 && ("start_at" in patch || "end_at" in patch)) {
      const ida = nextItems.find((i) => i.category_id === 1 && i.trip_leg === "ida");
      if (ida?.start_at && !ida.end_at) {
        toast.warning("Chegada da Ida em branco.", {
          duration: 8000,
          description: "A hospedagem foi salva. Informe a chegada no Transporte Principal para conferirmos o check-in.",
        });
      }
    }
"""

# ---------- 2. PackageItemRow.tsx ----------
ROW_IMPORT_OLD = """import React, { useState } from 'react';"""
ROW_IMPORT_NEW = """import React, { useEffect, useState } from 'react';"""

ROW_STATE_OLD = """  const [endAt, setEndAt] = useState(toInput(item.end_at));
"""
ROW_STATE_NEW = """  const [endAt, setEndAt] = useState(toInput(item.end_at));

  // Etapa 1c3: se a data mudar por regra automática (ex.: chegada apagada), o campo atualiza
  useEffect(() => {
    setStartAt(toInput(item.start_at));
    setEndAt(toInput(item.end_at));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item.start_at, item.end_at]);
"""

if not os.path.exists(path("package.json")):
    print("ERRO: rode este script na pasta raiz do projeto (onde fica o package.json).")
    sys.exit(1)

_pc = path("src", "components", "package", "PackageClient.tsx")
if os.path.exists(_pc) and "shiftArrival" in read(_pc):
    print("ERRO: a versão anterior da 1c3 (chegada acompanha a saída) já foi aplicada.")
    print("Volte os arquivos com:  git restore src")
    print("e rode este script de novo.")
    sys.exit(1)

patch_file("src/components/package/PackageClient.tsx", [
    (PC_VALIDATE_OLD, PC_VALIDATE_NEW), (PC_TOAST_OLD, PC_TOAST_NEW)])
patch_file("src/components/package/PackageItemRow.tsx", [
    (ROW_IMPORT_OLD, ROW_IMPORT_NEW), (ROW_STATE_OLD, ROW_STATE_NEW)])

print("")
print("GarimpaTrip - Etapa 1c3 concluída")
print("-" * 50)
for status, rel in results:
    print("  {:<16} {}".format(status, rel))
print("-" * 50)
print("Backups: arquivos com final " + SUFFIX)
print("Banco de dados: nenhuma alteração.")
