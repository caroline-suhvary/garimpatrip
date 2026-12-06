// Etapa 2c2: procura um lugar pelo nome (Geoapify geocoding).
// Usado ao guardar passeio/hospedagem que veio sem ponto no mapa.
// GET /api/geo/search?text=Tabu, Orlando&city=Orlando
//   -> { address, lat, lon } ou { address: null } se não achar um lugar dentro da cidade.
import { NextResponse } from "next/server";
import { logApiTelemetry } from "@/lib/providers";

const norm = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const text = (searchParams.get("text") || "").trim().slice(0, 200);
  const city = (searchParams.get("city") || "").trim();
  if (text.length < 3) return NextResponse.json({ address: null });
  const key = process.env.GEOAPIFY_API_KEY;
  if (!key) return NextResponse.json({ address: null });

  const t0 = Date.now();
  try {
    // type=amenity: só lugares (estabelecimentos, atrações), nunca o centro da cidade
    const res = await fetch(
      `https://api.geoapify.com/v1/geocode/search?text=${encodeURIComponent(text)}&type=amenity&limit=3&lang=pt&apiKey=${key}`,
      { signal: AbortSignal.timeout(8000), next: { revalidate: 86400 } },
    );
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as {
      features?: { properties?: { formatted?: string; lat?: number; lon?: number } }[];
    };
    const cityKey = norm(city.split(",")[0] || "");
    const hit = (data.features || [])
      .map((f) => f.properties || {})
      .find((pr) => pr.formatted && pr.lat != null && pr.lon != null &&
        (!cityKey || norm(pr.formatted).includes(cityKey)));
    logApiTelemetry("geoapify", "search", "success", city || undefined, Date.now() - t0, { found: Boolean(hit) });
    if (!hit) return NextResponse.json({ address: null });
    return NextResponse.json({ address: hit.formatted, lat: hit.lat, lon: hit.lon });
  } catch (err: any) {
    logApiTelemetry("geoapify", "search", "error", city || undefined, Date.now() - t0, {
      error: String(err?.message || ""),
    });
    return NextResponse.json({ address: null });
  }
}
