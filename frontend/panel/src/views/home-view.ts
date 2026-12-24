import { html, nothing, type TemplateResult } from "lit";
import {
  type AutoOverviewCallbacks,
  type AutoOverviewState,
  fmtNumber,
  fmtPercent,
  type HaRepoMeta,
  type OverviewHassApi,
  renderBentoKpiCard,
  renderConnectionPulse,
} from "@faserf/ha-ui";
import { extractPaseoSnapshot } from "./domain-data";

/**
 * Paseo Flagship Overview slot — rendered by HaPanelBase above
 * the automatic device & entity explorer (do not call renderAutoOverview here).
 */
export function renderHomeView(
  hass: OverviewHassApi | undefined,
  meta: HaRepoMeta,
  state: AutoOverviewState,
  _callbacks: AutoOverviewCallbacks,
): TemplateResult | typeof nothing {
  if (state.entities.length === 0) return nothing;
  const snap = extractPaseoSnapshot(hass, state);
  return html`
    <section class="fp-root fp-overview-slot" aria-label="Paseo orchestrator summary">
      <div class="fp-surface-card">
        <div class="fp-card-header">
          <div>
            <h2 class="fp-section-title">Paseo Agent Fleet</h2>
            <p class="fp-muted fp-subtitle">
              Connected hosts, running coding agents, and autonomous execution status for ${meta.name}.
            </p>
          </div>
          ${renderConnectionPulse(
            snap.connectedHosts > 0,
            snap.connectedHosts > 0 ? "Fleet Online" : "Fleet Offline",
          )}
        </div>
        <div class="fp-kpi-grid">
          ${renderBentoKpiCard({
            label: "Connected Hosts",
            value: `${fmtNumber(snap.connectedHosts)} / ${fmtNumber(snap.totalHosts)}`,
            delta: fmtPercent(snap.availabilityPct / 100),
            deltaTone: snap.problemHosts > 0 ? "warn" : snap.connectedHosts > 0 ? "pos" : "neg",
          })}
          ${renderBentoKpiCard({
            label: "Active Agents",
            value: fmtNumber(snap.totalActiveAgents),
            sub: `${fmtNumber(snap.busyHosts)} busy hosts`,
            sparkline: snap.sparklineAgents,
          })}
          ${renderBentoKpiCard({
            label: "Tools Count",
            value: fmtNumber(snap.totalTools),
            sub: "available MCP/CLI tools",
          })}
          ${renderBentoKpiCard({
            label: "Avg Latency",
            value: snap.avgLatencyMs !== null ? `${fmtNumber(Math.round(snap.avgLatencyMs))} ms` : "—",
            sub: `${fmtNumber(snap.problemHosts)} problem alerts`,
            deltaTone: snap.problemHosts === 0 ? "pos" : "neg",
          })}
        </div>
      </div>
    </section>
  `;
}
