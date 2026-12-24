import { html, nothing, type TemplateResult } from "lit";
import {
  fmtNumber,
  fmtPercent,
  fmtValue,
  renderAsyncView,
  renderStandardPanel,
  type HaRepoMeta,
  type OverviewHassApi,
  type StandardPanelDiagnosticItem,
  type StandardPanelHealthItem,
  type StandardPanelKpi,
  type StandardPanelOptions,
} from "@faserf/ha-ui";

export type StandardSectionId = NonNullable<StandardPanelOptions["activeSection"]>;

interface HassEntityState {
  entity_id: string;
  state: string;
  last_updated?: string;
  attributes?: Record<string, unknown>;
}

export interface CustomViewOptions {
  hass?: OverviewHassApi;
  activeSection: StandardSectionId;
  onSectionChange: (section: StandardSectionId) => void;
  onRefresh: () => void;
  loading?: boolean;
  error?: string;
}

function getDomainEntities(hass: OverviewHassApi | undefined, domain: string): HassEntityState[] {
  const states = (hass as { states?: Record<string, HassEntityState> } | undefined)?.states;
  if (!states) return [];
  const needle = domain.toLowerCase();
  return Object.values(states)
    .filter((entry) => entry?.entity_id?.toLowerCase().includes(needle))
    .sort((a, b) => a.entity_id.localeCompare(b.entity_id));
}

function friendlyName(entity: HassEntityState): string {
  const raw = entity.attributes?.friendly_name;
  return typeof raw === "string" && raw.trim() ? raw : entity.entity_id;
}

function buildMetrics(meta: HaRepoMeta, entities: HassEntityState[]): {
  kpis: StandardPanelKpi[];
  health: StandardPanelHealthItem[];
  diagnostics: StandardPanelDiagnosticItem[];
} {
  const total = entities.length;
  const available = entities.filter(
    (e) => e.state !== "unavailable" && e.state !== "unknown",
  ).length;
  const unavailable = total - available;
  const availability = total > 0 ? available / total : 0;
  const events = entities.filter((e) => /event|match|spiel|termin|training/i.test(e.entity_id)).length;
  const teams = entities.filter((e) => /team|kader|squad|club/i.test(e.entity_id)).length;

  const kpis: StandardPanelKpi[] = [
    {
      id: "entities",
      label: "Tracked Entities",
      value: fmtNumber(total),
      sub: "Integration entities",
      tone: total > 0 ? "accent" : "neutral",
    },
    {
      id: "availability",
      label: "Availability",
      value: total > 0 ? fmtPercent(availability) : fmtValue(null),
      sub: `${fmtNumber(available)} healthy · ${fmtNumber(unavailable)} offline`,
      tone: total === 0 ? "neutral" : availability >= 0.9 ? "ok" : "warn",
    },
    {
      id: "events",
      label: "Events & Matches",
      value: fmtNumber(events),
      sub: "Calendar & attendance sensors",
      tone: events > 0 ? "ok" : "neutral",
    },
    {
      id: "teams",
      label: "Teams & Squads",
      value: fmtNumber(teams),
      sub: "Managed team entities",
      tone: teams > 0 ? "accent" : "neutral",
    },
  ];

  const health: StandardPanelHealthItem[] = entities.slice(0, 12).map((entity) => ({
    id: entity.entity_id,
    label: friendlyName(entity),
    status:
      entity.state === "unavailable"
        ? "err"
        : entity.state === "unknown"
          ? "warn"
          : "ok",
    detail: `${entity.entity_id} · ${fmtValue(entity.state)}`,
    updatedAt: entity.last_updated ?? null,
  }));

  const diagnostics: StandardPanelDiagnosticItem[] = [
    { label: "Integration Domain", value: meta.domain },
    { label: "Version", value: `v${meta.version}` },
    { label: "Total Entities", value: fmtNumber(total) },
    { label: "Available Entities", value: fmtNumber(available) },
    { label: "Unavailable / Unknown", value: fmtNumber(unavailable) },
    { label: "Availability Ratio", value: total > 0 ? fmtPercent(availability) : "—" },
    { label: "Event / Match Entities", value: fmtNumber(events) },
    { label: "Team / Squad Entities", value: fmtNumber(teams) },
  ];

  return { kpis, health, diagnostics };
}

export function renderCustomView(
  meta: HaRepoMeta,
  options: CustomViewOptions,
): TemplateResult {
  const entities = getDomainEntities(options.hass, meta.domain);
  const { kpis, health, diagnostics } = buildMetrics(meta, entities);
  const hasError = Boolean(options.error);

  return html`
    <div class="ha-tab-enter">
      ${renderAsyncView(
        {
          loading: Boolean(options.loading),
          error: hasError ? options.error : undefined,
          data: entities,
        },
        {
          renderData: () =>
            renderStandardPanel({
              title: meta.panelConfig?.customSubpage?.label || `${meta.name} Status`,
              subtitle: `${meta.name} · v${meta.version} squad schedules, attendance & team status`,
              version: meta.version,
              githubRepo: meta.githubRepo,
              activeSection: options.activeSection,
              onSectionChange: options.onSectionChange,
              onRefresh: options.onRefresh,
              loading: options.loading,
              error: options.error,
              emptyMessage: "No KaderManager entities found yet. Check your integration setup.",
              kpis,
              health,
              diagnostics,
              configContent: html`
                <div class="ha-std-card">
                  <div class="ha-std-kpi-label">Configuration</div>
                  <p class="ha-std-kpi-sub">
                    Update your KaderManager account credentials, teams, and polling interval in Home Assistant
                    integration options or via the Config tab.
                  </p>
                </div>
              `,
              aboutContent: nothing,
            }),
        },
      )}
    </div>
  `;
}
