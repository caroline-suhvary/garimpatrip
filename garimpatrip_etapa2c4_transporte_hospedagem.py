#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2c4: ajustes vistos no roteiro de Belo Horizonte (Python 3.9+)

O que faz:
  1. Voo guardado do Descobrir: Ida e Volta mostram o aeroporto real do destino
     (ex.: "BHZ" vira "Aeroporto Internacional de Confins (CNF)") e ganham ponto no mapa.
     A Volta deixa de mostrar "Aeroporto de origem (GRU)".
  2. Transporte Principal sempre em ordem: Ida, depois Volta, depois outros trechos.
  3. Volta de passagem ida e volta mostra "Valor incluído na passagem de Ida" em vez de parecer R$ 0 esquecido.
  4. Hospedagem guardada do Descobrir já vem com check-in = chegada ao destino e
     check-out = partida do destino (só quando Ida e Volta existem e ainda não há outra hospedagem com datas).
  5. Câmbio & Dinheiro: em viagem nacional, as cotações ficam recolhidas com um botão "Ver cotações".

Sem SQL. Idempotente (pode rodar de novo). Backups: <arquivo>.bak_etapa2c4

Uso (na raiz do projeto, onde fica o package.json):
    python garimpatrip_etapa2c4_transporte_hospedagem.py
"""
import os
import shutil
import sys

ROOT = os.getcwd()
LEGENDA = []  # (acao, caminho)


def p(rel):
    return os.path.join(ROOT, *rel.split("/"))


def read(rel):
    with open(p(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, text, acao):
    path = p(rel)
    if os.path.exists(path):
        bak = path + ".bak_etapa2c4"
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


if not os.path.exists(p("package.json")) or not os.path.exists(p("src/components/package/PackageClient.tsx")):
    print("ERRO: rode este script na raiz do projeto GarimpaTrip (onde fica o package.json).")
    sys.exit(1)

# ---------------------------------------------------------------------------
# 1) src/lib/airports.ts  (CRIADO)
# ---------------------------------------------------------------------------
AIRPORTS = r'''// Etapa 2c4: aeroportos principais com nome em português e ponto no mapa.
// Coordenadas: base pública OurAirports. Códigos de cidade (SAO, RIO, BHZ...)
// apontam para o aeroporto principal da cidade.
export interface AirportInfo {
  code: string;
  name: string;
  lat: number;
  lon: number;
}

const A = (code: string, name: string, lat: number, lon: number): AirportInfo => ({ code, name, lat, lon });

export const AIRPORTS: Record<string, AirportInfo> = {
  GRU: A("GRU", "Aeroporto Internacional de Guarulhos (GRU)", -23.4313, -46.47),
  CGH: A("CGH", "Aeroporto de Congonhas (CGH)", -23.6277, -46.6546),
  VCP: A("VCP", "Aeroporto Internacional de Viracopos (VCP)", -23.0074, -47.1345),
  GIG: A("GIG", "Aeroporto Internacional do Galeão (GIG)", -22.81, -43.2506),
  SDU: A("SDU", "Aeroporto Santos Dumont (SDU)", -22.9104, -43.1628),
  CNF: A("CNF", "Aeroporto Internacional de Confins (CNF)", -19.6357, -43.9669),
  PLU: A("PLU", "Aeroporto da Pampulha (PLU)", -19.8507, -43.9503),
  JJD: A("JJD", "Aeroporto de Jericoacoara (JJD)", -2.9064, -40.3573),
  FEN: A("FEN", "Aeroporto de Fernando de Noronha (FEN)", -3.8545, -32.423),
  SSA: A("SSA", "Aeroporto Internacional de Salvador (SSA)", -12.9086, -38.3225),
  REC: A("REC", "Aeroporto Internacional do Recife (REC)", -8.1275, -34.923),
  FOR: A("FOR", "Aeroporto Internacional de Fortaleza (FOR)", -3.7758, -38.5322),
  FLN: A("FLN", "Aeroporto Internacional de Florianópolis (FLN)", -27.6703, -48.5525),
  IGU: A("IGU", "Aeroporto Internacional de Foz do Iguaçu (IGU)", -25.5942, -54.4894),
  BSB: A("BSB", "Aeroporto Internacional de Brasília (BSB)", -15.8692, -47.9208),
  POA: A("POA", "Aeroporto Internacional Salgado Filho (POA)", -29.994, -51.1675),
  CWB: A("CWB", "Aeroporto Internacional Afonso Pena (CWB)", -25.5285, -49.1758),
  NAT: A("NAT", "Aeroporto Internacional de Natal (NAT)", -5.7698, -35.3666),
  MCZ: A("MCZ", "Aeroporto Internacional Zumbi dos Palmares (MCZ)", -9.5126, -35.7918),
  JPA: A("JPA", "Aeroporto Internacional Castro Pinto (JPA)", -7.1487, -34.9506),
  MAO: A("MAO", "Aeroporto Internacional Eduardo Gomes (MAO)", -3.0386, -60.0497),
  BEL: A("BEL", "Aeroporto Internacional de Belém (BEL)", -1.3793, -48.4762),
  GYN: A("GYN", "Aeroporto Santa Genoveva (GYN)", -16.632, -49.2207),
  VIX: A("VIX", "Aeroporto de Vitória (VIX)", -20.258, -40.285),
  BPS: A("BPS", "Aeroporto de Porto Seguro (BPS)", -16.4384, -39.0806),
  CGR: A("CGR", "Aeroporto Internacional de Campo Grande (CGR)", -20.47, -54.674),
  CGB: A("CGB", "Aeroporto Internacional Marechal Rondon (CGB)", -15.6529, -56.1167),
  PMW: A("PMW", "Aeroporto de Palmas (PMW)", -10.2915, -48.357),
  SLZ: A("SLZ", "Aeroporto Internacional de São Luís (SLZ)", -2.5864, -44.235),
  PNZ: A("PNZ", "Aeroporto de Petrolina (PNZ)", -9.3624, -40.5691),
  EZE: A("EZE", "Aeroporto Internacional de Ezeiza (EZE)", -34.8222, -58.5358),
  AEP: A("AEP", "Aeroparque Jorge Newbery (AEP)", -34.5594, -58.4155),
  SCL: A("SCL", "Aeroporto Internacional de Santiago (SCL)", -33.3903, -70.7947),
  LIS: A("LIS", "Aeroporto de Lisboa (LIS)", 38.7813, -9.1359),
  MAD: A("MAD", "Aeroporto de Madri-Barajas (MAD)", 40.4934, -3.5722),
  CDG: A("CDG", "Aeroporto Charles de Gaulle (CDG)", 49.009, 2.5541),
  LHR: A("LHR", "Aeroporto de Heathrow (LHR)", 51.4707, -0.4599),
  JFK: A("JFK", "Aeroporto JFK (JFK)", 40.6394, -73.7793),
  MIA: A("MIA", "Aeroporto Internacional de Miami (MIA)", 25.796, -80.2898),
  MCO: A("MCO", "Aeroporto Internacional de Orlando (MCO)", 28.4294, -81.309),
  FCO: A("FCO", "Aeroporto de Roma-Fiumicino (FCO)", 41.8045, 12.252),
  SJO: A("SJO", "Aeroporto Internacional Juan Santamaría (SJO)", 9.9939, -84.2088),
};

/** Código de cidade -> aeroporto principal */
const CITY_MAIN: Record<string, string> = {
  SAO: "GRU", RIO: "GIG", BHZ: "CNF", BUE: "EZE", PAR: "CDG",
  LON: "LHR", NYC: "JFK", ORL: "MCO", ROM: "FCO",
};

/**
 * Aeroporto do destino. Usa o aeroporto exato da cotação quando vier
 * (ex.: "PLU") e, se não, o principal da cidade (ex.: "BHZ" -> Confins).
 */
export function airportFor(exact?: string | null, cityCode?: string | null): AirportInfo | null {
  const e = (exact || "").toUpperCase();
  if (e && AIRPORTS[e]) return AIRPORTS[e];
  const c = (cityCode || "").toUpperCase();
  if (!c) return null;
  return AIRPORTS[CITY_MAIN[c] || c] || null;
}
'''
if not os.path.exists(p("src/lib/airports.ts")) or "Etapa 2c4" not in read("src/lib/airports.ts"):
    write("src/lib/airports.ts", AIRPORTS, "CRIADO")

# ---------------------------------------------------------------------------
# 2) src/lib/tripScope.ts  (CRIADO)
# ---------------------------------------------------------------------------
SCOPE = r'''// Etapa 2c4: a viagem é nacional (Brasil)? Usado para recolher o Câmbio.
import { WORLD_DESTINATIONS_CATALOG } from "@/lib/destinationsCatalog";
import type { Trip } from "@/types";

const norm = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();

/** true = destino no Brasil; false = exterior ou não reconhecido (mostra o câmbio). */
export function isDomesticTrip(trip?: Pick<Trip, "destination_city" | "destination_iata"> | null): boolean {
  if (!trip) return false;
  const city = norm(String(trip.destination_city || "").split(",")[0]);
  const code = String(trip.destination_iata || "").toUpperCase();
  for (const group of WORLD_DESTINATIONS_CATALOG) {
    for (const c of group.cities) {
      const sameCity = city && norm(c.name) === city;
      const sameCode = !city && code && c.code === code;
      if (sameCity || sameCode) return /brasil\s*$/i.test(c.subtitle || "");
    }
  }
  return false;
}
'''
if not os.path.exists(p("src/lib/tripScope.ts")) or "Etapa 2c4" not in read("src/lib/tripScope.ts"):
    write("src/lib/tripScope.ts", SCOPE, "CRIADO")

# ---------------------------------------------------------------------------
# 3) DiscoverClient.tsx  (ALTERADO)
# ---------------------------------------------------------------------------
rel = "src/components/discover/DiscoverClient.tsx"
t = read(rel)
orig = t

t = replace_once(
    t,
    'import { promptTripDates } from "@/lib/tripDates";',
    'import { promptTripDates } from "@/lib/tripDates";\nimport { airportFor } from "@/lib/airports"; // Etapa 2c4',
    rel, "import airportFor",
)

t = replace_once(
    t,
    '''    const returnAt = toLocalDateTime(raw.return_at);

    try {''',
    '''    const returnAt = toLocalDateTime(raw.return_at);
    // Etapa 2c4: Ida (chegada) e Volta (saída) acontecem no aeroporto do destino
    const destAirport = airportFor(raw.destination_airport, dest);
    const airportFields = destAirport
      ? { address: destAirport.name, latitude: destAirport.lat, longitude: destAirport.lon }
      : { address: dest ? `Aeroporto de ${cleanDest} (${dest})` : null, latitude: null, longitude: null };

    try {''',
    rel, "aeroporto do destino",
)

t = replace_once(
    t,
    '''          notes: `Ida • ${item.description || ""}`.slice(0, 500),
          address: dest ? `Aeroporto de ${cleanDest} (${dest})` : null,''',
    '''          notes: `Ida • ${item.description || ""}`.slice(0, 500),
          ...airportFields, // Etapa 2c4''',
    rel, "endereço da Ida",
)

t = replace_once(
    t,
    '''          notes: "Volta • Valor incluído no item de Ida (passagem ida e volta).",
          address: origin ? `Aeroporto de origem (${origin})` : null,''',
    '''          notes: "Volta • Valor incluído no item de Ida (passagem ida e volta).",
          ...airportFields, // Etapa 2c4: a Volta sai do aeroporto do destino''',
    rel, "endereço da Volta",
)

t = replace_once(
    t,
    '''    if (raw.place_id || raw.xid) {
      placeId = String(raw.place_id || raw.xid).slice(0, 150);
    }
''',
    '''    if (raw.place_id || raw.xid) {
      placeId = String(raw.place_id || raw.xid).slice(0, 150);
    }

    // Etapa 2c4: hospedagem já vem com check-in/check-out = chegada/partida do destino
    let hotelDates: { start_at: string; end_at: string } | null = null;
    if (catInfo.id === 2) {
      try {
        const { data: rows } = await supabase
          .from("package_items")
          .select("category_id, trip_leg, start_at, end_at")
          .eq("trip_id", selectedId)
          .in("category_id", [1, 2]);
        const ida = (rows || []).find((r: any) => r.category_id === 1 && r.trip_leg === "ida");
        const volta = (rows || []).find((r: any) => r.category_id === 1 && r.trip_leg === "volta");
        const otherHotel = (rows || []).some((r: any) => r.category_id === 2 && (r.start_at || r.end_at));
        const arr = String(ida?.end_at || ida?.start_at || "").slice(0, 10);
        const dep = String(volta?.start_at || "").slice(0, 10);
        if (!otherHotel && arr && dep && dep > arr) {
          hotelDates = { start_at: `${arr}T00:00:00`, end_at: `${dep}T00:00:00` };
        }
      } catch {}
    }
''',
    rel, "datas da hospedagem",
)

t = replace_once(
    t,
    '''        place_id: placeId,
        meta_details: {
          ...(transportKind ? { kind: transportKind } : {}), // Etapa 2c3''',
    '''        place_id: placeId,
        ...(hotelDates || {}), // Etapa 2c4
        meta_details: {
          ...(transportKind ? { kind: transportKind } : {}), // Etapa 2c3''',
    rel, "insert com datas",
)

t = replace_once(
    t,
    '''      setSavedUrls((prev) => new Set(prev).add(itemKey));

      setMessage({''',
    '''      setSavedUrls((prev) => new Set(prev).add(itemKey));
      if (hotelDates) {
        const br = (v: string) => `${v.slice(8, 10)}/${v.slice(5, 7)}`;
        toast.info("Check-in e check-out preenchidos.", {
          duration: 8000,
          description: `${br(hotelDates.start_at)} a ${br(hotelDates.end_at)}, do dia da chegada ao dia da partida do destino. Ajuste no Meu Pacote se for ficar em mais de um lugar.`,
        });
      }

      setMessage({''',
    rel, "toast das datas",
)

if t != orig:
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
# 4) PackageClient.tsx  (ALTERADO)
# ---------------------------------------------------------------------------
rel = "src/components/package/PackageClient.tsx"
t = read(rel)
orig = t

t = replace_once(
    t,
    'import type { PackageItem, ScheduleItem } from "@/types";',
    'import { isDomesticTrip } from "@/lib/tripScope"; // Etapa 2c4\nimport type { PackageItem, ScheduleItem } from "@/types";',
    rel, "import isDomesticTrip",
)

t = replace_once(
    t,
    '''  const [drafts, setDrafts] = useState<''',
    '''  const [showRates, setShowRates] = useState(false); // Etapa 2c4
  const [drafts, setDrafts] = useState<''',
    rel, "estado showRates",
)

t = replace_once(
    t,
    '''  const missingNights = nightsWithoutLodging(items);
''',
    '''  const missingNights = nightsWithoutLodging(items);
  // Etapa 2c4: Transporte sempre Ida -> Volta -> outros (por data de saída)
  const legOrder = (i: PackageItem) => (i.trip_leg === "ida" ? 0 : i.trip_leg === "volta" ? 1 : 2);
  const byLegAndDate = (a: PackageItem, b: PackageItem) =>
    legOrder(a) - legOrder(b) || String(a.start_at || "9999").localeCompare(String(b.start_at || "9999"));
  const domestic = isDomesticTrip(selectedTrip);
''',
    rel, "ordem do transporte",
)

t = replace_once(
    t,
    '''                const areaItems = items.filter((i) => i.category_id === cat.id);''',
    '''                const areaItems = items.filter((i) => i.category_id === cat.id);
                if (cat.id === 1) areaItems.sort(byLegAndDate); // Etapa 2c4''',
    rel, "aplicar ordem",
)

t = replace_once(
    t,
    '''                    {cat.id === 7 && <CurrencyRates />}''',
    '''                    {/* Etapa 2c4: viagem nacional -> câmbio recolhido */}
                    {cat.id === 7 && (!domestic || showRates) && <CurrencyRates />}
                    {cat.id === 7 && domestic && (
                      <p className={styles.domesticNote}>
                        Viagem nacional: não precisa de câmbio.{" "}
                        <button type="button" className={styles.linkButton} onClick={() => setShowRates((v) => !v)}>
                          {showRates ? "Esconder cotações" : "Ver cotações"}
                        </button>
                      </p>
                    )}''',
    rel, "câmbio nacional",
)

if t != orig:
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
# 5) PackageItemRow.tsx  (ALTERADO)
# ---------------------------------------------------------------------------
rel = "src/components/package/PackageItemRow.tsx"
t = read(rel)
orig = t

t = replace_once(
    t,
    '''      <div className={styles.itemControls}>
        <select''',
    '''      {/* Etapa 2c4: Volta de passagem ida e volta */}
      {isTransport && item.trip_leg === 'volta' && !Number(item.estimated_cost) &&
        String(item.notes || '').includes('incluído no item de Ida') && (
        <p className={styles.includedHint}>Valor incluído na passagem de Ida.</p>
      )}

      <div className={styles.itemControls}>
        <select''',
    rel, "aviso da volta",
)

if t != orig:
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
# 6) Package.module.css  (ALTERADO)
# ---------------------------------------------------------------------------
rel = "src/styles/Package.module.css"
t = read(rel)
if "Etapa 2c4" not in t:
    t = t.rstrip("\n") + '''

/* Etapa 2c4 */
.includedHint {
  margin: 0;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
  font-style: italic;
}
.domesticNote {
  margin: 0;
  padding: 0.7rem 0.9rem;
  border-radius: 10px;
  background: var(--bg-sand-50);
  color: var(--text-muted);
  font-size: 0.85rem;
}
.linkButton {
  border: 0;
  background: transparent;
  padding: 0;
  color: var(--brand-dark);
  font-weight: 700;
  font-size: inherit;
  text-decoration: underline;
  cursor: pointer;
}
'''
    write(rel, t, "ALTERADO")

# ---------------------------------------------------------------------------
print("")
print("GarimpaTrip - Etapa 2c4 concluída")
print("-" * 50)
if LEGENDA:
    for acao, caminho in LEGENDA:
        print("  %-16s %s" % (acao, caminho))
else:
    print("  Nada a fazer: a Etapa 2c4 já estava aplicada.")
print("-" * 50)
print("Backups: arquivos com final .bak_etapa2c4")
print("Banco de dados: nenhuma alteração.")
print("")
print("Teste: npx tsc --noEmit  (sem mensagens = tudo certo)  e depois  npm run dev")
