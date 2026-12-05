# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 1a: toasts (Sonner) na paleta do Garimpa.
Compatível com Python 3.9+. Rode na pasta raiz do projeto (onde fica o package.json):

    python garimpatrip_etapa1a_toasts.py

Antes, rode no terminal:  npm install sonner

O que faz:
  1. Cria src/components/layout/GarimpaToaster.tsx
  2. Adiciona o <GarimpaToaster /> em src/app/layout.tsx
  3. Adiciona o visual dos toasts no fim de src/styles/globals.css
  4. Troca a janela de confirmação de "Excluir viagem" (TripsClient.tsx) por um toast
  5. Protege arquivos de chave do Google (garimpatrip-*.json) no .gitignore

Cria backup .bak_etapa1a de cada arquivo alterado e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import re
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa1a"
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


TOASTER = '''"use client";
// Toasts do site na paleta do Garimpa (areia, preto e mostarda).
import React from "react";
import { Toaster } from "sonner";

export function GarimpaToaster() {
  return (
    <Toaster
      position="bottom-center"
      richColors
      closeButton
      style={
        {
          "--normal-bg": "var(--bg-sand-50)",
          "--normal-border": "var(--bg-sand-300)",
          "--normal-text": "var(--text-dark)",
          "--success-bg": "var(--cat-transport-bg)",
          "--success-border": "var(--cat-transport-border)",
          "--success-text": "var(--cat-transport-text)",
          "--info-bg": "var(--cat-flight-bg)",
          "--info-border": "var(--cat-flight-border)",
          "--info-text": "var(--cat-flight-text)",
          "--warning-bg": "var(--brand-yellow-soft)",
          "--warning-border": "var(--brand-yellow)",
          "--warning-text": "var(--text-dark)",
          "--error-bg": "var(--cat-food-bg)",
          "--error-border": "var(--cat-food-border)",
          "--error-text": "var(--cat-food-text)",
        } as React.CSSProperties
      }
    />
  );
}
'''

CSS_MARKER = "/* ===== TOASTS (Sonner) NA PALETA GARIMPA ===== */"
CSS = CSS_MARKER + '''
[data-sonner-toast][data-styled="true"] {
  font-family: inherit;
  border-radius: 14px;
  border-width: 1.5px;
  box-shadow: 0 8px 24px rgba(26, 24, 22, 0.14);
}
[data-sonner-toast][data-styled="true"] [data-title] {
  font-weight: 800;
}
[data-sonner-toast][data-styled="true"] [data-button][data-action] {
  background: var(--brand-dark);
  color: var(--bg-sand-50);
  border-radius: 999px;
  font-weight: 700;
  padding: 0 0.9rem;
}
[data-sonner-toast][data-styled="true"] [data-button][data-action]:hover {
  background: var(--brand-dark-hover);
}
[data-sonner-toast][data-styled="true"] [data-button][data-cancel] {
  background: var(--bg-sand-200);
  color: var(--text-dark);
  border-radius: 999px;
  font-weight: 700;
  padding: 0 0.9rem;
}
'''

NEW_REMOVE = '''const remove = (trip: Trip) => {
    if (!supabase) return;
    toast.warning(`Excluir "${trip.title}"?`, {
      description: 'Todos os itens da Caixa de Descobertas e do Pacote desta viagem serão apagados.',
      duration: Infinity,
      action: {
        label: 'Excluir',
        onClick: async () => {
          const { error: err } = await supabase.from('trips').delete().eq('id', trip.id);
          if (err) {
            toast.error('Não foi possível excluir a viagem.', { description: err.message });
            return;
          }
          toast.success(`"${trip.title}" foi excluída.`);
          reload();
        },
      },
      cancel: { label: 'Cancelar', onClick: () => {} },
    });
  };'''


def step_toaster():
    p = path("src", "components", "layout", "GarimpaToaster.tsx")
    if os.path.exists(p):
        results.append("OK (já existia)  GarimpaToaster.tsx")
        return
    write(p, TOASTER)
    results.append("CRIADO           src/components/layout/GarimpaToaster.tsx")


def step_layout():
    p = path("src", "app", "layout.tsx")
    if not os.path.exists(p):
        results.append("ERRO             layout.tsx não encontrado")
        return
    t = read(p)
    nl = nl_of(t)
    changed = False
    if "GarimpaToaster" not in t:
        anchor = re.search(r'import \{ Navbar \} from "@/components/layout/Navbar";[^\n]*\n', t)
        if not anchor:
            results.append("ERRO             layout.tsx: não achei o import do Navbar")
            return
        imp = 'import { GarimpaToaster } from "@/components/layout/GarimpaToaster";' + nl
        t = t[: anchor.end()] + imp + t[anchor.end():]
        changed = True
    if "<GarimpaToaster" not in t:
        m = re.search(r"([ \t]*)\{children\}[ \t]*\r?\n", t)
        if not m:
            results.append("ERRO             layout.tsx: não achei {children}")
            return
        indent = m.group(1)
        t = t[: m.end()] + indent + "<GarimpaToaster />" + nl + t[m.end():]
        changed = True
    if changed:
        backup(p)
        write(p, t)
        results.append("ALTERADO         src/app/layout.tsx")
    else:
        results.append("OK (já feito)    src/app/layout.tsx")


def step_css():
    p = path("src", "styles", "globals.css")
    if not os.path.exists(p):
        results.append("ERRO             globals.css não encontrado")
        return
    t = read(p)
    if CSS_MARKER in t:
        results.append("OK (já feito)    src/styles/globals.css")
        return
    nl = nl_of(t)
    backup(p)
    if not t.endswith(("\n", "\r\n")):
        t += nl
    t += nl + fix_nl(CSS, nl)
    write(p, t)
    results.append("ALTERADO         src/styles/globals.css")


def step_trips():
    p = path("src", "components", "trips", "TripsClient.tsx")
    if not os.path.exists(p):
        results.append("ERRO             TripsClient.tsx não encontrado")
        return
    t = read(p)
    nl = nl_of(t)
    changed = False
    if "from 'sonner'" not in t and 'from "sonner"' not in t:
        anchor = re.search(r"import Link from ['\"]next/link['\"];[^\n]*\n", t)
        if not anchor:
            results.append("ERRO             TripsClient.tsx: não achei o import do Link")
            return
        t = t[: anchor.end()] + "import { toast } from 'sonner';" + nl + t[anchor.end():]
        changed = True
    if "window.confirm(" in t:
        pat = re.compile(
            r"const remove = async \(trip: Trip\) => \{.*?window\.confirm\(.*?reload\(\);\s*\};",
            re.S,
        )
        if not pat.search(t):
            results.append("ERRO             TripsClient.tsx: função remove diferente do esperado (nada trocado)")
            return
        t = pat.sub(lambda _m: fix_nl(NEW_REMOVE, nl), t, count=1)
        changed = True
    if changed:
        backup(p)
        write(p, t)
        results.append("ALTERADO         src/components/trips/TripsClient.tsx")
    else:
        results.append("OK (já feito)    src/components/trips/TripsClient.tsx")


def step_gitignore():
    p = path(".gitignore")
    line = "garimpatrip-*.json"
    t = read(p) if os.path.exists(p) else ""
    if line in t:
        results.append("OK (já feito)    .gitignore")
        return
    nl = nl_of(t) if t else "\n"
    backup(p)
    if t and not t.endswith(("\n", "\r\n")):
        t += nl
    t += nl + "# Chaves de service account do Google Cloud" + nl + line + nl
    write(p, t)
    results.append("ALTERADO         .gitignore")


def main():
    if not os.path.exists(path("package.json")):
        print("Rode este script na pasta raiz do projeto (onde fica o package.json).")
        sys.exit(1)
    if not os.path.isdir(path("node_modules", "sonner")):
        print("AVISO: o pacote 'sonner' ainda não está instalado. Rode:  npm install sonner\n")
    step_toaster()
    step_layout()
    step_css()
    step_trips()
    step_gitignore()
    print("Etapa 1a - resultado:")
    for r in results:
        print("  " + r)
    if any(r.startswith("ERRO") for r in results):
        print("\nAlgum passo falhou. Me mande esta saída.")
    else:
        print("\nPronto! Agora rode:  npm run dev")


if __name__ == "__main__":
    main()
