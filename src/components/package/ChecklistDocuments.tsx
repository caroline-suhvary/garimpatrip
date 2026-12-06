'use client';
// Etapa 3b (documentos): bloco "Documentos" no topo do Checklist.
// Só o nome e um checkbox "na bolsa". Viagem nacional: documentos internacionais ficam opacos.
import React, { useState } from 'react';
import { Plus, X } from 'lucide-react';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';
import { CUSTOM_DOC_KEY, DEFAULT_DOCUMENTS, docKeyOf, isDocHidden, isPacked } from '@/lib/documents';

interface Props {
  /** Só as linhas de documento desta viagem. */
  items: PackageItem[];
  domestic: boolean;
  onAdd: (payload: Partial<PackageItem>) => Promise<boolean>;
  onUpdate: (id: string, patch: Partial<PackageItem>) => Promise<boolean> | boolean | void;
  onDelete: (id: string) => void;
}

export function ChecklistDocuments({ items, domestic, onAdd, onUpdate, onDelete }: Props) {
  const [newDoc, setNewDoc] = useState('');
  const [saving, setSaving] = useState(false);

  const rowFor = (key: string) => items.find((i) => docKeyOf(i) === key);
  const metaOf = (i: PackageItem) => (i.meta_details ?? {}) as Record<string, unknown>;

  const defaults = DEFAULT_DOCUMENTS.map((d) => ({ ...d, row: rowFor(d.key) }));
  const visible = defaults.filter((d) => !(d.row && isDocHidden(d.row)));
  const hidden = defaults.filter((d) => d.row && isDocHidden(d.row));
  const custom = items.filter((i) => docKeyOf(i) === CUSTOM_DOC_KEY);

  const usable = [
    ...visible.filter((d) => !(domestic && d.internationalOnly)).map((d) => d.row),
    ...custom,
  ];
  const packedCount = usable.filter((r) => isPacked(r)).length;

  const toggle = async (key: string, label: string, row: PackageItem | undefined, checked: boolean) => {
    if (row) return onUpdate(row.id, { status: checked ? 'pago' : 'planejado' });
    setSaving(true);
    await onAdd({ title: label, status: checked ? 'pago' : 'planejado', meta_details: { kind: 'documento', doc_key: key } });
    setSaving(false);
  };

  const removeDefault = async (key: string, label: string, row: PackageItem | undefined) => {
    if (row) return onUpdate(row.id, { status: 'planejado', meta_details: { ...metaOf(row), hidden: true } });
    setSaving(true);
    await onAdd({ title: label, status: 'planejado', meta_details: { kind: 'documento', doc_key: key, hidden: true } });
    setSaving(false);
  };

  const restoreHidden = () => {
    for (const d of hidden) if (d.row) onUpdate(d.row.id, { meta_details: { ...metaOf(d.row), hidden: false } });
  };

  const addCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    const title = newDoc.trim().slice(0, 200);
    if (!title || saving) return;
    setSaving(true);
    const ok = await onAdd({ title, status: 'planejado', meta_details: { kind: 'documento', doc_key: CUSTOM_DOC_KEY } });
    setSaving(false);
    if (ok) setNewDoc('');
  };

  return (
    <div className={styles.docBlock}>
      <div className={styles.docHead}>
        <span className={styles.docTitle}>Documentos</span>
        <span className={styles.docCount}>{packedCount} de {usable.length} na bolsa</span>
      </div>
      <ul className={styles.docList}>
        {visible.map((d) => {
          const off = domestic && !!d.internationalOnly;
          return (
            <li key={d.key} className={`${styles.docRow} ${off ? styles.docRowOff : ''}`}>
              <label title={off ? 'Não é necessário em viagem nacional' : 'Marque quando o documento estiver na bolsa'}>
                <input
                  type="checkbox"
                  checked={!off && isPacked(d.row)}
                  disabled={off || saving}
                  onChange={(e) => toggle(d.key, d.label, d.row, e.target.checked)}
                />
                <span className={isPacked(d.row) && !off ? styles.docDone : ''}>{d.label}</span>
                {off && <small className={styles.docHint}>viagem nacional</small>}
              </label>
              <button type="button" className={styles.docRemove} onClick={() => removeDefault(d.key, d.label, d.row)} aria-label={`Tirar ${d.label} da lista`} title="Tirar da lista">
                <X size={13} />
              </button>
            </li>
          );
        })}
        {custom.map((row) => (
          <li key={row.id} className={styles.docRow}>
            <label title="Marque quando o documento estiver na bolsa">
              <input type="checkbox" checked={isPacked(row)} onChange={(e) => onUpdate(row.id, { status: e.target.checked ? 'pago' : 'planejado' })} />
              <span className={isPacked(row) ? styles.docDone : ''}>{row.title}</span>
            </label>
            <button type="button" className={styles.docRemove} onClick={() => onDelete(row.id)} aria-label={`Excluir ${row.title}`} title="Excluir">
              <X size={13} />
            </button>
          </li>
        ))}
      </ul>
      {hidden.length > 0 && (
        <button type="button" className={styles.linkButton} onClick={restoreHidden}>
          Mostrar removidos ({hidden.length})
        </button>
      )}
      <form className={styles.addForm} onSubmit={addCustom}>
        <input
          className="gt-input"
          placeholder="Outro documento (ex.: autorização de viagem para menor)"
          value={newDoc}
          maxLength={200}
          onChange={(e) => setNewDoc(e.target.value)}
        />
        <button type="submit" className="gt-btn gt-btn-dark gt-btn-sm" aria-label="Adicionar documento" disabled={saving}>
          <Plus size={14} />
        </button>
      </form>
      <span className={styles.docTitle}>Tarefas</span>
    </div>
  );
}
