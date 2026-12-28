<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://opengraph.githubassets.com/1/FaserF/ha-paseo" alt="Paseo Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Paseo

<!-- ha-marketplace:exclude-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/FaserF/ha-paseo/ci.yml?label=CI&style=flat-square)](https://github.com/FaserF/ha-paseo/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/github/downloads/FaserF/ha-paseo/latest/paseo.zip?label=Downloads&style=flat-square)](https://github.com/FaserF/ha-paseo/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-paseo?style=flat-square)](https://github.com/FaserF/ha-paseo/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-paseo?style=flat-square)](LICENSE)
[![Home Assistant Marketplace](https://img.shields.io/badge/HA-Marketplace-blue?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-paseo&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=paseo)
[![Documentation](https://img.shields.io/badge/docs-Documentation-blue?style=flat-square)](https://faserf.github.io/ha-paseo/)
<!-- ha-marketplace:exclude-end -->

Home Assistant custom integration for Paseo AI Code Studio & Autonomous Agent Daemon

## 🧭 Quick Links

[📖 Docs](https://faserf.github.io/ha-paseo/) · [🚀 Quickstart](#-quickstart) · [📦 Installation](#-installation) · [🐛 Issues](https://github.com/FaserF/ha-paseo/issues) · [🏠 All HA Projects](https://faserf.github.io/hassio-addons/store/) · [🤝 Contributing](#-contributing) · [❤️ Support](#-support-this-project) · [📄 License](#-license)
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the documentation at **[https://faserf.github.io/ha-paseo/](https://faserf.github.io/ha-paseo/)** — configuration guides, usage examples, and troubleshooting.

[🛡️ Security](https://faserf.github.io/ha-paseo/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Overview

Home Assistant custom integration for Paseo AI Code Studio & Autonomous Agent Daemon

- **Home Assistant Domain:** `paseo` (`local_polling`)

## 📋 Prerequisites

- Home Assistant `2025.1.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace** or copy `custom_components/paseo` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Paseo**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `name` | `config:user, config:reconfigure` | `string/auto` | Instance Name |
| `url` | `config:user, config:reconfigure` | `string/auto` | Daemon URL |
| `api_key` | `config:user, config:reconfigure, config:reauth_confirm` | `string/auto` | Daemon Password / API Key (optional) |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |
| `conversation_model` | `options:init` | `option` | Conversation / Assist Model |
| `prompt` | `options:init` | `option` | Assist System Prompt (Jinja2 templating supported) |
| `ai_task_model` | `options:init, options:ai_models` | `option` | AI Task Model |
| `ai_task_prompt` | `options:init, options:ai_models` | `option` | AI Task System Prompt |
| `workspace` | `options:init, options:workspace` | `option` | Default Workspace Path |
| `auto_accept` | `options:init, options:workspace` | `option` | Autonomous Execution (Auto-accept tool permissions) |
| `emit_lifecycle_events` | `options:init, options:workspace` | `option` | Emit permission & agent lifecycle events |
| `temperature` | `options:init` | `option` | Generation Temperature |
| `top_p` | `options:init` | `option` | Top P |
| `max_tokens` | `options:init` | `option` | Maximum Tokens |
| `poll_interval` | `options:init, options:polling` | `option` | Telemetry Polling Interval (seconds) |
| `auto_sync_integrations` | `options:init, options:workspace` | `option` | Auto-Sync Companion Configs (MCPHub & Antigravity) |
| `mcphub_enabled` | `options:init, options:integrations` | `option` | Enable ha-mcphub Sync |
| `mcphub_url` | `options:init, options:integrations` | `option` | MCPHub API URL |
| `mcphub_api_key` | `options:init, options:integrations` | `option` | MCPHub API Key |
| `agy_enabled` | `options:init, options:integrations` | `option` | Enable Antigravity Headless Sync |
| `agy_url` | `options:init, options:integrations` | `option` | Antigravity Headless Status URL |
| `agy_api_key` | `options:init, options:integrations` | `option` | Antigravity Headless API Token |

## 🔌 Services & Endpoints

**Home Assistant Services:** `paseo.create_agent`, `paseo.execute_task`, `paseo.list_servers`, `paseo.refresh_status`, `paseo.respond_permission`, `paseo.send_prompt`, `paseo.stop_agent`, `paseo.sync_integrations`, `paseo.validate_config`

## 🔌 Integrations & Protocols

| Integration | Protocol | Description |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect to Paseo. Please verify the endpoint URL and port (default: 6767).
- `invalid_auth`: Authentication failed: the Paseo password or bearer token was rejected. Verify the token configured on your Paseo daemon and update it via Reauthenticate or Reconfigure.
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: An unexpected error occurred while communicating with Paseo.

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-paseo** (or add `https://github.com/FaserF/ha-paseo` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`paseo`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://faserf.github.io/hassio-addons/store/](https://faserf.github.io/hassio-addons/store/)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:ecosystem-start -->
## 🌐 FaserF Ecosystem

This integration works together with these FaserF Home Assistant companions (browse all in the **[Unified HA Store](https://faserf.github.io/hassio-addons/store/)**):

| Companion | Type | Links |
| :--- | :--- | :--- |
| **Paseo** — Paseo AI Code Studio app | HA App (Add-on) | [Store Page](https://faserf.github.io/hassio-addons/store/paseo/) · [YAML Configurator](https://faserf.github.io/hassio-addons/demo/?addon=paseo) · [Open in HA](https://my.home-assistant.io/redirect/supervisor_addon/?addon=605cee21_paseo) |

[Store Listing](https://faserf.github.io/hassio-addons/store/ha-paseo/) · [Browse All HA Apps & Integrations](https://faserf.github.io/hassio-addons/store/) · [Optional: HA Sentinel Docs](https://faserf.github.io/ha-sentinel/)
<!-- readme:ecosystem-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-paseo/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
