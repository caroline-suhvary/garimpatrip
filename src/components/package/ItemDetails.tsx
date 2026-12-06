'use client';
// Etapa 2b: detalhes de um item de Passeios, Deslocamento local, Alimentação ou
// Dicas & Guias: tipo (só deslocamento), endereço, destino, link, observação e
// o aviso se o item pode ou não ir ao calendário (precisa de endereço).
import React, { useEffect, useState } from 'react';
import { CalendarCheck, CalendarX, ChevronDown, ChevronUp } from 'lucide-react';
import { LocationAutocomplete } from '@/components/package/LocationAutocomplete';
import { TRANSPORT_KINDS, calendarBlocker, destOf, kindOf, kindOption, normalizeUrl, type TransportKind } from '@/lib/itemKinds';
import type { PackageItem } from '@/types';
import styles from '@/styles/Package.module.css';

interface Props {
  item: PackageItem;
  onUpdate: (id: string, patch: Partial<PackageItem>) => Promise<boolean> | boolean | void;
}

export function ItemDetails({ item, onUpdate }: Props) {
  const isTransport = item.category_id === 4;
  const kind = isTransport ? kindOf(item) ?? 'outro' : null;
  const opt = kindOption(kind);
  const addressLabel = isTransport ? opt?.addressLabel ?? null : 'Endereço';
  const destLabel = isTransport ? opt?.destLabel : undefined;
  const dest = destOf(item);

  const [url, setUrl] = useState(item.external_url ?? '');
  const [notes, setNotes] = useState(item.notes ?? '');
  const [open, setOpen] = useState(Boolean(item.external_url || item.notes));
  useEffect(() => { setUrl(item.external_url ?? ''); }, [item.external_url]);
  useEffect(() => { setNotes(item.notes ?? ''); }, [item.notes]);

  const meta = (item.meta_details || {}) as Record<string, unknown>;
  const saveMeta = (patch: Record<string, unknown>) => onUpdate(item.id, { meta_details: { ...meta, ...patch } });

  const changeKind = (k: TransportKind) => {
    const next = kindOption(k);
    const patch: Partial<PackageItem> = { meta_details: { ...meta, kind: k, ...(next?.destLabel ? {} : { dest_address: null, dest_lat: null, dest_lon: null }) } };
    if (!next?.addressLabel) Object.assign(patch, { address: null, latitude: null, longitude: null, place_id: null });
    onUpdate(item.id, patch);
  };

  const blocker = calendarBlocker(item);

  return (
    <div className={styles.details}>
      {isTransport && (
        <select className={`gt-input ${styles.kindSelect}`} value={kind ?? 'outro'} onChange={(e) => changeKind(e.target.value as TransportKind)} aria-label="Tipo de deslocamento">
          {TRANSPORT_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}
        </select>
      )}
      {addressLabel && (
        <div className={styles.itemLocation}>
          <LocationAutocomplete
            value={item.address}
            placeholder={addressLabel}
            onSelect={(place) => onUpdate(item.id, place)}
            onClear={() => onUpdate(item.id, { address: null, latitude: null, longitude: null, place_id: null })}
          />
        </div>
      )}
      {destLabel && (
        <div className={styles.itemLocation}>
          <LocationAutocomplete
            value={dest?.address}
            placeholder={destLabel}
            onSelect={(p) => saveMeta({ dest_address: p.address, dest_lat: p.latitude, dest_lon: p.longitude })}
            onClear={() => saveMeta({ dest_address: null, dest_lat: null, dest_lon: null })}
          />
        </div>
      )}

      <button type="button" className={styles.moreToggle} onClick={() => setOpen((o) => !o)}>
        {open ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        {open ? 'Esconder link e observação' : 'Link e observação'}
      </button>
      {open && (
        <>
          <input
            className="gt-input"
            placeholder="Link (site do lugar ou onde você encontrou)"
            value={url}
            inputMode="url"
            onChange={(e) => setUrl(e.target.value)}
            onBlur={() => { const v = normalizeUrl(url); if (v !== (item.external_url ?? null)) onUpdate(item.id, { external_url: v }); }}
            aria-label="Link"
          />
          <textarea
            className={`gt-input ${styles.notesInput}`}
            placeholder="Observação (horário de funcionamento, dica, reserva…)"
            value={notes}
            rows={2}
            onChange={(e) => setNotes(e.target.value)}
            onBlur={() => { const v = notes.trim() || null; if (v !== (item.notes ?? null)) onUpdate(item.id, { notes: v }); }}
            aria-label="Observação"
          />
        </>
      )}

      <p className={blocker ? styles.calHintOff : styles.calHintOn}>
        {blocker ? <CalendarX size={13} /> : <CalendarCheck size={13} />}
        {blocker ?? 'Tem endereço: pode ir ao calendário (o botão chega em breve).'}
      </p>
    </div>
  );
}
