import { describe, expect, it } from "vitest";
import { resolveAsyncViewState, resolveInitialPanelRoute } from "@faserf/ha-ui";
import { extractPaseoSnapshot, filterPaseoHosts } from "./views/domain-data";

describe("ha-paseo flagship panel", () => {
  it("resolves initial panel route", () => {
    expect(resolveInitialPanelRoute({ startTab: "overview" }, "")).toEqual({
      tab: "overview",
      sysTab: "config",
    });
  });

  it("extracts host fleet KPIs and filters rows", () => {
    const overview = {
      entities: [
        { entity_id: "binary_sensor.worker_connected", platform: "binary_sensor", device_id: "h1" },
        { entity_id: "binary_sensor.worker_busy", platform: "binary_sensor", device_id: "h1" },
        { entity_id: "sensor.worker_active_agents", platform: "sensor", device_id: "h1" },
        { entity_id: "sensor.worker_tools_count", platform: "sensor", device_id: "h1" },
        { entity_id: "sensor.worker_latency", platform: "sensor", device_id: "h1" },
        { entity_id: "sensor.worker_hostname", platform: "sensor", device_id: "h1" },
      ],
      devices: { h1: { id: "h1", name: "Build Worker" } },
      query: "",
      platformFilter: "all",
      expandedEntityIds: {},
    };
    const hass = {
      states: {
        "binary_sensor.worker_connected": { entity_id: "binary_sensor.worker_connected", state: "on", attributes: {} },
        "binary_sensor.worker_busy": { entity_id: "binary_sensor.worker_busy", state: "on", attributes: {} },
        "sensor.worker_active_agents": { entity_id: "sensor.worker_active_agents", state: "4", attributes: {} },
        "sensor.worker_tools_count": { entity_id: "sensor.worker_tools_count", state: "19", attributes: {} },
        "sensor.worker_latency": { entity_id: "sensor.worker_latency", state: "24", attributes: {} },
        "sensor.worker_hostname": { entity_id: "sensor.worker_hostname", state: "worker-01", attributes: {} },
      },
    };

    const snap = extractPaseoSnapshot(hass, overview);
    expect(snap.totalHosts).toBe(1);
    expect(snap.connectedHosts).toBe(1);
    expect(snap.busyHosts).toBe(1);
    expect(snap.totalActiveAgents).toBe(4);
    expect(snap.totalTools).toBe(19);
    expect(filterPaseoHosts(snap.hosts, "worker", "busy")).toHaveLength(1);
    expect(filterPaseoHosts(snap.hosts, "worker", "problem")).toHaveLength(0);
  });

  it("resolves all 4 async view states", () => {
    expect(resolveAsyncViewState({ loading: true, data: [] }).status).toBe("loading");
    expect(resolveAsyncViewState({ loading: false, error: "Boom", data: [] }).status).toBe("error");
    expect(resolveAsyncViewState({ loading: false, data: [] }).status).toBe("empty");
    expect(resolveAsyncViewState({ loading: false, data: [1] }).status).toBe("data");
  });
});
