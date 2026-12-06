// As 10 macrocategorias do Pacote Oficial (o id é o mesmo gravado em package_items.category_id).
import type { DiscoveryCategory, PackageCategory } from "@/types";

export interface CategoryStyle extends PackageCategory {
  bg: string;
  border: string;
  color: string;
}

export const PACKAGE_CATEGORIES: CategoryStyle[] = [
  {
    id: 1,
    code: "flight",
    title: "Transporte Principal",
    description: "Passagens aéreas, rodoviário e tendências históricas.",
    badge: "Travelpayouts API",
    bg: "var(--cat-flight-bg)",
    border: "var(--cat-flight-border)",
    color: "var(--cat-flight-text)",
  },
  {
    id: 2,
    code: "hotel",
    title: "Hospedagem & Pousadas",
    description: "Diárias com cancelamento grátis e localização estratégica.",
    badge: "Geoapify Places",
    bg: "var(--cat-hotel-bg)",
    border: "var(--cat-hotel-border)",
    color: "var(--cat-hotel-text)",
  },
  {
    id: 3,
    code: "tour",
    title: "Passeios & Atrações",
    description: "Tours guiados, museus e pontos turísticos oficiais.",
    badge: "OpenTripMap",
    bg: "var(--cat-tour-bg)",
    border: "var(--cat-tour-border)",
    color: "var(--cat-tour-text)",
  },
  {
    id: 4,
    code: "transport",
    title: "Deslocamento Local",
    description: "Metrô, transfers, aluguel de carros e distâncias.",
    badge: "Geoapify API",
    bg: "var(--cat-transport-bg)",
    border: "var(--cat-transport-border)",
    color: "var(--cat-transport-text)",
  },
  {
    id: 5,
    code: "doc",
    title: "Seguros e Outros Gastos", // Etapa 3a (checkbox)
    description: "Seguro viagem, saúde, chip de internet e gastos que não cabem nas outras áreas.",
    badge: "Gastos Gerais",
    bg: "var(--cat-doc-bg)",
    border: "var(--cat-doc-border)",
    color: "var(--cat-doc-text)",
  },
  {
    id: 6,
    code: "food",
    title: "Alimentação", // Etapa 3a (checkbox)
    description: "Restaurantes, cafés, delivery e custos de refeições.",
    badge: "Média Colaborativa",
    bg: "var(--cat-food-bg)",
    border: "var(--cat-food-border)",
    color: "var(--cat-food-text)",
  },
  {
    id: 7,
    code: "money",
    title: "Câmbio & Moedas", // Etapa 3d
    description: "Cotações do dia e lembretes (trocas de dinheiro, parcelamentos). Não soma no orçamento.",
    badge: "Cotação comercial",
    bg: "var(--cat-money-bg)",
    border: "var(--cat-money-border)",
    color: "var(--cat-money-text)",
  },
  {
    id: 8,
    code: "schedule",
    title: "Calendário da Viagem",
    description: "Seus dias de viagem: passeios, refeições e deslocamentos no lugar certo.",
    badge: "Seu Roteiro",
    bg: "var(--cat-schedule-bg)",
    border: "var(--cat-schedule-border)",
    color: "var(--cat-schedule-text)",
  },
  {
    id: 9,
    code: "budget",
    title: "Orçamento Consolidado",
    description: "Estimado x pago, comparado ao seu teto de gastos.",
    badge: "Controle Total",
    bg: "var(--cat-budget-bg)",
    border: "var(--cat-budget-border)",
    color: "var(--cat-budget-text)",
  },
  {
    id: 10,
    code: "checklist",
    title: "Checklist de Documentação", // Etapa 3c
    description: "Documentos para levar: marque quando estiverem na bolsa.",
    badge: "Antes de Ir",
    bg: "var(--cat-checklist-bg)",
    border: "var(--cat-checklist-border)",
    color: "var(--cat-checklist-text)",
  },
  {
    id: 11,
    code: "guides",
    title: "Dicas de Roteiro & Guias de Viagem",
    description: "Links de blogs, vídeos, roteiros e guias do Wikivoyage.",
    badge: "Wikivoyage & Web",
    bg: "var(--cat-guides-bg)",
    border: "var(--cat-guides-border)",
    color: "var(--cat-guides-text)",
  },
];

/** Áreas que guardam itens com custo (8 = cronograma e 9 = orçamento são telas próprias). */
export const ITEM_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 7, 10, 11];

/** Etapa 2c2: áreas que somam no orçamento. O Checklist (10) é lista de tarefas, sem valor. */
export const BUDGET_CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 11]; // Etapa 3d: Câmbio (7) só guarda lembretes

// Etapa 2a: o calendário (id 8) aparece como área 1 e as áreas 1..7 descem uma posição.
// O id gravado no banco (category_id) não muda.
// Etapa 3a (checkbox): Dicas (11) vira a área 9, Orçamento (9) a 10 e Checklist (10) a 11,
// para Orçamento e Checklist ficarem lado a lado.
export function areaNumber(id: number): number {
  if (id === 8) return 1;
  if (id >= 1 && id <= 7) return id + 1;
  if (id === 11) return 9;
  if (id === 9) return 10;
  if (id === 10) return 11;
  return id;
}

/** Áreas na ordem em que aparecem na tela (calendário primeiro). */
export const PACKAGE_AREAS: CategoryStyle[] = [...PACKAGE_CATEGORIES].sort(
  (a, b) => areaNumber(a.id) - areaNumber(b.id),
);

/** Áreas cujos itens podem ser inseridos no calendário (só com endereço). */
export const CALENDAR_CATEGORY_IDS = [3, 4, 5, 6, 11]; // Etapa 3c: Seguros e Outros Gastos (5) também

/** Para qual área do pacote cada tipo de descoberta vai por padrão. */
export const DEFAULT_PACKAGE_CATEGORY: Record<DiscoveryCategory, number> = {
  flight: 1,
  hotel: 2,
  tour: 3,
  transport: 4,
  doc: 5,
  food: 6,
  web_idea: 11,
  web: 11,
};

export function categoryById(id: number): CategoryStyle | undefined {
  return PACKAGE_CATEGORIES.find((c) => c.id === id);
}
