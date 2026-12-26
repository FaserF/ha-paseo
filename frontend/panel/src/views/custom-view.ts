import { html, nothing, type TemplateResult } from "lit";
import {
  type AutoOverviewState,
  fmtNumber,
  fmtPercent,
  type HaRepoMeta,
  type OverviewHassApi,
  renderAsyncView,
  renderBarComparison,
  renderBentoKpiCard,
  renderConnectionPulse,
  renderDataTableOrCards,
  renderDonutChartSvg,
  renderHeroCard,
  renderSearchFilterBar,
  renderStatusPill,
} from "@faserf/ha-ui";
import { extractPaseoSnapshot, filterPaseoHosts, type PaseoHostRow } from "./domain-data";

export interface PaseoCustomViewCallbacks {
  query: string;
  activeChip: string;
  busyAction: string;
  actionFeedback: { tone: "ok" | "err"; message: string } | null;
  onQueryChange: (q: string) => void;
  onChipChange: (chip: string) => void;
  onReload: () => void;
  onCallService: (key: string, domain: string, service: string, data?: Record<string, unknown>) => void;
}

/**
 * Paseo Flagship Subpage — hosts/agents fleet status, workload distribution,
 * autonomous execution switches, and live config validation controls.
 */
export function renderCustomView(
  meta: HaRepoMeta,
  hass: OverviewHassApi | undefined,
  overview: AutoOverviewState,
  cb: PaseoCustomViewCallbacks,
): TemplateResult {
  const snap = extractPaseoSnapshot(hass, overview);
  const filtered = filterPaseoHosts(snap.hosts, cb.query, cb.activeChip);

  const heroActions = html`
    <div class="fp-actions-row">
      ${renderConnectionPulse(snap.connectedHosts > 0, snap.connectedHosts > 0 ? "Online" : "Offline")}
      <button
        type="button"
        class="fp-btn fp-btn-sm"
        ?disabled=${cb.busyAction === "validate"}
        aria-busy=${cb.busyAction === "validate" ? "true" : "false"}
        @click=${() => cb.onCallService("validate", "paseo", "validate_config")}
      >
        ${cb.busyAction === "validate" ? "Validating…" : "Validate Config"}
      </button>
      <button
        type="button"
        class="fp-btn fp-btn-primary fp-btn-sm"
        ?disabled=${cb.busyAction === "refresh"}
        aria-busy=${cb.busyAction === "refresh" ? "true" : "false"}
        @click=${() => cb.onCallService("refresh", "paseo", "refresh_status")}
      >
        ${cb.busyAction === "refresh" ? "Refreshing…" : "Refresh Status"}
      </button>
    </div>
  `;

  return html`
    <div class="ha-tab-enter fp-root">
      ${renderHeroCard({
        eyebrow: `${meta.domain} orchestrator`,
        value: `${fmtNumber(snap.totalActiveAgents)} Active Agents`,
        subtitle: `${fmtNumber(snap.connectedHosts)} / ${fmtNumber(snap.totalHosts)} hosts connected • ${fmtNumber(snap.totalTools)} tools ready`,
        badge: renderStatusPill(`v${meta.version}`, "accent"),
        actions: heroActions,
      })}

      ${cb.actionFeedback
        ? html`
            <div
              class="fp-banner ${cb.actionFeedback.tone === "ok" ? "fp-banner-ok" : "fp-banner-err"}"
              role=${cb.actionFeedback.tone === "err" ? "alert" : "status"}
              aria-live=${cb.actionFeedback.tone === "err" ? "assertive" : "polite"}
            >
              <span>${cb.actionFeedback.message}</span>
            </div>
          `
        : nothing}

      ${renderAsyncView(
        {
          loading: overview.loading && overview.entities.length === 0,
          error: overview.error,
          data: overview.entities,
          emptyHeading: "No Paseo hosts connected",
          emptyDescription: "Configure a Paseo host in integration settings and press Refresh Status.",
          emptyActionLabel: "Retry",
        },
        {
          skeletonCount: 4,
          skeletonHeight: "3.25rem",
          onRetry: cb.onReload,
          onEmptyAction: cb.onReload,
          renderData: () => html`
            <div class="fp-kpi-grid">
              ${renderBentoKpiCard({
                label: "Connected Hosts",
                value: fmtNumber(snap.connectedHosts),
                delta: fmtPercent(snap.availabilityPct / 100),
                deltaTone: snap.connectedHosts > 0 ? "pos" : "neg",
                sub: `${fmtNumber(snap.totalHosts)} total`,
              })}
              ${renderBentoKpiCard({
                label: "Active Agents",
                value: fmtNumber(snap.totalActiveAgents),
                sparkline: snap.sparklineAgents,
                sub: `${fmtNumber(snap.busyHosts)} busy`,
              })}
              ${renderBentoKpiCard({
                label: "Tools Ready",
                value: fmtNumber(snap.totalTools),
                sub: "registered tools",
              })}
              ${renderBentoKpiCard({
                label: "Avg Latency",
                value: snap.avgLatencyMs !== null ? `${fmtNumber(Math.round(snap.avgLatencyMs))} ms` : "—",
                sub: `${fmtNumber(snap.problemHosts)} problem flags`,
                deltaTone: snap.problemHosts === 0 ? "pos" : "neg",
              })}
            </div>

            <div class="fp-analytics-grid">
              <div class="fp-surface-card">
                <h3 class="fp-section-title">Host Availability</h3>
                ${renderDonutChartSvg(snap.statusSegments, {
                  centerLabel: "Up",
                  centerValue: fmtPercent(snap.availabilityPct / 100),
                  size: 168,
                  formatValue: (v) => fmtNumber(v),
                  emptyHeading: "No host connectivity data",
                })}
              </div>
              <div class="fp-surface-card">
                <h3 class="fp-section-title">Agents &amp; Tools per Host</h3>
                ${renderBarComparison(snap.agentBreakdown, {
                  maxItems: 6,
                  emptyHeading: "No agent workload telemetry yet",
                })}
              </div>
            </div>

            <div class="fp-surface-card">
              <div class="fp-card-header">
                <h3 class="fp-section-title">Orchestrator Hosts</h3>
                <span class="fp-muted fp-num">${fmtNumber(filtered.length)} of ${fmtNumber(snap.hosts.length)} shown</span>
              </div>
              ${renderSearchFilterBar({
                query: cb.query,
                placeholder: "Filter hosts or workspaces…",
                onQueryChange: cb.onQueryChange,
                activeChip: cb.activeChip,
                onChipChange: cb.onChipChange,
                chips: [
                  { id: "all", label: "All", count: snap.hosts.length },
                  { id: "connected", label: "Connected", count: snap.connectedHosts },
                  { id: "busy", label: "Busy", count: snap.busyHosts },
                  { id: "problem", label: "Problem", count: snap.problemHosts },
                ],
              })}

              ${filtered.length === 0
                ? html`<faserf-empty-state heading="No matching Paseo hosts" description="Clear the search filter or choose another chip."></faserf-empty-state>`
                : renderDataTableOrCards<PaseoHostRow>(
                    filtered,
                    [
                      {
                        key: "name",
                        label: "Host",
                        render: (row) => html`
                          <div>
                            <strong>${row.name}</strong>
                            <div class="fp-muted fp-mono">${row.hostname} • ${row.version}</div>
                          </div>
                        `,
                      },
                      {
                        key: "status",
                        label: "Status",
                        render: (row) =>
                          renderStatusPill(
                            row.problem ? "Problem" : row.busy ? "Busy" : row.connected ? "Connected" : "Offline",
                            row.problem ? "neg" : row.busy ? "warn" : row.connected ? "pos" : "neg",
                          ),
                      },
                      {
                        key: "agents",
                        label: "Agents",
                        render: (row) => html`<span class="fp-num">${fmtNumber(row.activeAgents)}</span>`,
                      },
                      {
                        key: "workspace",
                        label: "Workspace",
                        render: (row) => html`<span class="fp-mono">${row.workspace}</span>`,
                      },
                      {
                        key: "actions",
                        label: "Controls",
                        render: (row) => html`
                          <div class="fp-actions-row">
                            <button
                              type="button"
                              class="fp-btn fp-btn-sm"
                              ?disabled=${cb.busyAction === `refresh:${row.id}`}
                              aria-busy=${cb.busyAction === `refresh:${row.id}` ? "true" : "false"}
                              @click=${() => {
                                if (row.refreshButtonId) {
                                  cb.onCallService(`refresh:${row.id}`, "button", "press", {
                                    entity_id: row.refreshButtonId,
                                  });
                                } else {
                                  cb.onCallService(`refresh:${row.id}`, "paseo", "refresh_status");
                                }
                              }}
                            >
                              Refresh
                            </button>
                            ${row.autonomousSwitchId
                              ? html`
                                  <button
                                    type="button"
                                    class="fp-btn fp-btn-sm"
                                    ?disabled=${cb.busyAction === `auto:${row.id}`}
                                    aria-busy=${cb.busyAction === `auto:${row.id}` ? "true" : "false"}
                                    @click=${() =>
                                      cb.onCallService(`auto:${row.id}`, "switch", "toggle", {
                                        entity_id: row.autonomousSwitchId,
                                      })}
                                  >
                                    ${row.autonomous ? "Auto On" : "Auto Off"}
                                  </button>
                                `
                              : nothing}
                          </div>
                        `,
                      },
                    ],
                    (row) => html`
                      <div class="fp-mobile-card">
                        <div class="fp-mobile-row">
                          <strong>${row.name}</strong>
                          ${renderStatusPill(
                            row.problem ? "Problem" : row.busy ? "Busy" : row.connected ? "Connected" : "Offline",
                            row.problem ? "neg" : row.busy ? "warn" : row.connected ? "pos" : "neg",
                          )}
                        </div>
                        <div class="fp-mobile-row fp-muted fp-num">
                          <span class="fp-mono">${row.hostname}</span>
                          <span>${fmtNumber(row.activeAgents)} agents</span>
                        </div>
                        <div class="fp-actions-row">
                          <button
                            type="button"
                            class="fp-btn fp-btn-sm"
                            ?disabled=${cb.busyAction === `refresh:${row.id}`}
                            aria-busy=${cb.busyAction === `refresh:${row.id}` ? "true" : "false"}
                            @click=${() => {
                              if (row.refreshButtonId) {
                                cb.onCallService(`refresh:${row.id}`, "button", "press", {
                                  entity_id: row.refreshButtonId,
                                });
                              } else {
                                cb.onCallService(`refresh:${row.id}`, "paseo", "refresh_status");
                              }
                            }}
                          >
                            Refresh
                          </button>
                          ${row.autonomousSwitchId
                            ? html`
                                <button
                                  type="button"
                                  class="fp-btn fp-btn-sm"
                                  ?disabled=${cb.busyAction === `auto:${row.id}`}
                                  aria-busy=${cb.busyAction === `auto:${row.id}` ? "true" : "false"}
                                  @click=${() =>
                                    cb.onCallService(`auto:${row.id}`, "switch", "toggle", {
                                      entity_id: row.autonomousSwitchId,
                                    })}
                                >
                                  ${row.autonomous ? "Auto On" : "Auto Off"}
                                </button>
                              `
                            : nothing}
                        </div>
                      </div>
                    `,
                  )}
            </div>

            <div class="fp-surface-card">
              <h3 class="fp-section-title">Diagnostics</h3>
              <div class="fp-kv-grid">
                <div class="fp-kv-item">
                  <span class="fp-kv-label">Registered Entities</span>
                  <span class="fp-kv-value">${fmtNumber(overview.entities.length)}</span>
                </div>
                <div class="fp-kv-item">
                  <span class="fp-kv-label">Healthy</span>
                  <span class="fp-kv-value">${fmtNumber(snap.availableCount)}</span>
                </div>
                <div class="fp-kv-item">
                  <span class="fp-kv-label">Unavailable</span>
                  <span class="fp-kv-value">${fmtNumber(snap.unavailableCount)}</span>
                </div>
                <div class="fp-kv-item">
                  <span class="fp-kv-label">Platforms</span>
                  <span class="fp-kv-value">${fmtNumber(Object.keys(snap.platformCounts).length)}</span>
                </div>
              </div>
            </div>
          `,
        },
      )}
    </div>
  `;
}
