# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2b: cards enriquecidos (endereço, link, preço e observação).
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 2a:

    python garimpatrip_etapa2b_cards_enriquecidos.py

O que faz (sem alteração no banco: usa as colunas criadas na 2a):
  1. Passeios, Deslocamento local, Alimentação e Dicas & Guias ganham um formulário
     novo: nome, endereço (autocomplete), link, preço e observação. Só o nome é
     obrigatório.
  2. Deslocamento local ganha tipos: aluguel de carro (retirada e devolução),
     transfer e Uber/táxi (origem e destino), passe de transporte (só valor) e outro.
  3. Cada item dessas áreas mostra se pode ir ao calendário: sem endereço aparece
     "Falta o endereço para inserir no calendário".
  4. O autocomplete de endereço ganha um X para apagar, e a lista de sugestões passa
     a ter estilo (o estilo estava num arquivo que não chegava nela).
  5. Documentação, Câmbio e Checklist deixam de mostrar o campo de endereço.

Cria backup .bak_etapa2b e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa2b"
MARK = "Etapa 2b"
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
            print("Nada foi alterado neste arquivo. Confira se a Etapa 2a foi aplicada.")
            sys.exit(1)
        new = new.replace(o, fix_nl(rep, nl), 1)
    backup(p)
    write(p, new)
    results.append(("ALTERADO", rel))


def replace_file(rel, content):
    p = path(*rel.split("/"))
    if not os.path.exists(p):
        print("ERRO: arquivo não encontrado: " + rel)
        sys.exit(1)
    text = read(p)
    if MARK in text:
        results.append(("JÁ ESTAVA OK", rel))
        return
    backup(p)
    write(p, fix_nl(content, nl_of(text)))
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


NEW_FILES = {'src/lib/itemKinds.ts': '// Etapa 2b: detalhes extras dos itens que podem ir ao calendário\n// (Passeios, Deslocamento local, Alimentação e Dicas & Guias).\n// Os tipos de deslocamento e o endereço de destino ficam em meta_details,\n// sem coluna nova no banco.\nimport type { PackageItem } from "@/types";\nimport { CALENDAR_CATEGORY_IDS } from "@/lib/categories";\n\nexport type TransportKind = "carro" | "transfer" | "app" | "passe" | "outro";\n\nexport interface KindOption {\n  value: TransportKind;\n  label: string;\n  /** Texto de exemplo do campo nome */\n  example: string;\n  /** Rótulo do endereço principal (null = este tipo não tem endereço) */\n  addressLabel: string | null;\n  /** Rótulo do segundo endereço (destino / devolução), se existir */\n  destLabel?: string;\n}\n\nexport const TRANSPORT_KINDS: KindOption[] = [\n  { value: "carro", label: "Aluguel de carro", example: "Ex.: Localiza, retirada no aeroporto", addressLabel: "Endereço de retirada", destLabel: "Endereço de devolução (se for outro)" },\n  { value: "transfer", label: "Transfer", example: "Ex.: Transfer aeroporto → hotel", addressLabel: "Origem", destLabel: "Destino" },\n  { value: "app", label: "Uber / táxi", example: "Ex.: Uber até o Pelourinho", addressLabel: "Origem", destLabel: "Destino" },\n  { value: "passe", label: "Passe de metrô / cartão de transporte", example: "Ex.: Bilhete Único, 7 dias", addressLabel: null },\n  { value: "outro", label: "Outro", example: "Ex.: Balsa para a ilha", addressLabel: "Endereço" },\n];\n\nexport function kindOf(item: Pick<PackageItem, "meta_details">): TransportKind | null {\n  const k = item.meta_details && (item.meta_details as Record<string, unknown>).kind;\n  return typeof k === "string" && TRANSPORT_KINDS.some((o) => o.value === k) ? (k as TransportKind) : null;\n}\n\nexport function kindOption(kind: TransportKind | null): KindOption | undefined {\n  return TRANSPORT_KINDS.find((o) => o.value === kind);\n}\n\nexport interface DestPlace {\n  address: string;\n  latitude: number;\n  longitude: number;\n}\n\nexport function destOf(item: Pick<PackageItem, "meta_details">): DestPlace | null {\n  const m = (item.meta_details || {}) as Record<string, unknown>;\n  if (typeof m.dest_address !== "string" || !m.dest_address) return null;\n  return { address: m.dest_address, latitude: Number(m.dest_lat), longitude: Number(m.dest_lon) };\n}\n\n/** Texto e exemplos de cada área com detalhes. */\nexport const AREA_FORM_TEXT: Record<number, { name: string; address: string }> = {\n  3: { name: "Nome da atração (ex.: Cristo Redentor)", address: "Endereço da atração" },\n  4: { name: "Descrição do deslocamento", address: "Endereço" },\n  6: { name: "Restaurante, café ou bar (ex.: Casa da Feijoada)", address: "Endereço do restaurante" },\n  11: { name: "Título da dica ou guia", address: "Endereço (se for um lugar)" },\n};\n\nexport function hasDetails(categoryId: number): boolean {\n  return CALENDAR_CATEGORY_IDS.includes(categoryId);\n}\n\n/** O item tem o necessário para ir ao calendário? (regra: precisa de endereço) */\nexport function calendarBlocker(item: PackageItem): string | null {\n  if (!hasDetails(item.category_id)) return null;\n  if (item.category_id === 4 && kindOf(item) === "passe") return "Passe de transporte fica fora do calendário (só entra no orçamento).";\n  if (!item.address || item.latitude == null || item.longitude == null) return "Falta o endereço para inserir no calendário.";\n  return null;\n}\n\n/** Link digitado sem http(s) ganha https:// na frente. Vazio vira null. */\nexport function normalizeUrl(v: string): string | null {\n  const t = v.trim();\n  if (!t) return null;\n  return /^https?:\\/\\//i.test(t) ? t : `https://${t}`;\n}\n', 'src/components/package/AddItemForm.tsx': '\'use client\';\n// Etapa 2b: formulário de novo item para Passeios, Deslocamento local, Alimentação\n// e Dicas & Guias: nome, endereço (autocomplete), link, preço e observação.\n// Só o nome é obrigatório; sem endereço o item fica no card e não vai ao calendário.\nimport React, { useState } from \'react\';\nimport { ChevronDown, ChevronUp, Plus } from \'lucide-react\';\nimport { parseMoney } from \'@/lib/format\';\nimport { LocationAutocomplete } from \'@/components/package/LocationAutocomplete\';\nimport { AREA_FORM_TEXT, TRANSPORT_KINDS, kindOption, normalizeUrl, type TransportKind } from \'@/lib/itemKinds\';\nimport type { PackageItem } from \'@/types\';\nimport styles from \'@/styles/Package.module.css\';\n\ntype Place = { address: string; latitude: number; longitude: number; place_id: string };\n\ninterface Props {\n  categoryId: number;\n  onAdd: (payload: Partial<PackageItem>) => Promise<boolean>;\n}\n\nexport function AddItemForm({ categoryId, onAdd }: Props) {\n  const isTransport = categoryId === 4;\n  const [kind, setKind] = useState<TransportKind>(\'transfer\');\n  const [title, setTitle] = useState(\'\');\n  const [place, setPlace] = useState<Place | null>(null);\n  const [dest, setDest] = useState<Place | null>(null);\n  const [url, setUrl] = useState(\'\');\n  const [cost, setCost] = useState(\'\');\n  const [notes, setNotes] = useState(\'\');\n  const [more, setMore] = useState(false);\n  const [saving, setSaving] = useState(false);\n  const [formKey, setFormKey] = useState(0); // zera os campos de endereço depois de salvar\n\n  const text = AREA_FORM_TEXT[categoryId] ?? { name: \'Novo item\', address: \'Endereço\' };\n  const opt = isTransport ? kindOption(kind) : undefined;\n  const addressLabel = isTransport ? opt?.addressLabel ?? null : text.address;\n  const destLabel = isTransport ? opt?.destLabel : undefined;\n\n  const reset = () => {\n    setTitle(\'\'); setPlace(null); setDest(null); setUrl(\'\'); setCost(\'\'); setNotes(\'\');\n    setFormKey((k) => k + 1);\n  };\n\n  const submit = async (e: React.FormEvent) => {\n    e.preventDefault();\n    if (!title.trim() || saving) return;\n    const meta: Record<string, unknown> = {};\n    if (isTransport) meta.kind = kind;\n    if (destLabel && dest) {\n      meta.dest_address = dest.address;\n      meta.dest_lat = dest.latitude;\n      meta.dest_lon = dest.longitude;\n    }\n    const payload: Partial<PackageItem> = {\n      title: title.trim().slice(0, 200),\n      estimated_cost: parseMoney(cost) ?? 0,\n      external_url: normalizeUrl(url),\n      notes: notes.trim() || null,\n      meta_details: meta,\n    };\n    if (addressLabel && place) Object.assign(payload, place);\n    setSaving(true);\n    const ok = await onAdd(payload);\n    setSaving(false);\n    if (ok) reset();\n  };\n\n  return (\n    <form className={styles.detailForm} onSubmit={submit}>\n      {isTransport && (\n        <select className="gt-input" value={kind} onChange={(e) => { setKind(e.target.value as TransportKind); setDest(null); }} aria-label="Tipo de deslocamento">\n          {TRANSPORT_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}\n        </select>\n      )}\n      <input\n        className="gt-input"\n        placeholder={isTransport ? opt?.example : text.name}\n        value={title}\n        maxLength={200}\n        onChange={(e) => setTitle(e.target.value)}\n        aria-label="Nome"\n      />\n      {addressLabel ? (\n        <LocationAutocomplete key={`a-${formKey}-${kind}`} placeholder={addressLabel} onSelect={setPlace} />\n      ) : (\n        <span className={styles.dateHint}>Este tipo fica fora do calendário: informe só o valor.</span>\n      )}\n      {destLabel && (\n        <LocationAutocomplete key={`d-${formKey}-${kind}`} placeholder={destLabel} onSelect={setDest} />\n      )}\n      {more && (\n        <>\n          <input className="gt-input" placeholder="Link (site do lugar ou onde você encontrou)" value={url} onChange={(e) => setUrl(e.target.value)} inputMode="url" aria-label="Link" />\n          <textarea className={`gt-input ${styles.notesInput}`} placeholder="Observação (horário de funcionamento, dica, reserva…)" value={notes} rows={2} onChange={(e) => setNotes(e.target.value)} aria-label="Observação" />\n        </>\n      )}\n      <div className={styles.detailFormRow}>\n        <button type="button" className={styles.moreToggle} onClick={() => setMore((m) => !m)}>\n          {more ? <ChevronUp size={13} /> : <ChevronDown size={13} />}\n          {more ? \'Menos detalhes\' : \'Link e observação\'}\n        </button>\n        <input className={`gt-input ${styles.costInput}`} placeholder="R$" inputMode="decimal" value={cost} onChange={(e) => setCost(e.target.value)} aria-label="Preço" />\n        <button type="submit" className="gt-btn gt-btn-dark gt-btn-sm" disabled={!title.trim() || saving} aria-label="Adicionar item">\n          <Plus size={14} /> Adicionar\n        </button>\n      </div>\n    </form>\n  );\n}\n', 'src/components/package/ItemDetails.tsx': '\'use client\';\n// Etapa 2b: detalhes de um item de Passeios, Deslocamento local, Alimentação ou\n// Dicas & Guias: tipo (só deslocamento), endereço, destino, link, observação e\n// o aviso se o item pode ou não ir ao calendário (precisa de endereço).\nimport React, { useEffect, useState } from \'react\';\nimport { CalendarCheck, CalendarX, ChevronDown, ChevronUp } from \'lucide-react\';\nimport { LocationAutocomplete } from \'@/components/package/LocationAutocomplete\';\nimport { TRANSPORT_KINDS, calendarBlocker, destOf, kindOf, kindOption, normalizeUrl, type TransportKind } from \'@/lib/itemKinds\';\nimport type { PackageItem } from \'@/types\';\nimport styles from \'@/styles/Package.module.css\';\n\ninterface Props {\n  item: PackageItem;\n  onUpdate: (id: string, patch: Partial<PackageItem>) => Promise<boolean> | boolean | void;\n}\n\nexport function ItemDetails({ item, onUpdate }: Props) {\n  const isTransport = item.category_id === 4;\n  const kind = isTransport ? kindOf(item) ?? \'outro\' : null;\n  const opt = kindOption(kind);\n  const addressLabel = isTransport ? opt?.addressLabel ?? null : \'Endereço\';\n  const destLabel = isTransport ? opt?.destLabel : undefined;\n  const dest = destOf(item);\n\n  const [url, setUrl] = useState(item.external_url ?? \'\');\n  const [notes, setNotes] = useState(item.notes ?? \'\');\n  const [open, setOpen] = useState(Boolean(item.external_url || item.notes));\n  useEffect(() => { setUrl(item.external_url ?? \'\'); }, [item.external_url]);\n  useEffect(() => { setNotes(item.notes ?? \'\'); }, [item.notes]);\n\n  const meta = (item.meta_details || {}) as Record<string, unknown>;\n  const saveMeta = (patch: Record<string, unknown>) => onUpdate(item.id, { meta_details: { ...meta, ...patch } });\n\n  const changeKind = (k: TransportKind) => {\n    const next = kindOption(k);\n    const patch: Partial<PackageItem> = { meta_details: { ...meta, kind: k, ...(next?.destLabel ? {} : { dest_address: null, dest_lat: null, dest_lon: null }) } };\n    if (!next?.addressLabel) Object.assign(patch, { address: null, latitude: null, longitude: null, place_id: null });\n    onUpdate(item.id, patch);\n  };\n\n  const blocker = calendarBlocker(item);\n\n  return (\n    <div className={styles.details}>\n      {isTransport && (\n        <select className={`gt-input ${styles.kindSelect}`} value={kind ?? \'outro\'} onChange={(e) => changeKind(e.target.value as TransportKind)} aria-label="Tipo de deslocamento">\n          {TRANSPORT_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}\n        </select>\n      )}\n      {addressLabel && (\n        <div className={styles.itemLocation}>\n          <LocationAutocomplete\n            value={item.address}\n            placeholder={addressLabel}\n            onSelect={(place) => onUpdate(item.id, place)}\n            onClear={() => onUpdate(item.id, { address: null, latitude: null, longitude: null, place_id: null })}\n          />\n        </div>\n      )}\n      {destLabel && (\n        <div className={styles.itemLocation}>\n          <LocationAutocomplete\n            value={dest?.address}\n            placeholder={destLabel}\n            onSelect={(p) => saveMeta({ dest_address: p.address, dest_lat: p.latitude, dest_lon: p.longitude })}\n            onClear={() => saveMeta({ dest_address: null, dest_lat: null, dest_lon: null })}\n          />\n        </div>\n      )}\n\n      <button type="button" className={styles.moreToggle} onClick={() => setOpen((o) => !o)}>\n        {open ? <ChevronUp size={13} /> : <ChevronDown size={13} />}\n        {open ? \'Esconder link e observação\' : \'Link e observação\'}\n      </button>\n      {open && (\n        <>\n          <input\n            className="gt-input"\n            placeholder="Link (site do lugar ou onde você encontrou)"\n            value={url}\n            inputMode="url"\n            onChange={(e) => setUrl(e.target.value)}\n            onBlur={() => { const v = normalizeUrl(url); if (v !== (item.external_url ?? null)) onUpdate(item.id, { external_url: v }); }}\n            aria-label="Link"\n          />\n          <textarea\n            className={`gt-input ${styles.notesInput}`}\n            placeholder="Observação (horário de funcionamento, dica, reserva…)"\n            value={notes}\n            rows={2}\n            onChange={(e) => setNotes(e.target.value)}\n            onBlur={() => { const v = notes.trim() || null; if (v !== (item.notes ?? null)) onUpdate(item.id, { notes: v }); }}\n            aria-label="Observação"\n          />\n        </>\n      )}\n\n      <p className={blocker ? styles.calHintOff : styles.calHintOn}>\n        {blocker ? <CalendarX size={13} /> : <CalendarCheck size={13} />}\n        {blocker ?? \'Tem endereço: pode ir ao calendário (o botão chega em breve).\'}\n      </p>\n    </div>\n  );\n}\n'}

LOCATION_AUTOCOMPLETE = '"use client";\n// Autocomplete de endereço (Photon / OpenStreetMap, gratuito, chamado direto do navegador).\n// Etapa 2b: botão para limpar o endereço e estilos movidos para o globals.css\n// (antes estavam no Package.module.css e a lista de sugestões ficava sem estilo).\nimport React, { useEffect, useState } from "react";\nimport { X } from "lucide-react";\n\ntype Suggestion = { name: string; street?: string; housenumber?: string; city?: string; state?: string; country?: string; lat: number; lon: number; osm_id?: number; osm_type?: string };\nexport type PickedPlace = { address: string; latitude: number; longitude: number; place_id: string };\ninterface Props {\n  value?: string | null;\n  placeholder?: string;\n  onSelect: (place: PickedPlace) => void;\n  /** Se informado, aparece um X para apagar o endereço. */\n  onClear?: () => void;\n}\n\nexport function LocationAutocomplete({ value, placeholder = "Endereço opcional para aparecer no mapa", onSelect, onClear }: Props) {\n  const [query, setQuery] = useState(value || "");\n  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);\n  const [loading, setLoading] = useState(false);\n  // endereço escolhido na lista (evita buscar de novo o que acabou de ser escolhido)\n  const [picked, setPicked] = useState(value || "");\n  useEffect(() => { setQuery(value || ""); setPicked(value || ""); }, [value]);\n  useEffect(() => {\n    if (query.trim().length < 3 || query === picked) { setSuggestions([]); return; }\n    let cancelled = false;\n    const timer = window.setTimeout(async () => {\n      setLoading(true);\n      try {\n        const url = `https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=5&lang=pt`;\n        const response = await fetch(url);\n        const data = await response.json() as { features?: Array<{ properties: Suggestion; geometry: { coordinates: [number, number] } }> };\n        if (!cancelled) setSuggestions((data.features || []).map((feature) => ({ ...feature.properties, lon: feature.geometry.coordinates[0], lat: feature.geometry.coordinates[1] })));\n      } catch { if (!cancelled) setSuggestions([]); }\n      finally { if (!cancelled) setLoading(false); }\n    }, 350);\n    return () => { cancelled = true; window.clearTimeout(timer); };\n  }, [query, picked]);\n  const label = (place: Suggestion) => [place.name, place.street, place.housenumber, place.city, place.state, place.country].filter(Boolean).join(", ");\n  return (\n    <div className="gt-location-autocomplete">\n      <div className="gt-location-field">\n        <input className="gt-input" value={query} placeholder={placeholder} onChange={(event) => setQuery(event.target.value)} aria-label={placeholder} />\n        {onClear && value && (\n          <button type="button" className="gt-location-clear" onClick={() => { setQuery(""); setPicked(""); setSuggestions([]); onClear(); }} aria-label="Apagar endereço" title="Apagar endereço">\n            <X size={13} />\n          </button>\n        )}\n      </div>\n      {loading && <small>Buscando endereço…</small>}\n      {!loading && query.trim().length >= 3 && query !== picked && suggestions.length === 0 && (\n        <small>Escolha um endereço da lista para salvar.</small>\n      )}\n      {suggestions.length > 0 && (\n        <ul className="gt-location-suggestions">\n          {suggestions.map((place, index) => (\n            <li key={`${place.osm_type || "p"}-${place.osm_id || index}`}>\n              <button type="button" onClick={() => { const address = label(place); setQuery(address); setPicked(address); setSuggestions([]); onSelect({ address, latitude: place.lat, longitude: place.lon, place_id: `${place.osm_type || "photon"}:${place.osm_id || address}` }); }}>\n                {label(place)}\n              </button>\n            </li>\n          ))}\n        </ul>\n      )}\n    </div>\n  );\n}\n'

# ---------- PackageItemRow ----------
ROW = [
    ("""import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';
""",
     """import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';
import { ItemDetails } from '@/components/package/ItemDetails'; // Etapa 2b
import { hasDetails } from '@/lib/itemKinds';
"""),
    ("""      <div className={styles.itemLocation}><LocationAutocomplete value={item.address} onSelect={(place) => onUpdate(item.id, place)} /></div>
""",
     """      {/* Etapa 2b: endereço simples só no Transporte e na Hospedagem; Passeios,
          Deslocamento, Alimentação e Dicas têm os detalhes completos */}
      {(isTransport || isHotel) && (
        <div className={styles.itemLocation}><LocationAutocomplete value={item.address} onSelect={(place) => onUpdate(item.id, place)} /></div>
      )}
      {hasDetails(item.category_id) && <ItemDetails item={item} onUpdate={onUpdate} />}
"""),
]

# ---------- PackageClient ----------
PC = [
    ("""import { PackageItemRow } from "@/components/package/PackageItemRow";
""",
     """import { PackageItemRow } from "@/components/package/PackageItemRow";
import { AddItemForm } from "@/components/package/AddItemForm"; // Etapa 2b
"""),
    ("""import { PACKAGE_AREAS, areaNumber } from "@/lib/categories";""",
     """import { CALENDAR_CATEGORY_IDS, PACKAGE_AREAS, areaNumber } from "@/lib/categories";"""),
    ("""  if (!authLoading && !user) {""",
     """  // Etapa 2b: novo item com detalhes (nome, endereço, link, preço, observação)
  const addDetailedItem = async (categoryId: number, payload: Partial<PackageItem>): Promise<boolean> => {
    if (!supabase || !selectedId) return false;
    const { data, error: err } = await supabase
      .from("package_items")
      .insert({ ...payload, trip_id: selectedId, category_id: categoryId })
      .select("*")
      .single();
    if (err) {
      toast.error("Não foi possível salvar o item.", { description: err.message, duration: 8000 });
      return false;
    }
    setItems((prev) => [...prev, data as PackageItem]);
    if (!payload.address && !(categoryId === 4 && (payload.meta_details as Record<string, unknown> | undefined)?.kind === "passe")) {
      toast.info("Item salvo sem endereço.", {
        duration: 6000,
        description: "Ele fica no card. Para ir ao calendário, informe o endereço.",
      });
    }
    return true;
  };

  if (!authLoading && !user) {"""),
    ("""                        <form
                          className={styles.addForm}""",
     """                        {CALENDAR_CATEGORY_IDS.includes(cat.id) ? (
                          <AddItemForm
                            categoryId={cat.id}
                            onAdd={(payload) => addDetailedItem(cat.id, payload)}
                          />
                        ) : (
                        <form
                          className={styles.addForm}"""),
    ("""                            <Plus size={14} />
                          </button>
                        </form>
                      </>""",
     """                            <Plus size={14} />
                          </button>
                        </form>
                        )}
                      </>"""),
]

GLOBAL_CSS = """
/* Etapa 2b: autocomplete de endereço (estava no Package.module.css e não chegava aqui) */
.gt-location-autocomplete { position: relative; width: 100%; }
.gt-location-field { position: relative; }
.gt-location-field .gt-input { padding-right: 2rem; }
.gt-location-clear {
  position: absolute; right: 0.4rem; top: 50%; transform: translateY(-50%);
  display: inline-flex; align-items: center; justify-content: center;
  width: 1.4rem; height: 1.4rem; border: 0; border-radius: 999px;
  background: var(--bg-sand-200); color: var(--text-muted); cursor: pointer;
}
.gt-location-clear:hover { background: var(--bg-sand-300); }
.gt-location-autocomplete small { display: block; color: var(--text-muted); margin-top: 0.25rem; font-size: 0.75rem; }
.gt-location-suggestions {
  position: absolute; z-index: 40; top: calc(100% + 2px); left: 0; right: 0;
  margin: 0; padding: 0.25rem; list-style: none; background: #fff;
  border: 1px solid var(--bg-sand-300); border-radius: 10px;
  box-shadow: 0 8px 22px rgba(36, 28, 16, 0.14);
}
.gt-location-suggestions button {
  width: 100%; text-align: left; border: 0; background: transparent;
  padding: 0.55rem 0.65rem; cursor: pointer; color: var(--text-dark);
  font: inherit; font-size: 0.85rem; border-radius: 8px;
}
.gt-location-suggestions button:hover { background: var(--bg-sand-50); }
"""

MODULE_CSS = """
/* Etapa 2b: formulário e detalhes dos itens que podem ir ao calendário */
.detailForm {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 0.7rem;
  border: 1px dashed var(--bg-sand-300);
  border-radius: 12px;
  background: var(--bg-sand-50);
}
.detailFormRow {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
}
.detailFormRow .moreToggle { margin-right: auto; }
.moreToggle {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  align-self: flex-start;
  border: 0;
  background: transparent;
  padding: 0.15rem 0;
  color: var(--text-muted);
  font-size: 0.78rem;
  font-weight: 700;
  cursor: pointer;
}
.moreToggle:hover { color: var(--brand-dark); text-decoration: underline; }
.notesInput { resize: vertical; min-height: 2.6rem; font-size: 0.85rem; }
.details {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}
.details .itemLocation { margin-top: 0; }
.kindSelect { font-size: 0.82rem; padding: 0.4rem 0.6rem; }
.calHintOn,
.calHintOff {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0;
  font-size: 0.75rem;
  font-weight: 600;
}
.calHintOn { color: #17643a; }
.calHintOff { color: var(--text-muted); font-style: italic; }
"""

if not os.path.exists(path("package.json")):
    print("ERRO: rode este script na pasta raiz do projeto (onde fica o package.json).")
    sys.exit(1)
if "areaNumber" not in read(path("src", "lib", "categories.ts")):
    print("ERRO: a Etapa 2a ainda não foi aplicada. Rode a 2a antes desta.")
    sys.exit(1)

for rel, content in NEW_FILES.items():
    create_file(rel, content)
replace_file("src/components/package/LocationAutocomplete.tsx", LOCATION_AUTOCOMPLETE)
patch_file("src/components/package/PackageItemRow.tsx", ROW)
patch_file("src/components/package/PackageClient.tsx", PC)
append_file("src/styles/globals.css", GLOBAL_CSS)
append_file("src/styles/Package.module.css", MODULE_CSS)

print("")
print("GarimpaTrip - Etapa 2b concluída")
print("-" * 50)
for status, rel in results:
    print("  {:<16} {}".format(status, rel))
print("-" * 50)
print("Backups: arquivos com final " + SUFFIX)
print("Banco de dados: nenhuma alteração (usa as colunas da Etapa 2a).")
