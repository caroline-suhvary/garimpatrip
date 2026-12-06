// Etapa 2c4: aeroportos principais com nome em português e ponto no mapa.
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
