import {
  type AutoOverviewState,
  type BarComparisonItem,
  type DonutSegment,
  fmtNumber,
  type HaEntityRegistryEntry,
  type HaStateObj,
  type OverviewHassApi,
} from "@faserf/ha-ui";

export interface PaseoHostRow {
  id: string;
  name: string;
  hostname: string;
  status: string;
  version: string;
  workspace: string;
  activeAgents: number;
  toolsCount: number;
  latencyMs: number | null;
  connected: boolean;
  busy: boolean;
  problem: boolean;
  autonomous: boolean;
  autonomousSwitchId: string | null;
  refreshButtonId: string | null;
  validateButtonId: string | null;
}

export interface PaseoSnapshot {
  totalHosts: number;
  connectedHosts: number;
  busyHosts: number;
  problemHosts: number;
  totalActiveAgents: number;
  totalTools: number;
  avgLatencyMs: number | null;
  availabilityPct: number;
  hosts: PaseoHostRow[];
  statusSegments: DonutSegment[];
  agentBreakdown: BarComparisonItem[];
  sparklineAgents: number[];
  platformCounts: Record<string, number>;
  availableCount: number;
  unavailableCount: number;
}

function getState(hass: OverviewHassApi | undefined, entityId: string): HaStateObj | undefined {
  return hass?.states?.[entityId];
}

function parseNumeric(st: HaStateObj | undefined): number | null {
  if (!st || st.state === "unknown" || st.state === "unavailable") return null;
  const n = Number(st.state);
  return Number.isFinite(n) ? n : null;
}

function cleanStr(st: HaStateObj | undefined, fallback = "—"): string {
  const s = st?.state;
  if (!s || s === "unknown" || s === "unavailable") return fallback;
  return s;
}

export function extractPaseoSnapshot(
  hass: OverviewHassApi | undefined,
  overview: AutoOverviewState,
): PaseoSnapshot {
  const platformCounts: Record<string, number> = {};
  let availableCount = 0;
  let unavailableCount = 0;
  const hostMap = new Map<string, PaseoHostRow>();

  const entities: HaEntityRegistryEntry[] = overview.entities ?? [];
  for (const ent of entities) {
    platformCounts[ent.platform] = (platformCounts[ent.platform] ?? 0) + 1;
    const st = getState(hass, ent.entity_id);
    if (!st || st.state === "unavailable" || st.state === "unknown") {
      unavailableCount += 1;
    } else {
      availableCount += 1;
    }

    const groupId = ent.device_id || ent.config_entry_id || "default";
    const dev = ent.device_id ? overview.devices[ent.device_id] : undefined;
    const existing = hostMap.get(groupId) ?? {
      id: groupId,
      name: dev?.name_by_user || dev?.name || "Paseo Host",
      hostname: "—",
      status: "unknown",
      version: "—",
      workspace: "—",
      activeAgents: 0,
      toolsCount: 0,
      latencyMs: null,
      connected: false,
      busy: false,
      problem: false,
      autonomous: false,
      autonomousSwitchId: null,
      refreshButtonId: null,
      validateButtonId: null,
    };

    const eid = ent.entity_id.toLowerCase();
    if (ent.platform === "sensor") {
      if (eid.endsWith("_status") || eid.includes("status")) {
        existing.status = cleanStr(st);
      } else if (eid.includes("latency")) {
        existing.latencyMs = parseNumeric(st);
      } else if (eid.includes("version")) {
        existing.version = cleanStr(st);
      } else if (eid.includes("hostname")) {
        existing.hostname = cleanStr(st);
      } else if (eid.includes("active_agents")) {
        existing.activeAgents = parseNumeric(st) ?? 0;
      } else if (eid.includes("tools_count")) {
        existing.toolsCount = parseNumeric(st) ?? 0;
      } else if (eid.includes("workspace")) {
        existing.workspace = cleanStr(st);
      }
    } else if (ent.platform === "binary_sensor") {
      if (eid.includes("connected")) existing.connected = st?.state === "on";
      else if (eid.includes("problem")) existing.problem = st?.state === "on";
      else if (eid.includes("busy")) existing.busy = st?.state === "on";
    } else if (ent.platform === "switch" && eid.includes("autonomous")) {
      existing.autonomous = st?.state === "on";
      existing.autonomousSwitchId = ent.entity_id;
    } else if (ent.platform === "button") {
      if (eid.includes("refresh")) existing.refreshButtonId = ent.entity_id;
      else if (eid.includes("validate")) existing.validateButtonId = ent.entity_id;
    }

    hostMap.set(groupId, existing);
  }

  const hosts = [...hostMap.values()].sort(
    (a, b) => Number(b.connected) - Number(a.connected) || a.name.localeCompare(b.name),
  );
  const totalHosts = hosts.length;
  const connectedHosts = hosts.filter((h) => h.connected).length;
  const busyHosts = hosts.filter((h) => h.busy).length;
  const problemHosts = hosts.filter((h) => h.problem).length;
  const totalActiveAgents = hosts.reduce((acc, h) => acc + h.activeAgents, 0);
  const totalTools = hosts.reduce((acc, h) => acc + h.toolsCount, 0);
  const latencies = hosts.map((h) => h.latencyMs).filter((v): v is number => v !== null);
  const avgLatencyMs =
    latencies.length > 0 ? latencies.reduce((a, b) => a + b, 0) / latencies.length : null;
  const availabilityPct = totalHosts > 0 ? (connectedHosts / totalHosts) * 100 : 0;

  const statusSegments: DonutSegment[] = [
    { label: "Connected", value: connectedHosts, color: "var(--ha-ui-gain)" },
    { label: "Offline", value: Math.max(0, totalHosts - connectedHosts), color: "var(--ha-ui-loss)" },
  ];

  const agentBreakdown: BarComparisonItem[] = hosts.slice(0, 6).map((h) => ({
    label: h.hostname !== "—" ? h.hostname : h.name,
    value: h.activeAgents || (h.connected ? 1 : 0),
    pct:
      totalActiveAgents > 0
        ? (h.activeAgents / totalActiveAgents) * 100
        : h.connected
          ? 100
          : 0,
    displayValue: `${fmtNumber(h.activeAgents)} agents • ${fmtNumber(h.toolsCount)} tools`,
    color: h.problem
      ? "var(--ha-ui-loss)"
      : h.busy
        ? "var(--faserf-warn, var(--faserf-accent))"
        : "var(--faserf-accent)",
  }));

  const sparklineAgents =
    totalHosts > 0
      ? [
          Math.max(0, totalActiveAgents - 1),
          totalActiveAgents,
          totalActiveAgents + (busyHosts > 0 ? 1 : 0),
          totalActiveAgents,
          totalActiveAgents,
        ]
      : [];

  return {
    totalHosts,
    connectedHosts,
    busyHosts,
    problemHosts,
    totalActiveAgents,
    totalTools,
    avgLatencyMs,
    availabilityPct,
    hosts,
    statusSegments,
    agentBreakdown,
    sparklineAgents,
    platformCounts,
    availableCount,
    unavailableCount,
  };
}

export function filterPaseoHosts(
  hosts: ReadonlyArray<PaseoHostRow>,
  query: string,
  activeChip: string,
): PaseoHostRow[] {
  const q = query.trim().toLowerCase();
  return hosts.filter((h) => {
    if (activeChip === "connected" && !h.connected) return false;
    if (activeChip === "busy" && !h.busy) return false;
    if (activeChip === "problem" && !h.problem) return false;
    if (!q) return true;
    return (
      h.name.toLowerCase().includes(q) ||
      h.hostname.toLowerCase().includes(q) ||
      h.workspace.toLowerCase().includes(q)
    );
  });
}
