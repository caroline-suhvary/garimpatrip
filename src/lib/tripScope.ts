// Etapa 2c4: a viagem é nacional (Brasil)? Usado para recolher o Câmbio.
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
