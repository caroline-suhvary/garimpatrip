#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2e: calendário semanal estilo Roterin, com arrastar e soltar (Python 3.9+)

ANTES, rode no terminal (na raiz do projeto):
    npm install @dnd-kit/core @dnd-kit/sortable @dnd-kit/utilities

O que faz:
  1. A área 1 (Calendário da Viagem) vira uma semana em colunas, um dia por coluna:
       - Desktop: todos os dias lado a lado. Se não couberem na largura da página,
         aparece uma barra de rolagem horizontal (e setas para avançar/voltar).
       - Celular: um dia por tela, deslizando para o lado.
  2. Cards arrastáveis: troca de dia e de ordem. No celular, segure o card antes de arrastar.
  3. Bandeja "Guardados nos cards, fora do calendário": itens com endereço que ainda não
     estão no calendário. Arraste da bandeja para um dia; solte na bandeja para tirar
     do calendário (o item nunca é apagado).
  4. Lápis no card: horário de início e duração (mostra "09:00-10:30").
     Respeita a chegada ao destino e a partida do destino (regra da 2d2).
  5. Card arrastado para um lugar onde o horário não faz sentido (fora da ordem do dia
     ou fora da chegada/partida): o horário é apagado e um toast avisa.
  6. Chegada, partida, check-in e check-out ficam fixos na coluna do dia.
  7. "No calendário · Sáb 13/02" nos cards rola o calendário até o dia certo.

Sem SQL (usa as colunas cal_date, cal_time, cal_duration_min e cal_order da Etapa 2a).
Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa2e

Uso (na raiz do projeto, depois da Etapa 2d2):
    python garimpatrip_etapa2e_semana_arrastar.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
LEGENDA = []


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, text, acao):
    path = p(rel)
    if os.path.exists(path):
        bak = path + ".bak_etapa2e"
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    LEGENDA.append((acao, rel))


def replace_once(text, old, new, rel, desc):
    if new in text:
        return text
    if old not in text:
        print("ERRO: não encontrei o trecho esperado em %s (%s)." % (rel, desc))
        print("      Nada foi gravado neste arquivo. Me mande o arquivo para eu ajustar.")
        sys.exit(1)
    return text.replace(old, new, 1)


# ---------------------------------------------------------------------------
# Conferências
# ---------------------------------------------------------------------------
if not os.path.exists(p("package.json")) or not os.path.exists(p("src/components/package/CalendarControl.tsx")):
    print("ERRO: rode na raiz do projeto (onde fica o package.json), depois da Etapa 2d2.")
    sys.exit(1)
if "timeLimits" not in read("src/lib/calendar.ts"):
    print("ERRO: a Etapa 2d2 ainda não foi aplicada. Rode a 2d2 antes desta.")
    sys.exit(1)
faltando = [d for d in ("core", "sortable", "utilities") if not os.path.isdir(p("node_modules/@dnd-kit/" + d))]
if faltando:
    print("ERRO: falta instalar a biblioteca de arrastar e soltar. Rode antes:")
    print("      npm install @dnd-kit/core @dnd-kit/sortable @dnd-kit/utilities")
    sys.exit(1)

# ---------------------------------------------------------------------------
# 1) WeekCalendar.tsx (novo)
# ---------------------------------------------------------------------------
WEEK = '\'use client\';\n// Etapa 2e: calendário semanal estilo Roterin (um dia por coluna, cards arrastáveis).\n// - Desktop: todos os dias lado a lado; se não couberem, a faixa rola na horizontal.\n// - Celular: um dia por tela, deslizando para o lado.\n// - Arrastar muda o dia e a ordem. Soltar na bandeja tira do calendário (o item não é apagado).\n// - Lápis: horário de início e duração. Âncoras (chegada, partida, hotel) ficam fixas.\nimport React, { useCallback, useEffect, useMemo, useRef, useState } from \'react\';\nimport {\n  DndContext,\n  DragOverlay,\n  KeyboardSensor,\n  MouseSensor,\n  TouchSensor,\n  closestCorners,\n  useDroppable,\n  useSensor,\n  useSensors,\n  type DragEndEvent,\n  type DragStartEvent,\n} from \'@dnd-kit/core\';\nimport { SortableContext, sortableKeyboardCoordinates, useSortable, verticalListSortingStrategy } from \'@dnd-kit/sortable\';\nimport { CSS } from \'@dnd-kit/utilities\';\nimport { toast } from \'sonner\';\nimport { ChevronLeft, ChevronRight, GripVertical, Inbox, Pencil, X } from \'lucide-react\';\nimport {\n  DURATION_OPTIONS,\n  anchorsForDay,\n  dayLabel,\n  durationLabel,\n  endTimeLabel,\n  orderDayItems,\n  timeLabel,\n  timeProblemFor,\n  type TimeLimits,\n} from \'@/lib/calendar\';\nimport { CALENDAR_CATEGORY_IDS, areaNumber, categoryById } from \'@/lib/categories\';\nimport { calendarBlocker } from \'@/lib/itemKinds\';\nimport type { PackageItem } from \'@/types\';\nimport styles from \'@/styles/Package.module.css\';\n\nconst TRAY = \'tray\';\nconst dayKey = (d: string) => `day:${d}`;\nconst dateOf = (i: PackageItem) => (i.cal_date ? String(i.cal_date).slice(0, 10) : null);\n\n/** Uma mudança a gravar no banco. */\nexport interface CalendarChange {\n  id: string;\n  cal_date: string | null;\n  cal_order: number | null;\n  cal_time?: string | null;\n  cal_duration_min?: number | null;\n}\n\ninterface Props {\n  days: string[];\n  items: PackageItem[];\n  limits: (date: string) => TimeLimits;\n  onArrange: (changes: CalendarChange[]) => Promise<boolean>;\n}\n\nexport function WeekCalendar({ days, items, limits, onArrange }: Props) {\n  const gridRef = useRef<HTMLDivElement | null>(null);\n  const [canLeft, setCanLeft] = useState(false);\n  const [canRight, setCanRight] = useState(false);\n  const [activeId, setActiveId] = useState<string | null>(null);\n  const [editingId, setEditingId] = useState<string | null>(null);\n  const [trayOpen, setTrayOpen] = useState(true);\n\n  // Setas aparecem só quando há dias escondidos para um dos lados\n  const updateArrows = useCallback(() => {\n    const el = gridRef.current;\n    if (!el) return;\n    setCanLeft(el.scrollLeft > 4);\n    setCanRight(el.scrollLeft + el.clientWidth < el.scrollWidth - 4);\n  }, []);\n\n  useEffect(() => {\n    updateArrows();\n    const el = gridRef.current;\n    if (!el || typeof ResizeObserver === \'undefined\') return;\n    const ro = new ResizeObserver(updateArrows);\n    ro.observe(el);\n    return () => ro.disconnect();\n  }, [updateArrows, days.length, items.length]);\n\n  const scrollDays = (dir: 1 | -1) => {\n    const el = gridRef.current;\n    if (!el) return;\n    el.scrollBy({ left: dir * Math.max(220, el.clientWidth * 0.8), behavior: \'smooth\' });\n  };\n\n  // "No calendário · Sáb 13" (botão nos cards) rola até o dia certo\n  useEffect(() => {\n    const go = (e: Event) => {\n      const d = (e as CustomEvent<string>).detail;\n      setTimeout(() => document.getElementById(`cal-day-${d}`)?.scrollIntoView({ behavior: \'smooth\', block: \'center\', inline: \'center\' }), 60);\n    };\n    window.addEventListener(\'garimpa:cal-goto\', go);\n    return () => window.removeEventListener(\'garimpa:cal-goto\', go);\n  }, []);\n\n  const sensors = useSensors(\n    useSensor(MouseSensor, { activationConstraint: { distance: 6 } }),\n    // No celular: segure o card um instante para arrastar (deslizar rápido rola a tela)\n    useSensor(TouchSensor, { activationConstraint: { delay: 220, tolerance: 8 } }),\n    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),\n  );\n\n  // Colunas: dia -> ids na ordem; bandeja -> itens com endereço fora do calendário\n  const columns = useMemo(() => {\n    const map: Record<string, PackageItem[]> = {};\n    days.forEach((d) => {\n      map[dayKey(d)] = orderDayItems(items.filter((i) => dateOf(i) === d));\n    });\n    map[TRAY] = items.filter((i) => {\n      if (!CALENDAR_CATEGORY_IDS.includes(i.category_id) || calendarBlocker(i)) return false;\n      const d = dateOf(i);\n      return !d || !days.includes(d);\n    });\n    return map;\n  }, [days, items]);\n\n  const byId = useMemo(() => new Map(items.map((i) => [i.id, i])), [items]);\n  const containerOf = (id: string): string | null => {\n    if (id === TRAY || id.startsWith(\'day:\')) return id;\n    for (const [key, list] of Object.entries(columns)) if (list.some((i) => i.id === id)) return key;\n    return null;\n  };\n\n  const onDragStart = (e: DragStartEvent) => {\n    setActiveId(String(e.active.id));\n    setEditingId(null);\n  };\n\n  const onDragEnd = async (e: DragEndEvent) => {\n    setActiveId(null);\n    const { active, over } = e;\n    if (!over) return;\n    const id = String(active.id);\n    const from = containerOf(id);\n    const to = containerOf(String(over.id));\n    const item = byId.get(id);\n    if (!from || !to || !item) return;\n\n    // Soltou na bandeja: tira do calendário\n    if (to === TRAY) {\n      if (from === TRAY) return;\n      const ok = await onArrange([{ id, cal_date: null, cal_order: null, cal_time: null, cal_duration_min: null }]);\n      if (ok) toast.info(\'Saiu do calendário.\', { description: `${item.title.slice(0, 60)} continua no card.` });\n      return;\n    }\n\n    const date = to.slice(4);\n    const target = columns[to].filter((i) => i.id !== id);\n    let index = target.length;\n    if (String(over.id) !== to) {\n      const overIndex = columns[to].findIndex((i) => i.id === String(over.id));\n      if (overIndex >= 0) {\n        index = overIndex;\n        // mesma coluna, descendo: o item passa a ocupar o lugar de quem estava embaixo\n        const oldIndex = columns[to].findIndex((i) => i.id === id);\n        if (from === to && oldIndex >= 0 && oldIndex < overIndex) index = overIndex;\n      }\n    }\n    if (from === to && columns[to].findIndex((i) => i.id === id) === index) return;\n    const ordered = [...target.slice(0, index), item, ...target.slice(index)];\n\n    // Horário: continua se fizer sentido no novo lugar; senão é apagado\n    let time = item.cal_time ? timeLabel(item.cal_time) : null;\n    let reason = \'\';\n    if (time) {\n      const lim = limits(date);\n      const problem = timeProblemFor(lim, time);\n      const pos = ordered.findIndex((i) => i.id === id);\n      const before = ordered.slice(0, pos).reverse().find((i) => i.cal_time);\n      const after = ordered.slice(pos + 1).find((i) => i.cal_time);\n      const outOfOrder =\n        (before && timeLabel(before.cal_time) > time) || (after && timeLabel(after.cal_time) < time);\n      if (problem) reason = problem.toLowerCase();\n      else if (outOfOrder) reason = \'ficou fora da ordem dos horários do dia\';\n      if (reason) time = null;\n    }\n\n    const changes: CalendarChange[] = ordered.map((i, n) => ({\n      id: i.id,\n      cal_date: date,\n      cal_order: n + 1,\n      ...(i.id === id ? { cal_time: time ? `${time}:00` : null } : {}),\n    }));\n    const ok = await onArrange(changes);\n    if (!ok) return;\n    if (reason) {\n      toast.info(`Horário de ${item.title.slice(0, 50)} removido.`, {\n        duration: 8000,\n        description: `O horário ${reason}. Use o lápis para escolher um novo.`,\n      });\n    } else if (from !== to) {\n      toast.success(`${item.title.slice(0, 60)}: ${dayLabel(date)}.`);\n    }\n  };\n\n  // Lápis: salvar horário e duração (e reposicionar o card pela hora)\n  const saveTime = async (item: PackageItem, time: string, duration: number | null) => {\n    const date = dateOf(item);\n    if (!date) return false;\n    const problem = timeProblemFor(limits(date), time || null);\n    if (problem) {\n      toast.error(`${problem}.`, { description: \'Escolha um horário entre a chegada ao destino e a partida do destino.\' });\n      return false;\n    }\n    const column = columns[dayKey(date)] ?? [];\n    const rest = column.filter((i) => i.id !== item.id);\n    const current = column.findIndex((i) => i.id === item.id);\n    let pos = current >= 0 ? current : rest.length;\n    if (time) {\n      const firstLater = rest.findIndex((i) => i.cal_time && timeLabel(i.cal_time) > time);\n      if (firstLater >= 0) pos = firstLater;\n      else {\n        let lastTimed = -1;\n        rest.forEach((i, n) => { if (i.cal_time) lastTimed = n; });\n        pos = lastTimed >= 0 ? lastTimed + 1 : Math.min(pos, rest.length);\n      }\n    }\n    pos = Math.max(0, Math.min(pos, rest.length));\n    const ordered = [...rest.slice(0, pos), item, ...rest.slice(pos)];\n    const changes: CalendarChange[] = ordered.map((i, n) => ({\n      id: i.id,\n      cal_date: date,\n      cal_order: n + 1,\n      ...(i.id === item.id ? { cal_time: time ? `${time}:00` : null, cal_duration_min: duration } : {}),\n    }));\n    const ok = await onArrange(changes);\n    if (ok) setEditingId(null);\n    return ok;\n  };\n\n  const removeItem = async (item: PackageItem) => {\n    const ok = await onArrange([{ id: item.id, cal_date: null, cal_order: null, cal_time: null, cal_duration_min: null }]);\n    if (ok) toast.info(\'Saiu do calendário.\', { description: `${item.title.slice(0, 60)} continua no card.` });\n  };\n\n  if (days.length === 0) {\n    return (\n      <p className={styles.calendarSoon}>\n        Defina as datas da viagem (Ida e Volta no Transporte Principal) para montar o calendário.\n      </p>\n    );\n  }\n\n  const active = activeId ? byId.get(activeId) : null;\n\n  return (\n    <DndContext sensors={sensors} collisionDetection={closestCorners} onDragStart={onDragStart} onDragEnd={onDragEnd} onDragCancel={() => setActiveId(null)}>\n      <div className={styles.wkWrap}>\n        <Tray items={columns[TRAY]} days={days} open={trayOpen} onToggle={() => setTrayOpen((o) => !o)} />\n\n        <div className={styles.wkNav}>\n          <button type="button" className="gt-btn gt-btn-sm" onClick={() => scrollDays(-1)} disabled={!canLeft} aria-label="Dias anteriores">\n            <ChevronLeft size={14} />\n          </button>\n          <span className={styles.wkNavLabel}>\n            {days.length} {days.length === 1 ? \'dia\' : \'dias\'} · {dayLabel(days[0])} a {dayLabel(days[days.length - 1])}\n          </span>\n          <button type="button" className="gt-btn gt-btn-sm" onClick={() => scrollDays(1)} disabled={!canRight} aria-label="Próximos dias">\n            <ChevronRight size={14} />\n          </button>\n        </div>\n        <p className={styles.wkHint}>\n          Arraste os cards para trocar o dia ou a ordem (no celular, segure o card antes de arrastar). Solte na bandeja para tirar do calendário.{canLeft || canRight ? \' Role para o lado (ou use as setas) para ver os outros dias.\' : \'\'}\n        </p>\n\n        <div ref={gridRef} className={styles.wkGrid} onScroll={updateArrows}>\n          {days.map((d) => (\n            <DayColumn\n              key={d}\n              date={d}\n              items={columns[dayKey(d)] ?? []}\n              allItems={items}\n              limits={limits(d)}\n              editingId={editingId}\n              onEdit={setEditingId}\n              onSaveTime={saveTime}\n              onRemove={removeItem}\n            />\n          ))}\n        </div>\n      </div>\n\n      <DragOverlay>{active ? <CardBody item={active} overlay /> : null}</DragOverlay>\n    </DndContext>\n  );\n}\n\nfunction Tray({ items, days, open, onToggle }: { items: PackageItem[]; days: string[]; open: boolean; onToggle: () => void }) {\n  const { setNodeRef, isOver } = useDroppable({ id: TRAY });\n  return (\n    <div ref={setNodeRef} className={`${styles.wkTray} ${isOver ? styles.wkOver : \'\'}`}>\n      <button type="button" className={styles.wkTrayHead} onClick={onToggle}>\n        <Inbox size={14} />\n        Guardados nos cards, fora do calendário ({items.length})\n        <span className={styles.wkTrayToggle}>{open ? \'esconder\' : \'mostrar\'}</span>\n      </button>\n      {open && (\n        <SortableContext id={TRAY} items={items.map((i) => i.id)} strategy={verticalListSortingStrategy}>\n          <div className={styles.wkTrayList}>\n            {items.length === 0 && (\n              <span className={styles.calEmpty}>Nada aqui. Itens com endereço que não estão no calendário aparecem nesta bandeja.</span>\n            )}\n            {items.map((i) => {\n              const d = dateOf(i);\n              return <SortableCard key={i.id} item={i} compact note={d && !days.includes(d) ? `Fora do período (${dayLabel(d)})` : undefined} />;\n            })}\n          </div>\n        </SortableContext>\n      )}\n    </div>\n  );\n}\n\ninterface DayProps {\n  date: string;\n  items: PackageItem[];\n  allItems: PackageItem[];\n  limits: TimeLimits;\n  editingId: string | null;\n  onEdit: (id: string | null) => void;\n  onSaveTime: (item: PackageItem, time: string, duration: number | null) => Promise<boolean>;\n  onRemove: (item: PackageItem) => void;\n}\n\nfunction DayColumn({ date, items, allItems, limits, editingId, onEdit, onSaveTime, onRemove }: DayProps) {\n  const { setNodeRef, isOver } = useDroppable({ id: dayKey(date) });\n  const anchors = anchorsForDay(allItems, date);\n  const top = anchors.filter((a) => !a.startsWith(\'Partida\'));\n  const bottom = anchors.filter((a) => a.startsWith(\'Partida\'));\n  return (\n    <div ref={setNodeRef} id={`cal-day-${date}`} className={`${styles.wkDay} ${isOver ? styles.wkOver : \'\'}`}>\n      <div className={styles.wkDayHead}>\n        <strong>{dayLabel(date)}</strong>\n        <span>{items.length > 0 ? `${items.length} ${items.length === 1 ? \'item\' : \'itens\'}` : \'Dia livre\'}</span>\n      </div>\n      {top.map((a) => <span key={a} className={styles.wkAnchor}>{a}</span>)}\n      <SortableContext id={dayKey(date)} items={items.map((i) => i.id)} strategy={verticalListSortingStrategy}>\n        <div className={styles.wkList}>\n          {items.map((i) => (\n            <SortableCard\n              key={i.id}\n              item={i}\n              problem={timeProblemFor(limits, i.cal_time)}\n              limits={limits}\n              editing={editingId === i.id}\n              onEdit={onEdit}\n              onSaveTime={onSaveTime}\n              onRemove={onRemove}\n            />\n          ))}\n          {items.length === 0 && <span className={styles.wkDrop}>Solte um card aqui</span>}\n        </div>\n      </SortableContext>\n      {bottom.map((a) => <span key={a} className={styles.wkAnchor}>{a}</span>)}\n    </div>\n  );\n}\n\ninterface CardProps {\n  item: PackageItem;\n  compact?: boolean;\n  note?: string;\n  problem?: string | null;\n  limits?: TimeLimits;\n  editing?: boolean;\n  onEdit?: (id: string | null) => void;\n  onSaveTime?: (item: PackageItem, time: string, duration: number | null) => Promise<boolean>;\n  onRemove?: (item: PackageItem) => void;\n}\n\nfunction SortableCard(props: CardProps) {\n  const { item, editing } = props;\n  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: item.id, disabled: editing });\n  const style: React.CSSProperties = { transform: CSS.Translate.toString(transform), transition, opacity: isDragging ? 0.35 : 1 };\n  return (\n    <div ref={setNodeRef} style={style} {...attributes} {...listeners} className={styles.wkCardWrap}>\n      <CardBody {...props} />\n    </div>\n  );\n}\n\nfunction CardBody({ item, compact, note, problem, limits, editing, onEdit, onSaveTime, onRemove, overlay }: CardProps & { overlay?: boolean }) {\n  const cat = categoryById(item.category_id);\n  const time = timeLabel(item.cal_time);\n  const end = endTimeLabel(item.cal_time, item.cal_duration_min);\n  const dur = durationLabel(item.cal_duration_min);\n  return (\n    <div\n      className={`${styles.wkCard} ${compact ? styles.wkCardCompact : \'\'} ${overlay ? styles.wkCardOverlay : \'\'}`}\n      style={{ background: cat?.bg, borderColor: cat?.border }}>\n      <div className={styles.wkCardTop}>\n        <GripVertical size={13} className={styles.wkGrip} aria-hidden />\n        <span className={styles.wkTime}>\n          {time ? (end ? `${time}–${end}` : time) : \'Sem horário\'}\n          {dur && !end ? ` · ${dur}` : \'\'}\n        </span>\n        {!compact && !overlay && onEdit && onRemove && (\n          <span className={styles.wkActions} onKeyDown={(e) => e.stopPropagation()}>\n            <button type="button" onClick={() => onEdit(editing ? null : item.id)} aria-label="Horário e duração" title="Horário e duração">\n              <Pencil size={12} />\n            </button>\n            <button type="button" onClick={() => onRemove(item)} aria-label="Tirar do calendário" title="Tirar do calendário (continua no card)">\n              <X size={12} />\n            </button>\n          </span>\n        )}\n      </div>\n      <span className={styles.wkTitle}>{item.title}</span>\n      <small className={styles.wkArea} style={{ color: cat?.color }}>Área {areaNumber(item.category_id)} · {cat?.title}</small>\n      {note && <span className={styles.calTimeWarn}>{note}</span>}\n      {problem && <span className={styles.calTimeWarn}>{problem}</span>}\n      {editing && onSaveTime && limits && <TimeEditor item={item} limits={limits} onSave={onSaveTime} onCancel={() => onEdit?.(null)} />}\n    </div>\n  );\n}\n\nfunction TimeEditor({ item, limits, onSave, onCancel }: { item: PackageItem; limits: TimeLimits; onSave: (item: PackageItem, time: string, duration: number | null) => Promise<boolean>; onCancel: () => void }) {\n  const [time, setTime] = useState(timeLabel(item.cal_time));\n  const [duration, setDuration] = useState<string>(item.cal_duration_min ? String(item.cal_duration_min) : \'\');\n  const [busy, setBusy] = useState(false);\n  const problem = timeProblemFor(limits, time || null);\n  const stop = (e: React.SyntheticEvent) => e.stopPropagation();\n  return (\n    <div className={styles.wkEditor} onPointerDown={stop} onMouseDown={stop} onTouchStart={stop} onKeyDown={stop}>\n      <label>\n        <span>Início</span>\n        <input type="time" className="gt-input" value={time} min={limits.min ?? undefined} max={limits.max ?? undefined} onChange={(e) => setTime(e.target.value)} />\n      </label>\n      <label>\n        <span>Duração</span>\n        <select className="gt-input" value={duration} onChange={(e) => setDuration(e.target.value)}>\n          <option value="">—</option>\n          {DURATION_OPTIONS.map((m) => <option key={m} value={m}>{durationLabel(m)}</option>)}\n        </select>\n      </label>\n      {(limits.min || limits.max) && (\n        <span className={problem ? styles.calTimeWarn : styles.calNote}>\n          {problem ? `${problem}.` : limits.min ? `Chegada às ${limits.min}.` : `Partida às ${limits.max}.`}\n        </span>\n      )}\n      <div className={styles.calPickerActions}>\n        <button\n          type="button"\n          className="gt-btn gt-btn-dark gt-btn-sm"\n          disabled={busy || Boolean(problem)}\n          onClick={async () => { setBusy(true); await onSave(item, time, duration ? Number(duration) : null); setBusy(false); }}>\n          Salvar\n        </button>\n        <button type="button" className="gt-btn gt-btn-sm" onClick={onCancel} disabled={busy}>Cancelar</button>\n      </div>\n    </div>\n  );\n}\n'

rel = "src/components/package/WeekCalendar.tsx"
existed = os.path.exists(p(rel))
if not existed or read(rel) != WEEK:
    write(rel, WEEK, "ALTERADO" if existed else "CRIADO")

# ---------------------------------------------------------------------------
# 2) calendar.ts: duração, término, ordem do dia e semanas
# ---------------------------------------------------------------------------
CAL_ADD = '\n// Etapa 2e: semana estilo Roterin (ordem, duração e semanas)\n/** Durações oferecidas no lápis do card (minutos). */\nexport const DURATION_OPTIONS = [15, 30, 45, 60, 90, 120, 150, 180, 240, 300, 360, 480];\n\n/** 90 -> "1h30", 45 -> "45 min", 120 -> "2h" */\nexport function durationLabel(min?: number | null): string {\n  if (!min || min <= 0) return "";\n  const h = Math.floor(min / 60);\n  const m = min % 60;\n  if (h === 0) return `${m} min`;\n  return m ? `${h}h${String(m).padStart(2, "0")}` : `${h}h`;\n}\n\n/** Horário de término (início + duração), se couber no mesmo dia. */\nexport function endTimeLabel(time?: string | null, min?: number | null): string {\n  if (!time || !min) return "";\n  const total = +time.slice(0, 2) * 60 + +time.slice(3, 5) + min;\n  if (total >= 24 * 60) return "";\n  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;\n}\n\n/**\n * Ordem dos cards de um dia: a ordem escolhida pela pessoa (arrastar),\n * mas os itens com horário sempre ficam em ordem cronológica entre si.\n */\nexport function orderDayItems(list: PackageItem[]): PackageItem[] {\n  const byOrder = [...list].sort(\n    (a, b) => (a.cal_order ?? 9999) - (b.cal_order ?? 9999) || String(a.created_at).localeCompare(String(b.created_at)),\n  );\n  const slots: number[] = [];\n  byOrder.forEach((i, n) => { if (i.cal_time) slots.push(n); });\n  const timed = slots.map((n) => byOrder[n]).sort((a, b) => String(a.cal_time).localeCompare(String(b.cal_time)));\n  slots.forEach((n, k) => { byOrder[n] = timed[k]; });\n  return byOrder;\n}\n\n/** Divide os dias da viagem em semanas de até 7 dias (a partir do primeiro dia). */\nexport function weekChunks(days: string[]): string[][] {\n  const out: string[][] = [];\n  for (let n = 0; n < days.length; n += 7) out.push(days.slice(n, n + 7));\n  return out;\n}\n'

rel = "src/lib/calendar.ts"
t = read(rel)
if "Etapa 2e" not in t:
    write(rel, t.rstrip("\n") + "\n" + CAL_ADD, "ALTERADO")

# ---------------------------------------------------------------------------
# 3) CalendarControl.tsx: "No calendário · ..." rola até o dia certo
# ---------------------------------------------------------------------------
rel = "src/components/package/CalendarControl.tsx"
t = read(rel)
orig = t
t = replace_once(t,
    """    const el = document.getElementById(`cal-day-${String(item.cal_date).slice(0, 10)}`) || document.getElementById('area-8');
    el?.scrollIntoView({ behavior: 'smooth', block: 'center' });""",
    """    // Etapa 2e: o calendário semanal abre a semana do dia e rola até ele
    window.dispatchEvent(new CustomEvent('garimpa:cal-goto', { detail: String(item.cal_date).slice(0, 10) }));""",
    rel, "ir ao dia")
if t != orig:
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
# 4) PackageClient.tsx: troca a prévia pela semana e grava as mudanças
# ---------------------------------------------------------------------------
rel = "src/components/package/PackageClient.tsx"
t = read(rel)
orig = t
t = replace_once(t,
    'import { CalendarPreview } from "@/components/package/CalendarPreview"; // Etapa 2d\n',
    'import { WeekCalendar, type CalendarChange } from "@/components/package/WeekCalendar"; // Etapa 2e\n',
    rel, "import da semana")
t = replace_once(t,
    """  if (!authLoading && !user) {""",
    """  // Etapa 2e: grava as mudanças do calendário semanal (arrastar, ordem, horário, duração).
  // Só envia ao banco o que mudou de verdade. Se falhar, desfaz na tela.
  const arrangeCalendar = async (changes: CalendarChange[]): Promise<boolean> => {
    if (!supabase) return false;
    const day = (v?: string | null) => (v ? String(v).slice(0, 10) : null);
    const real = changes.filter((c) => {
      const cur = items.find((i) => i.id === c.id);
      if (!cur) return false;
      if (day(cur.cal_date) !== day(c.cal_date)) return true;
      if ((cur.cal_order ?? null) !== (c.cal_order ?? null)) return true;
      if ("cal_time" in c && (cur.cal_time ?? null) !== (c.cal_time ?? null)) return true;
      if ("cal_duration_min" in c && (cur.cal_duration_min ?? null) !== (c.cal_duration_min ?? null)) return true;
      return false;
    });
    if (real.length === 0) return true;
    const before = items;
    const map = new Map(real.map((c) => [c.id, c]));
    setItems((prev) => prev.map((i) => {
      const c = map.get(i.id);
      if (!c) return i;
      const { id: _id, ...patch } = c;
      return { ...i, ...patch };
    }));
    const results = await Promise.all(
      real.map(({ id, ...patch }) => supabase.from("package_items").update(patch).eq("id", id)),
    );
    const failed = results.find((r) => r.error);
    if (failed?.error) {
      setItems(before);
      toast.error("Não foi possível salvar o calendário.", { description: failed.error.message, duration: 8000 });
      load();
      return false;
    }
    return true;
  };

  if (!authLoading && !user) {""",
    rel, "função arrangeCalendar")
t = replace_once(t,
    "{cat.id === 8 && <CalendarPreview days={tripDays} items={items} />}",
    "{cat.id === 8 && <WeekCalendar days={tripDays} items={items} limits={(d) => timeLimits(items, d)} onArrange={arrangeCalendar} />}",
    rel, "troca da prévia")
if t != orig:
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
# 5) Package.module.css
# ---------------------------------------------------------------------------
CSS_OLD = '\n/* Etapa 2e: calendário semanal estilo Roterin */\n.wkWrap {\n  display: flex;\n  flex-direction: column;\n  gap: 0.6rem;\n}\n.wkTray {\n  padding: 0.55rem 0.65rem;\n  border-radius: 12px;\n  background: var(--bg-sand-50);\n  border: 1.5px dashed var(--cat-schedule-border);\n  transition: background 0.15s ease;\n}\n.wkTrayHead {\n  display: flex;\n  align-items: center;\n  gap: 0.4rem;\n  width: 100%;\n  border: 0;\n  background: transparent;\n  padding: 0;\n  font: inherit;\n  font-size: 0.82rem;\n  font-weight: 700;\n  color: var(--text-dark);\n  cursor: pointer;\n  text-align: left;\n}\n.wkTrayToggle {\n  margin-left: auto;\n  font-size: 0.74rem;\n  font-weight: 600;\n  color: var(--text-muted);\n  text-decoration: underline;\n}\n.wkTrayList {\n  display: flex;\n  flex-wrap: wrap;\n  gap: 0.45rem;\n  margin-top: 0.5rem;\n}\n.wkTrayList .wkCardWrap {\n  width: 190px;\n}\n.wkNav {\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  gap: 0.6rem;\n}\n.wkNavLabel {\n  font-size: 0.86rem;\n  font-weight: 700;\n}\n.wkHint {\n  margin: 0;\n  font-size: 0.76rem;\n  color: var(--text-muted);\n  text-align: center;\n}\n.wkGrid {\n  display: grid;\n  grid-auto-flow: column;\n  grid-auto-columns: minmax(175px, 1fr);\n  gap: 0.6rem;\n  overflow-x: auto;\n  padding-bottom: 0.4rem;\n  scroll-snap-type: x mandatory;\n  -webkit-overflow-scrolling: touch;\n}\n.wkDay {\n  display: flex;\n  flex-direction: column;\n  gap: 0.4rem;\n  min-height: 220px;\n  padding: 0.55rem;\n  border-radius: 12px;\n  background: var(--bg-sand-50);\n  border: 1px solid var(--cat-schedule-border);\n  scroll-snap-align: start;\n  scroll-margin-top: 120px;\n  transition: background 0.15s ease, box-shadow 0.15s ease;\n}\n.wkOver {\n  background: var(--cat-schedule-bg);\n  box-shadow: 0 0 0 2px var(--cat-schedule-border) inset;\n}\n.wkDayHead {\n  display: flex;\n  align-items: baseline;\n  justify-content: space-between;\n  gap: 0.4rem;\n  padding-bottom: 0.3rem;\n  border-bottom: 1px solid var(--cat-schedule-border);\n  font-size: 0.86rem;\n}\n.wkDayHead span {\n  font-size: 0.72rem;\n  color: var(--text-muted);\n}\n.wkAnchor {\n  display: block;\n  padding: 0.25rem 0.45rem;\n  border-radius: 8px;\n  background: rgba(26, 24, 22, 0.06);\n  font-size: 0.72rem;\n  font-weight: 700;\n  color: var(--text-muted);\n}\n.wkList {\n  display: flex;\n  flex-direction: column;\n  gap: 0.4rem;\n  flex: 1;\n  min-height: 60px;\n}\n.wkDrop {\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  flex: 1;\n  min-height: 60px;\n  border-radius: 8px;\n  border: 1px dashed var(--cat-schedule-border);\n  font-size: 0.74rem;\n  color: var(--text-muted);\n  font-style: italic;\n}\n.wkCardWrap {\n  touch-action: manipulation;\n  cursor: grab;\n}\n.wkCardWrap:active {\n  cursor: grabbing;\n}\n.wkCard {\n  display: flex;\n  flex-direction: column;\n  gap: 0.2rem;\n  padding: 0.45rem 0.55rem;\n  border-radius: 10px;\n  border: 1.5px solid transparent;\n  font-size: 0.8rem;\n  line-height: 1.3;\n  user-select: none;\n}\n.wkCardCompact {\n  padding: 0.35rem 0.5rem;\n}\n.wkCardOverlay {\n  box-shadow: 0 10px 24px rgba(26, 24, 22, 0.22);\n  transform: rotate(-1.5deg);\n  cursor: grabbing;\n  max-width: 220px;\n}\n.wkCardTop {\n  display: flex;\n  align-items: center;\n  gap: 0.3rem;\n}\n.wkGrip {\n  opacity: 0.5;\n  flex-shrink: 0;\n}\n.wkTime {\n  font-size: 0.74rem;\n  font-weight: 800;\n}\n.wkActions {\n  display: inline-flex;\n  gap: 0.15rem;\n  margin-left: auto;\n}\n.wkActions button {\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  width: 22px;\n  height: 22px;\n  border: 0;\n  border-radius: 6px;\n  background: rgba(255, 255, 255, 0.55);\n  color: inherit;\n  cursor: pointer;\n}\n.wkActions button:hover {\n  background: #fff;\n}\n.wkTitle {\n  font-weight: 700;\n  word-break: break-word;\n}\n.wkArea {\n  font-size: 0.68rem;\n  font-weight: 700;\n  opacity: 0.85;\n}\n.wkEditor {\n  display: flex;\n  flex-direction: column;\n  gap: 0.35rem;\n  margin-top: 0.3rem;\n  padding: 0.45rem;\n  border-radius: 8px;\n  background: rgba(255, 255, 255, 0.7);\n  cursor: default;\n}\n.wkEditor label {\n  display: flex;\n  flex-direction: column;\n  gap: 0.1rem;\n  font-size: 0.7rem;\n  font-weight: 700;\n}\n@media (max-width: 640px) {\n  .wkGrid {\n    grid-auto-columns: 86%;\n  }\n  .wkTrayList .wkCardWrap {\n    width: 100%;\n  }\n}\n'
CSS = '\n/* Etapa 2e: calendário estilo Roterin (dias lado a lado, rolagem horizontal) */\n.wkWrap {\n  display: flex;\n  flex-direction: column;\n  gap: 0.6rem;\n}\n.wkTray {\n  padding: 0.55rem 0.65rem;\n  border-radius: 12px;\n  background: var(--bg-sand-50);\n  border: 1.5px dashed var(--cat-schedule-border);\n  transition: background 0.15s ease;\n}\n.wkTrayHead {\n  display: flex;\n  align-items: center;\n  gap: 0.4rem;\n  width: 100%;\n  border: 0;\n  background: transparent;\n  padding: 0;\n  font: inherit;\n  font-size: 0.82rem;\n  font-weight: 700;\n  color: var(--text-dark);\n  cursor: pointer;\n  text-align: left;\n}\n.wkTrayToggle {\n  margin-left: auto;\n  font-size: 0.74rem;\n  font-weight: 600;\n  color: var(--text-muted);\n  text-decoration: underline;\n}\n.wkTrayList {\n  display: flex;\n  flex-wrap: wrap;\n  gap: 0.45rem;\n  margin-top: 0.5rem;\n}\n.wkTrayList .wkCardWrap {\n  width: 190px;\n}\n.wkNav {\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  gap: 0.6rem;\n}\n.wkNavLabel {\n  font-size: 0.86rem;\n  font-weight: 700;\n}\n.wkHint {\n  margin: 0;\n  font-size: 0.76rem;\n  color: var(--text-muted);\n  text-align: center;\n}\n.wkGrid {\n  display: grid;\n  grid-auto-flow: column;\n  /* todos os dias numa linha só: viagem curta ocupa a largura toda,\n     viagem longa ganha barra de rolagem horizontal */\n  grid-auto-columns: minmax(200px, 1fr);\n  align-items: start;\n  gap: 0.6rem;\n  overflow-x: auto;\n  overflow-y: hidden;\n  padding-bottom: 0.6rem;\n  scroll-snap-type: x proximity;\n  -webkit-overflow-scrolling: touch;\n  scrollbar-width: thin;\n  scrollbar-color: var(--cat-schedule-border) transparent;\n}\n.wkGrid::-webkit-scrollbar {\n  height: 10px;\n}\n.wkGrid::-webkit-scrollbar-thumb {\n  background: var(--cat-schedule-border);\n  border-radius: 999px;\n}\n.wkGrid::-webkit-scrollbar-track {\n  background: var(--bg-sand-50);\n  border-radius: 999px;\n}\n.wkDay {\n  display: flex;\n  flex-direction: column;\n  gap: 0.4rem;\n  min-height: 220px;\n  padding: 0.55rem;\n  border-radius: 12px;\n  background: var(--bg-sand-50);\n  border: 1px solid var(--cat-schedule-border);\n  scroll-snap-align: start;\n  scroll-margin-top: 120px;\n  transition: background 0.15s ease, box-shadow 0.15s ease;\n}\n.wkOver {\n  background: var(--cat-schedule-bg);\n  box-shadow: 0 0 0 2px var(--cat-schedule-border) inset;\n}\n.wkDayHead {\n  display: flex;\n  align-items: baseline;\n  justify-content: space-between;\n  gap: 0.4rem;\n  padding-bottom: 0.3rem;\n  border-bottom: 1px solid var(--cat-schedule-border);\n  font-size: 0.86rem;\n}\n.wkDayHead span {\n  font-size: 0.72rem;\n  color: var(--text-muted);\n}\n.wkAnchor {\n  display: block;\n  padding: 0.25rem 0.45rem;\n  border-radius: 8px;\n  background: rgba(26, 24, 22, 0.06);\n  font-size: 0.72rem;\n  font-weight: 700;\n  color: var(--text-muted);\n}\n.wkList {\n  display: flex;\n  flex-direction: column;\n  gap: 0.4rem;\n  flex: 1;\n  min-height: 60px;\n}\n.wkDrop {\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  flex: 1;\n  min-height: 60px;\n  border-radius: 8px;\n  border: 1px dashed var(--cat-schedule-border);\n  font-size: 0.74rem;\n  color: var(--text-muted);\n  font-style: italic;\n}\n.wkCardWrap {\n  touch-action: manipulation;\n  cursor: grab;\n}\n.wkCardWrap:active {\n  cursor: grabbing;\n}\n.wkCard {\n  display: flex;\n  flex-direction: column;\n  gap: 0.2rem;\n  padding: 0.45rem 0.55rem;\n  border-radius: 10px;\n  border: 1.5px solid transparent;\n  font-size: 0.8rem;\n  line-height: 1.3;\n  user-select: none;\n}\n.wkCardCompact {\n  padding: 0.35rem 0.5rem;\n}\n.wkCardOverlay {\n  box-shadow: 0 10px 24px rgba(26, 24, 22, 0.22);\n  transform: rotate(-1.5deg);\n  cursor: grabbing;\n  max-width: 220px;\n}\n.wkCardTop {\n  display: flex;\n  align-items: center;\n  gap: 0.3rem;\n}\n.wkGrip {\n  opacity: 0.5;\n  flex-shrink: 0;\n}\n.wkTime {\n  font-size: 0.74rem;\n  font-weight: 800;\n}\n.wkActions {\n  display: inline-flex;\n  gap: 0.15rem;\n  margin-left: auto;\n}\n.wkActions button {\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  width: 22px;\n  height: 22px;\n  border: 0;\n  border-radius: 6px;\n  background: rgba(255, 255, 255, 0.55);\n  color: inherit;\n  cursor: pointer;\n}\n.wkActions button:hover {\n  background: #fff;\n}\n.wkTitle {\n  font-weight: 700;\n  word-break: break-word;\n}\n.wkArea {\n  font-size: 0.68rem;\n  font-weight: 700;\n  opacity: 0.85;\n}\n.wkEditor {\n  display: flex;\n  flex-direction: column;\n  gap: 0.35rem;\n  margin-top: 0.3rem;\n  padding: 0.45rem;\n  border-radius: 8px;\n  background: rgba(255, 255, 255, 0.7);\n  cursor: default;\n}\n.wkEditor label {\n  display: flex;\n  flex-direction: column;\n  gap: 0.1rem;\n  font-size: 0.7rem;\n  font-weight: 700;\n}\n@media (max-width: 640px) {\n  .wkGrid {\n    grid-auto-columns: 86%;\n    scroll-snap-type: x mandatory;\n  }\n  .wkTrayList .wkCardWrap {\n    width: 100%;\n  }\n}\n'

rel = "src/styles/Package.module.css"
t = read(rel)
if CSS.strip() in t:
    pass
elif CSS_OLD.strip() in t:
    # versão anterior da 2e (semana a semana): troca pela faixa com rolagem horizontal
    write(rel, t.replace(CSS_OLD.strip(), CSS.strip(), 1), "ALTERADO")
elif "Etapa 2e" not in t:
    write(rel, t.rstrip("\n") + "\n" + CSS, "ALTERADO")
else:
    print("ERRO: o CSS da Etapa 2e em %s foi mexido à mão. Me mande o arquivo para eu ajustar." % rel)
    sys.exit(1)

print("")
print("GarimpaTrip - Etapa 2e concluída")
print("-" * 50)
if LEGENDA:
    for acao, caminho in LEGENDA:
        print("  %-16s %s" % (acao, caminho))
else:
    print("  Nada a fazer: a Etapa 2e já estava aplicada.")
print("-" * 50)
print("Backups: arquivos com final .bak_etapa2e")
print("Banco de dados: nenhuma alteração.")
print("(O arquivo CalendarPreview.tsx da 2d deixou de ser usado; pode ficar, não atrapalha.)")
print("")
print("Teste: npx tsc --noEmit  (sem mensagens = tudo certo)  e depois  npm run dev")
