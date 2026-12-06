# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2a: base do calendário e nova numeração das áreas.
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 1d:

    python garimpatrip_etapa2a_base_calendario.py

O que faz:
  1. sql/05_etapa2a_calendario.sql (NOVO): endereço e coordenadas nos itens do pacote,
     campos do calendário (dia, horário, duração e ordem), aceita a área 11 no banco
     e limpa a tabela do cronograma antigo.
     Rode esse SQL no Supabase depois do script.
  2. src/types/index.ts: os novos campos no tipo PackageItem.
  3. src/lib/categories.ts: a área 8 vira "Calendário da Viagem" e passa a ser
     exibida como área 1; Transporte..Câmbio viram 2..8; 9, 10 e 11 continuam.
     O código interno (category_id) não muda, nada salvo se perde.
  4. PackageClient.tsx: o cronograma antigo sai; o calendário aparece primeiro,
     por enquanto com um aviso de "em construção" (o calendário de verdade vem na 2c).
  5. page.tsx (início), BoxClient.tsx e BudgetArea.tsx: mostram a nova numeração.
  6. Package.module.css: estilo do aviso do calendário.

Cria backup .bak_etapa2a e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa2a"
MARK = "Etapa 2a"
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
            print("Nada foi alterado. Confira se a Etapa 1d foi aplicada.")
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



def create_file(rel, content):
    p = path(*rel.split("/"))
    if os.path.exists(p):
        results.append(("JÁ ESTAVA OK", rel))
        return
    d = os.path.dirname(p)
    if d and not os.path.exists(d):
        os.makedirs(d)
    write(p, content)
    results.append(("CRIADO", rel))


def append_file(rel, block):
    p = path(*rel.split("/"))
    text = read(p)
    if MARK in text:
        results.append(("JÁ ESTAVA OK", rel))
        return
    nl = nl_of(text)
    backup(p)
    sep = "" if text.endswith(("\n", "\r\n")) else nl
    write(p, text + sep + fix_nl(block, nl))
    results.append(("ALTERADO", rel))


SQL = """-- GarimpaTrip - Etapa 2a: base do calendário e endereço dos itens
-- Rode no SQL Editor do Supabase. Só ADICIONA colunas (IF NOT EXISTS: se alguma já
-- existir, nada acontece). A limpeza no fim apaga apenas os itens do cronograma
-- antigo (área 8), que deixa de existir.

-- 1. Endereço e coordenadas de cada item (usados pelo mapa e pelo calendário)
ALTER TABLE public.package_items
  ADD COLUMN IF NOT EXISTS address   TEXT,
  ADD COLUMN IF NOT EXISTS latitude  NUMERIC(9, 6),
  ADD COLUMN IF NOT EXISTS longitude NUMERIC(9, 6),
  ADD COLUMN IF NOT EXISTS place_id  TEXT;

COMMENT ON COLUMN public.package_items.address IS 'Endereço do item. Sem endereço, o item não entra no calendário.';

-- 2. Posição no calendário
ALTER TABLE public.package_items
  ADD COLUMN IF NOT EXISTS cal_date         DATE,
  ADD COLUMN IF NOT EXISTS cal_time         TIME,
  ADD COLUMN IF NOT EXISTS cal_duration_min INTEGER,
  ADD COLUMN IF NOT EXISTS cal_order        INTEGER;

COMMENT ON COLUMN public.package_items.cal_date IS 'Calendário: dia em que o item está (NULL = só no card, fora do calendário).';
COMMENT ON COLUMN public.package_items.cal_time IS 'Calendário: horário de início (opcional).';
COMMENT ON COLUMN public.package_items.cal_duration_min IS 'Calendário: duração em minutos (opcional).';
COMMENT ON COLUMN public.package_items.cal_order IS 'Calendário: ordem do item dentro do dia.';

CREATE INDEX IF NOT EXISTS idx_package_items_cal
  ON public.package_items (trip_id, cal_date)
  WHERE cal_date IS NOT NULL;

-- 3. A área 11 (Dicas & Guias) precisa ser aceita pelo banco.
--    O schema original só permitia category_id de 1 a 10.
ALTER TABLE public.package_items DROP CONSTRAINT IF EXISTS package_items_category_id_check;
ALTER TABLE public.package_items
  ADD CONSTRAINT package_items_category_id_check CHECK (category_id BETWEEN 1 AND 11);

-- 4. Cronograma antigo (área 8): a tabela fica, mas sem itens.
DELETE FROM public.schedule_items;
"""

# ---------- types ----------
TYPES_OLD = """  end_at?: string | null;
  created_at: string;
}"""
TYPES_NEW = """  end_at?: string | null;
  // Etapa 2a: posição no calendário (cal_date NULL = só no card)
  cal_date?: string | null;
  cal_time?: string | null;
  cal_duration_min?: number | null;
  cal_order?: number | null;
  created_at: string;
}"""

# ---------- categories ----------
CAT_OLD = """    code: "schedule",
    title: "Cronograma Diário",
    description: "Roteiro dia a dia, com plano B para dias de chuva.","""
CAT_NEW = """    code: "schedule",
    title: "Calendário da Viagem",
    description: "Seus dias de viagem: passeios, refeições e deslocamentos no lugar certo.","""

CAT_IDS_OLD = """export const ITEM_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 10, 11];
"""
CAT_IDS_NEW = """export const ITEM_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 10, 11];

// Etapa 2a: o calendário (id 8) aparece como área 1 e as áreas 1..7 descem uma posição.
// O id gravado no banco (category_id) não muda.
export function areaNumber(id: number): number {
  if (id === 8) return 1;
  if (id >= 1 && id <= 7) return id + 1;
  return id;
}

/** Áreas na ordem em que aparecem na tela (calendário primeiro). */
export const PACKAGE_AREAS: CategoryStyle[] = [...PACKAGE_CATEGORIES].sort(
  (a, b) => areaNumber(a.id) - areaNumber(b.id),
);

/** Áreas cujos itens podem ser inseridos no calendário (só com endereço). */
export const CALENDAR_CATEGORY_IDS = [3, 4, 6, 11];
"""

# ---------- PackageClient ----------
PC = [
    ("""import { ScheduleArea } from "@/components/package/ScheduleArea";
""", ""),
    ("""import { PACKAGE_CATEGORIES } from "@/lib/categories";""",
     """import { PACKAGE_AREAS, areaNumber } from "@/lib/categories";"""),
    ("""{PACKAGE_CATEGORIES.map((cat) => {""", """{PACKAGE_AREAS.map((cat) => {"""),
    ("""                        style={{ background: cat.bg, color: cat.color }}>
                        {cat.id}
                      </span>""",
     """                        style={{ background: cat.bg, color: cat.color }}>
                        {areaNumber(cat.id)}
                      </span>"""),
    ("""                    {cat.id === 8 && supabase && (
                      <ScheduleArea
                        supabase={supabase}
                        trip={selectedTrip}
                        items={schedule}
                        onChange={setSchedule}
                        onError={setError}
                      />
                    )}""",
     """                    {/* Etapa 2a: o cronograma antigo saiu; o calendário chega na Etapa 2c */}
                    {cat.id === 8 && (
                      <p className={styles.calendarSoon}>
                        Em construção: em breve você vai arrastar passeios, refeições e
                        deslocamentos para os dias da viagem. Transporte de ida e volta e
                        hospedagem vão aparecer sozinhos.
                      </p>
                    )}"""),
]

HOME = [
    ("""import { PACKAGE_CATEGORIES } from "@/lib/categories";""",
     """import { PACKAGE_AREAS, areaNumber } from "@/lib/categories";"""),
    ("""{PACKAGE_CATEGORIES.map((cat, i) => {
            const Icon = ICONS[i] || Compass;""",
     """{/* Etapa 2a: calendário primeiro, nova numeração */}
          {PACKAGE_AREAS.map((cat) => {
            const Icon = ICONS[cat.id - 1] || Compass;"""),
    ("""{cat.id}. {cat.title}""", """{areaNumber(cat.id)}. {cat.title}"""),
]

BOX = [
    ("""import { DEFAULT_PACKAGE_CATEGORY, ITEM_CATEGORY_IDS, categoryById } from '@/lib/categories';""",
     """import { DEFAULT_PACKAGE_CATEGORY, ITEM_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories'; // Etapa 2a"""),
    ("""{id}. {categoryById(id)?.title}""", """{areaNumber(id)}. {categoryById(id)?.title}"""),
]

BUDGET = [
    ("""import { ITEM_CATEGORY_IDS, categoryById } from '@/lib/categories';""",
     """import { ITEM_CATEGORY_IDS, areaNumber, categoryById } from '@/lib/categories'; // Etapa 2a"""),
    ("""{id}. {cat.title}""", """{areaNumber(id)}. {cat.title}"""),
]

CSS_ADD = """
/* Etapa 2a: aviso do calendário em construção */
.calendarSoon {
  margin: 0;
  padding: 0.8rem 1rem;
  border-radius: 10px;
  background: var(--bg-sand-50);
  border: 1px dashed var(--cat-schedule-border);
  color: var(--text-muted);
  font-size: 0.85rem;
  line-height: 1.5;
}
"""

if not os.path.exists(path("package.json")):
    print("ERRO: rode este script na pasta raiz do projeto (onde fica o package.json).")
    sys.exit(1)

create_file("sql/05_etapa2a_calendario.sql", SQL)
patch_file("src/types/index.ts", [(TYPES_OLD, TYPES_NEW)])
patch_file("src/lib/categories.ts", [(CAT_OLD, CAT_NEW), (CAT_IDS_OLD, CAT_IDS_NEW)])
patch_file("src/components/package/PackageClient.tsx", PC)
patch_file("src/app/page.tsx", HOME)
patch_file("src/components/box/BoxClient.tsx", BOX)
patch_file("src/components/package/BudgetArea.tsx", BUDGET)
append_file("src/styles/Package.module.css", CSS_ADD)

print("")
print("GarimpaTrip - Etapa 2a concluída")
print("-" * 50)
for status, rel in results:
    print("  {:<16} {}".format(status, rel))
print("-" * 50)
print("Backups: arquivos com final " + SUFFIX)
print("Banco de dados: rode sql/05_etapa2a_calendario.sql no SQL Editor do Supabase.")
