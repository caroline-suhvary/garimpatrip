# -*- coding: utf-8 -*-
"""
GarimpaTrip - Etapa 2c: página Descobrir (raio maior, "Mostrar mais", "Onde comer"
e endereço/coordenadas ao guardar).
Compatível com Python 3.9+. Rode na pasta raiz do projeto, DEPOIS da Etapa 2b:

    python garimpatrip_etapa2c_descobrir.py

O que faz (sem alteração no banco):
  1. Passeios & Atrações: raio de busca passa de 12 km para 30 km para todos os
     destinos, com natureza (praias, ilhas, cachoeiras, mirantes) misturada com
     cultura, os mais populares primeiro. Tipos aparecem em português.
  2. Mostra 15 resultados e um botão "Mostrar mais resultados" que abre de 10 em 10
     (sem nova consulta à API: os resultados já vêm juntos numa só chamada).
  3. Nova seção e aba "Onde comer" (restaurantes e cafés, Geoapify), com
     "Mostrar mais" e links para TripAdvisor e Google Maps. Guarda na área
     Alimentação & Gastos.
  4. Ao guardar um passeio, restaurante ou hospedagem, o item vai com endereço e
     coordenadas (necessários para o calendário). A OpenTripMap não traz endereço:
     ele é buscado pelo ponto do mapa (nova rota /api/geo/reverse, 1 consulta
     Geoapify por item guardado, registrada na telemetria).
  5. A mensagem de erro da OpenTripMap passa a separar limite de consultas (429),
     chave inválida (401/403) e falha geral.
  6. Corrige o selo "Guardado" dos passeios, que sumia ao recarregar a página.

Cria backup .bak_etapa2c e pode ser rodado de novo sem duplicar nada.
"""
import io
import os
import shutil
import sys

ROOT = os.getcwd()
SUFFIX = ".bak_etapa2c"
MARK = "Etapa 2c"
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


def fail(msg):
    print("ERRO: " + msg)
    print("Nada foi alterado neste arquivo. Confira se a Etapa 2b foi aplicada.")
    sys.exit(1)


def apply(rel, steps):
    """steps: lista de ("replace", old, new) ou ("between", start, end, new).
    "between" troca o trecho que começa em start e termina logo antes de end."""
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
    for step in steps:
        if step[0] == "replace":
            o = fix_nl(step[1], nl)
            if o not in new:
                fail("trecho esperado não encontrado em " + rel + ":\n" + step[1][:200])
            new = new.replace(o, fix_nl(step[2], nl), 1)
        else:
            s = fix_nl(step[1], nl)
            e = fix_nl(step[2], nl)
            i = new.find(s)
            j = new.find(e, i + 1) if i >= 0 else -1
            if i < 0 or j < 0:
                fail("bloco esperado não encontrado em " + rel + ":\n" + step[1][:200])
            new = new[:i] + fix_nl(step[3], nl) + new[j:]
    backup(p)
    write(p, new)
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


# =============================================================================
# 1. src/lib/providers.ts
# =============================================================================
NEW_TOURS = r'''// Etapa 2c: raio maior para todos os destinos, natureza (praias, ilhas,
// cachoeiras, mirantes) misturada com cultura, coordenadas no resultado e uma
// lista maior para o botão "Mostrar mais" (tudo numa única consulta à API).
const TOURS_RADIUS_M = 30000;
const TOURS_MAX_RESULTS = 60;

const OTM_KIND_PT: Record<string, string> = {
  beaches: "praia",
  islands: "ilha",
  waterfalls: "cachoeira",
  view_points: "mirante",
  nature_reserves: "reserva natural",
  national_parks: "parque nacional",
  geological_formations: "formação natural",
  mountain_peaks: "pico / montanha",
  caves: "caverna",
  gardens_and_parks: "parque / jardim",
  natural: "natureza",
  museums: "museu",
  theatres_and_entertainments: "teatro / entretenimento",
  churches: "igreja",
  cathedrals: "catedral",
  monasteries: "mosteiro",
  religion: "religioso",
  fortifications: "fortaleza",
  lighthouses: "farol",
  palaces: "palácio",
  castles: "castelo",
  monuments_and_memorials: "monumento",
  historic_architecture: "arquitetura histórica",
  architecture: "arquitetura",
  bridges: "ponte",
  archaeology: "arqueologia",
  historic: "histórico",
  cultural: "cultural",
  urban_environment: "cidade",
  zoos: "zoológico",
  aquariums: "aquário",
  amusements: "diversão",
};

const NATURE_KINDS = [
  "natural",
  "beaches",
  "islands",
  "waterfalls",
  "view_points",
  "nature_reserves",
  "national_parks",
  "geological_formations",
  "mountain_peaks",
  "caves",
  "gardens_and_parks",
  "water",
];

function otmKindsPt(kinds: string): string {
  const labels: string[] = [];
  for (const k of kinds.split(",")) {
    const t = OTM_KIND_PT[k.trim()];
    if (t && !labels.includes(t)) labels.push(t);
    if (labels.length >= 3) break;
  }
  return labels.length ? labels.join(", ") : "ponto turístico";
}

interface OtmPlace {
  xid: string;
  name: string;
  kinds: string;
  dist: number;
  rate: number;
  point?: { lon: number; lat: number };
}

export async function searchTours(
  destination: string,
): Promise<SearchResponse> {
  const clean = cleanCity(destination);
  const key = process.env.OPENTRIPMAP_API_KEY;

  // URLs públicas dos agregadores de passeios com o destino preenchido
  const aggregatorsUrls = {
    getyourguide: `https://www.getyourguide.com.br/s/?q=${encodeURIComponent(clean)}`,
    civitatis: `https://www.civitatis.com/br/busca?q=${encodeURIComponent(clean)}`,
    tripadvisor: `https://www.tripadvisor.com.br/Search?q=${encodeURIComponent("passeios em " + clean)}`,
    viator: `https://www.viator.com/searchResults/all?text=${encodeURIComponent(clean)}`,
  };

  if (!key) {
    return {
      results: [],
      notice:
        "Configure OPENTRIPMAP_API_KEY no .env.local para carregar atrações.",
      fallbackUrls: aggregatorsUrls,
    };
  }

  const t0 = Date.now();
  try {
    // Usar idioma 'en' pois 'pt' causa HTTP 400 na OpenTripMap
    const geo = await getJson<{ lat?: number; lon?: number; status?: string }>(
      `https://api.opentripmap.com/0.1/en/places/geoname?name=${encodeURIComponent(clean)}&apikey=${key}`,
    );

    if (geo.lat === undefined || geo.lon === undefined) {
      return {
        results: [],
        notice: `Não encontramos "${clean}" na OpenTripMap. Explore nos agregadores abaixo:`,
        fallbackUrls: aggregatorsUrls,
      };
    }

    const places = await getJson<OtmPlace[]>(
      `https://api.opentripmap.com/0.1/en/places/radius?radius=${TOURS_RADIUS_M}&lon=${geo.lon}&lat=${geo.lat}&kinds=interesting_places&rate=2&format=json&limit=300&apikey=${key}`,
    );

    // Sem nomes repetidos; mais populares primeiro e, no empate, os mais perto.
    const seen = new Set<string>();
    const unique = (Array.isArray(places) ? places : []).filter((p) => {
      const n = (p.name || "").trim().toLowerCase();
      if (n.length < 2 || seen.has(n)) return false;
      seen.add(n);
      return true;
    });
    unique.sort((a, b) => (b.rate || 0) - (a.rate || 0) || a.dist - b.dist);

    // Intercala cultura e natureza para a praia não sumir atrás das igrejas.
    const isNature = (p: OtmPlace) =>
      p.kinds.split(",").some((k) => NATURE_KINDS.includes(k.trim()));
    const nature = unique.filter(isNature);
    const others = unique.filter((p) => !isNature(p));
    const mixed: OtmPlace[] = [];
    while (
      mixed.length < TOURS_MAX_RESULTS &&
      (nature.length > 0 || others.length > 0)
    ) {
      const a = others.shift();
      if (a) mixed.push(a);
      const b = nature.shift();
      if (b && mixed.length < TOURS_MAX_RESULTS) mixed.push(b);
    }

    const results = mixed.map<SearchResult>((p) => {
      const placeName = p.name.trim();
      const gygSearchUrl = `https://www.getyourguide.com.br/s/?q=${encodeURIComponent(`${placeName} ${clean}`)}`;
      const mapUrl = p.point
        ? `https://www.google.com/maps/search/?api=1&query=${p.point.lat},${p.point.lon}`
        : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${placeName} ${clean}`)}`;

      return {
        id: `otm-${p.xid}`,
        category: "tour",
        source_type: "api_partner",
        source: "OpenTripMap",
        title: placeName,
        description: `${otmKindsPt(p.kinds)} • ${(p.dist / 1000).toFixed(1)} km do centro`,
        price: null,
        currency: "BRL",
        url: gygSearchUrl,
        raw: {
          xid: p.xid,
          kinds: p.kinds,
          rate: p.rate,
          lat: p.point?.lat ?? null,
          lon: p.point?.lon ?? null,
          map_url: mapUrl,
          ticket_search_url: gygSearchUrl,
        },
      };
    });

    logApiTelemetry("opentripmap", "tours", "success", clean, Date.now() - t0, {
      count: results.length,
      radius_m: TOURS_RADIUS_M,
    });
    return {
      results,
      notice:
        results.length === 0
          ? `Nenhuma atração mapeada num raio de ${TOURS_RADIUS_M / 1000} km de ${clean}. Explore nos agregadores acima.`
          : undefined,
      fallbackUrls: aggregatorsUrls,
    };
  } catch (err: any) {
    const msg = String(err?.message || "");
    logApiTelemetry("opentripmap", "tours", "error", clean, Date.now() - t0, {
      error: msg,
    });
    let notice =
      "Não foi possível consultar a OpenTripMap agora. Explore passeios nos agregadores parceiros acima.";
    if (msg.includes("HTTP 429"))
      notice =
        "A OpenTripMap atingiu o limite de consultas por agora. Tente de novo mais tarde ou explore os agregadores acima.";
    else if (msg.includes("HTTP 401") || msg.includes("HTTP 403"))
      notice =
        "A OpenTripMap recusou a chave de acesso (confira OPENTRIPMAP_API_KEY). Explore os agregadores acima.";
    return { results: [], notice, fallbackUrls: aggregatorsUrls };
  }
}

// -----------------------------------------------------------------------------
// Etapa 2c: ONDE COMER (Geoapify Places: restaurantes e cafés)
// -----------------------------------------------------------------------------
export async function searchFood(
  destination: string,
): Promise<SearchResponse> {
  const clean = cleanCity(destination);
  const resp = await geoapifyPlaces(
    clean,
    "catering.restaurant,catering.cafe",
    "food",
    "Restaurante",
    { radius: 10000, limit: 45 },
  );
  resp.fallbackUrls = {
    tripadvisor: `https://www.tripadvisor.com.br/Search?q=${encodeURIComponent("restaurantes " + clean)}`,
    googleMaps: `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent("restaurantes em " + clean)}`,
  };
  return resp;
}

'''

PROVIDERS = [
    ("replace",
     """async function logApiTelemetry(""",
     """// Etapa 2c: exportada para a rota /api/geo/reverse registrar o uso da Geoapify
export async function logApiTelemetry("""),
    ("replace",
     """  category: SearchResult["category"],
  label: string,
): Promise<SearchResponse> {
  const key = process.env.GEOAPIFY_API_KEY;""",
     """  category: SearchResult["category"],
  label: string,
  opts: { radius?: number; limit?: number } = {},
): Promise<SearchResponse> {
  const key = process.env.GEOAPIFY_API_KEY;"""),
    ("replace",
     """filter=circle:${point.lon},${point.lat},8000&bias=proximity:${point.lon},${point.lat}&limit=12&""",
     """filter=circle:${point.lon},${point.lat},${opts.radius ?? 8000}&bias=proximity:${point.lon},${point.lat}&limit=${opts.limit ?? 12}&"""),
    ("replace",
     """            place_id: p.place_id,
            lat: p.lat,
            lon: p.lon,""",
     """            place_id: p.place_id,
            address: p.formatted || null,
            lat: p.lat,
            lon: p.lon,"""),
    ("between",
     """export async function searchTours(""",
     """// -----------------------------------------------------------------------------
// TRANSPORTES & ROTAS TERRESTRES""",
     NEW_TOURS),
]

# =============================================================================
# 2. Rotas da API
# =============================================================================
SEARCH_ROUTE = [
    ("replace",
     """  searchTours,
  searchTransport,""",
     """  searchTours,
  searchFood, // Etapa 2c
  searchTransport,"""),
    ("replace",
     """  const [flightsRes, hotelsRes, toursRes, transportRes, webRes] = await Promise.allSettled([
    searchFlights(origin, destination, month || undefined),
    searchHotels(destination),
    searchTours(destination),""",
     """  const [flightsRes, hotelsRes, toursRes, transportRes, webRes, foodRes] = await Promise.allSettled([
    searchFlights(origin, destination, month || undefined),
    searchHotels(destination),
    searchTours(destination),"""),
    ("replace",
     """    searchWeb(destination),
  ]);""",
     """    searchWeb(destination),
    searchFood(destination),
  ]);"""),
    ("replace",
     """  const web: SearchResponse = webRes.status === 'fulfilled' ? webRes.value : { results: [] };""",
     """  const web: SearchResponse = webRes.status === 'fulfilled' ? webRes.value : { results: [] };
  const food: SearchResponse = foodRes.status === 'fulfilled' ? foodRes.value : { results: [] };"""),
    ("replace",
     """    ...(tours.results || []),
    ...(transport.results || []),""",
     """    ...(tours.results || []),
    ...(food.results || []),
    ...(transport.results || []),"""),
    ("replace",
     """    tours,
    transport,
    web,
    results: allResults,""",
     """    tours,
    food,
    transport,
    web,
    results: allResults,"""),
]

PROVIDER_ROUTE = [
    ("replace",
     """// GET /api/discover/flights|hotels|tours|transport|web?""",
     """// Etapa 2c: fonte "food" (Onde comer)
// GET /api/discover/flights|hotels|tours|food|transport|web?"""),
    ("replace",
     """import { searchFlights, searchHotels, searchTours, searchTransport, searchWeb } from '@/lib/providers';""",
     """import { searchFlights, searchHotels, searchTours, searchFood, searchTransport, searchWeb } from '@/lib/providers';"""),
    ("replace",
     """const PROVIDERS = ['flights', 'hotels', 'tours', 'transport', 'web'] as const;""",
     """const PROVIDERS = ['flights', 'hotels', 'tours', 'food', 'transport', 'web'] as const;"""),
    ("replace",
     """    case 'tours':
      data = await searchTours(destination);
      break;""",
     """    case 'tours':
      data = await searchTours(destination);
      break;
    case 'food':
      data = await searchFood(destination);
      break;"""),
]

REVERSE_ROUTE = '''// Etapa 2c: endereço a partir das coordenadas (Geoapify reverse geocoding).
// Usado ao guardar um passeio da OpenTripMap, que só traz o ponto no mapa.
// GET /api/geo/reverse?lat=-23.0&lon=-44.3  ->  { address: "Rua ..., Angra dos Reis" | null }
import { NextResponse } from "next/server";
import { logApiTelemetry } from "@/lib/providers";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const lat = Number(searchParams.get("lat"));
  const lon = Number(searchParams.get("lon"));
  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lon) ||
    Math.abs(lat) > 90 ||
    Math.abs(lon) > 180
  ) {
    return NextResponse.json({ error: "Coordenadas inválidas." }, { status: 400 });
  }
  const key = process.env.GEOAPIFY_API_KEY;
  if (!key) return NextResponse.json({ address: null });

  const t0 = Date.now();
  try {
    const res = await fetch(
      `https://api.geoapify.com/v1/geocode/reverse?lat=${lat}&lon=${lon}&lang=pt&apiKey=${key}`,
      { signal: AbortSignal.timeout(8000), next: { revalidate: 86400 } },
    );
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as {
      features?: { properties?: { formatted?: string } }[];
    };
    const address = data.features?.[0]?.properties?.formatted ?? null;
    logApiTelemetry("geoapify", "reverse", "success", undefined, Date.now() - t0, {});
    return NextResponse.json({ address });
  } catch (err: any) {
    logApiTelemetry("geoapify", "reverse", "error", undefined, Date.now() - t0, {
      error: String(err?.message || ""),
    });
    return NextResponse.json({ address: null });
  }
}
'''

# =============================================================================
# 3. src/components/discover/DiscoverClient.tsx
# =============================================================================
FOOD_SECTION = '''                  );
                })}
              </div>

              {/* Etapa 2c: mostra 15 e abre de 10 em 10 */}
              {toursList.length > toursVisible && (
                <div className={styles.showMoreRow}>
                  <button
                    type="button"
                    className={styles.showMoreBtn}
                    onClick={() => setToursVisible((v) => v + PAGE_STEP)}>
                    <ChevronDown size={16} /> Mostrar mais resultados (
                    {toursList.length - toursVisible} restantes)
                  </button>
                </div>
              )}
            </section>
          )}

          {/* Etapa 2c: SEÇÃO ONDE COMER (restaurantes e cafés) */}
          {(activeTab === "all" || activeTab === "food") && (
            <section className={styles.sectionBlock}>
              <div className={styles.sectionHeader}>
                <div className={styles.sectionTitleGroup}>
                  <Utensils className={styles.sectionIcon} />
                  <h2>Onde comer</h2>
                </div>
                <span className={styles.sectionBadge}>
                  Restaurantes & cafés • Geoapify
                </span>
              </div>

              <div className={styles.aggregatorsBox}>
                <span className={styles.aggregatorsTitle}>
                  Mais restaurantes em {cleanDest}:
                </span>
                <div className={styles.aggregatorsRow}>
                  <a
                    href={
                      data.food?.fallbackUrls?.tripadvisor ||
                      `https://www.tripadvisor.com.br/Search?q=${encodeURIComponent("restaurantes " + cleanDest)}`
                    }
                    target="_blank"
                    rel="noopener noreferrer"
                    className={styles.aggregatorBtn}>
                    <ExternalLink size={14} /> Tripadvisor
                  </a>
                  <a
                    href={
                      data.food?.fallbackUrls?.googleMaps ||
                      `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent("restaurantes em " + cleanDest)}`
                    }
                    target="_blank"
                    rel="noopener noreferrer"
                    className={styles.aggregatorBtn}>
                    <ExternalLink size={14} /> Google Maps
                  </a>
                </div>
              </div>

              {data.food?.notice && (
                <div className={styles.noticeCard}>
                  <AlertCircle size={20} className={styles.noticeIcon} />
                  <p>{data.food.notice}</p>
                </div>
              )}
              {!data.food?.notice && foodList.length === 0 && (
                <div className={styles.noticeCard}>
                  <AlertCircle size={20} className={styles.noticeIcon} />
                  <p>
                    Nenhum restaurante mapeado perto do centro de {cleanDest}.
                    Use os links acima.
                  </p>
                </div>
              )}

              <div className={styles.grid}>
                {foodList.slice(0, foodVisible).map((place) => {
                  const saved = isSaved(place);
                  const raw = (place.raw || {}) as Record<string, unknown>;
                  const cats = Array.isArray(raw.categories)
                    ? (raw.categories as string[])
                    : [];
                  const isCafe = cats.some((c) => c.startsWith("catering.cafe"));
                  const mapUrl =
                    typeof raw.map_url === "string" ? raw.map_url : null;
                  const website =
                    typeof raw.website === "string" ? raw.website : null;
                  return (
                    <div key={place.id} className={styles.card}>
                      <div className={styles.cardHeader}>
                        <span className={styles.sourceTag}>
                          {isCafe ? "Café" : "Restaurante"}
                        </span>
                      </div>
                      <h3 className={styles.cardTitle}>{place.title}</h3>
                      <p className={styles.cardDesc}>{place.description}</p>
                      <div className={styles.cardActions}>
                        {mapUrl && (
                          <a
                            href={mapUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className={styles.actionBtnPrimary}>
                            <MapPin size={15} />
                            <span>Mapa</span>
                          </a>
                        )}
                        {website && (
                          <a
                            href={website}
                            target="_blank"
                            rel="noopener noreferrer"
                            className={styles.actionBtnSecondary}>
                            <ExternalLink size={15} />
                            <span>Site</span>
                          </a>
                        )}
                        <button
                          type="button"
                          className={saved ? styles.savedBtn : styles.saveBtn}
                          onClick={() => saveToPackage(place)}
                          disabled={saved}>
                          <BookmarkPlus size={16} />
                          <span>{getSaveLabel(saved)}</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>

              {foodList.length > foodVisible && (
                <div className={styles.showMoreRow}>
                  <button
                    type="button"
                    className={styles.showMoreBtn}
                    onClick={() => setFoodVisible((v) => v + PAGE_STEP)}>
                    <ChevronDown size={16} /> Mostrar mais resultados (
                    {foodList.length - foodVisible} restantes)
                  </button>
                </div>
              )}
            </section>
          )}

'''

DISCOVER = [
    ("replace",
     """  TrendingDown,
} from "lucide-react";""",
     """  TrendingDown,
  Utensils,
  ChevronDown,
} from "lucide-react";"""),
    ("replace",
     """const DEFAULT_DESTINATION = "Paraty, Brasil";""",
     """const DEFAULT_DESTINATION = "Paraty, Brasil";
// Etapa 2c: "Mostrar mais" nos Passeios e no Onde comer (15 primeiros, depois +10)
const FIRST_PAGE = 15;
const PAGE_STEP = 10;"""),
    ("replace",
     """  tours: SearchResponse;
""",
     """  tours: SearchResponse;
  food?: SearchResponse;
"""),
    ("replace",
     """"all" | "flights" | "transport" | "hotels" | "tours" | "web\"""",
     """"all" | "flights" | "transport" | "hotels" | "tours" | "food" | "web\""""),
    ("replace",
     """  const [searching, setSearching] = useState(false);
""",
     """  const [searching, setSearching] = useState(false);
  const [toursVisible, setToursVisible] = useState(FIRST_PAGE);
  const [foodVisible, setFoodVisible] = useState(FIRST_PAGE);
  // nova busca volta a mostrar só os 15 primeiros
  useEffect(() => {
    setToursVisible(FIRST_PAGE);
    setFoodVisible(FIRST_PAGE);
  }, [data]);
"""),
    ("replace",
     """            if (raw?.xid) keys.add(`tour-${raw.xid}`);""",
     """            if (raw?.xid) keys.add(`tour-${raw.xid}`);
            // Etapa 2c: o id do resultado (otm-..., geo-...) para o selo "Guardado"
            if (raw?.xid) keys.add(`otm-${raw.xid}`);
            const resultId = row.meta_details?.result_id;
            if (resultId) keys.add(String(resultId));"""),
    ("replace",
     """    } else if (item.category === "hotel" || item.category === "tour") {
      address = `${item.title}, ${cleanDest}`;
    }""",
     """    } else if (
      lat != null &&
      lon != null &&
      (item.category === "tour" || item.category === "food" || item.category === "hotel")
    ) {
      // Etapa 2c: a OpenTripMap só traz o ponto no mapa; o endereço vem dele
      try {
        const r = await fetch(`/api/geo/reverse?lat=${lat}&lon=${lon}`);
        const j = await r.json();
        if (j?.address) address = String(j.address).slice(0, 300);
      } catch {}
      if (!address) address = `${item.title}, ${cleanDest}`;
    } else if (item.category === "hotel" || item.category === "tour") {
      address = `${item.title}, ${cleanDest}`;
    }"""),
    ("replace",
     """        place_id: placeId,
        meta_details: {
          provider: item.source,""",
     """        place_id: placeId,
        meta_details: {
          result_id: item.id || null,
          provider: item.source,"""),
    ("replace",
     """  const toursList = data?.tours?.results || [];
""",
     """  const toursList = data?.tours?.results || [];
  const foodList = data?.food?.results || [];
  const isSaved = (item: SearchResult) =>
    savedUrls.has(item.id) || (!!item.url && savedUrls.has(item.url));
"""),
    ("replace",
     """              <Ticket size={16} /> Passeios & Experiências ({toursList.length})
            </button>""",
     """              <Ticket size={16} /> Passeios & Experiências ({toursList.length})
            </button>
            <button
              className={activeTab === "food" ? styles.tabActive : styles.tab}
              onClick={() => setActiveTab("food")}>
              <Utensils size={16} /> Onde comer ({foodList.length})
            </button>"""),
    ("replace",
     """                  <h2>Passeios, Ingressos & Atrações Culturais</h2>""",
     """                  <h2>Passeios, Ingressos & Atrações</h2>"""),
    ("replace",
     """                  GetYourGuide, Civitatis & OpenTripMap
                </span>""",
     """                  Cultura e natureza até 30 km do centro
                </span>"""),
    ("replace",
     """                {toursList.map((tour) => {
                  const saved = savedUrls.has(tour.id || tour.url || "");""",
     """                {toursList.slice(0, toursVisible).map((tour) => {
                  const saved = isSaved(tour);"""),
    ("between",
     """                  );
                })}
              </div>
            </section>
          )}

          {/* 5. SE""",
     """          {/* 5. SE""",
     FOOD_SECTION),
]

DISCOVER_CSS = '''
/* Etapa 2c: botão "Mostrar mais resultados" */
.showMoreRow {
  display: flex;
  justify-content: center;
  margin-top: 1.25rem;
}
.showMoreBtn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.6rem 1.2rem;
  background: #ffffff;
  color: #1f2937;
  border: 1px solid #d6cfc2;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s ease;
}
.showMoreBtn:hover {
  background: #fef3c7;
  border-color: #f59e0b;
}
'''

if not os.path.exists(path("package.json")):
    print("ERRO: rode este script na pasta raiz do projeto (onde fica o package.json).")
    sys.exit(1)
if not os.path.exists(path("src", "lib", "itemKinds.ts")):
    print("ERRO: a Etapa 2b ainda não foi aplicada. Rode a 2b antes desta.")
    sys.exit(1)

apply("src/lib/providers.ts", PROVIDERS)
apply("src/app/api/discover/search/route.ts", SEARCH_ROUTE)
apply("src/app/api/discover/[provider]/route.ts", PROVIDER_ROUTE)
create_file("src/app/api/geo/reverse/route.ts", REVERSE_ROUTE)
apply("src/components/discover/DiscoverClient.tsx", DISCOVER)
append_file("src/styles/Discover.module.css", DISCOVER_CSS)

print("")
print("GarimpaTrip - Etapa 2c concluída")
print("-" * 50)
for status, rel in results:
    print("  {:<16} {}".format(status, rel))
print("-" * 50)
print("Backups: arquivos com final " + SUFFIX)
print("Banco de dados: nenhuma alteração.")
print("Reinicie o servidor (Ctrl+C e npm run dev) e faça uma busca nova no Descobrir.")
