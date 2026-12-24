<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=Kadermanager&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=HA%20Kadermanager%20integration%2C%20to%20view%20Kadermanager%20events&descAlignY=68&descSize=18" alt="Kadermanager Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Kadermanager

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-kadermanager/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-kadermanager/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-kadermanager/latest/kadermanager.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-kadermanager/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-kadermanager?style=flat-square)](https://github.com/FaserF/ha-kadermanager/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-kadermanager.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-kadermanager&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=kadermanager)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-kadermanager/)
<!-- ha-marketplace:exclude-end -->

HA Kadermanager integration, to view Kadermanager events

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-kadermanager/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-kadermanager/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the website & interactive documentation at **[https://faserf.github.io/ha-kadermanager/](https://faserf.github.io/ha-kadermanager/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-kadermanager/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Architecture Overview

HA Kadermanager integration, to view Kadermanager events (`v1.6.2-dev0`)

- **Type:** `ha-integration`
- **Repository:** `https://github.com/FaserF/ha-kadermanager`
- **HA Domain:** `kadermanager` (`cloud_polling`)
- **Detected CLI Flags:** 3 option(s)

## 📋 Prerequisites

- Home Assistant `2026.11.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace (fka HACS)** or copy `custom_components/kadermanager` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Kadermanager**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `teamname` | `config:user, options:init` | `string/auto` | Team Name |
| `username` | `config:user, options:init` | `string/auto` | Username (Email) for Sign in |
| `password` | `config:user, options:init` | `string/auto` | Password for Sign in |
| `event_limit` | `config:user, options:init` | `string/auto` | Limit of events being fetched |
| `fetch_player_info` | `config:user, options:init` | `string/auto` | Fetch player informations like attendees, people who declined the event |
| `fetch_comments` | `config:user, options:init` | `string/auto` | Fetch comments for events |
| `update_interval` | `config:user, options:init` | `string/auto` | Update Interval (minutes) |
| `dynamic_interval` | `config:user, options:init` | `string/auto` | Smart dynamic interval (Frequent updates during/after events, otherwise rare) |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |
| `force_update` | `options:init` | `option` | Force update now (once) |

## 🔗 Automatic FaserF Ecosystem Connectors

| Connector | Protocol | Integration |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect. Check Team Name.
- `invalid_auth`: Invalid authentication.
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: Unknown Error

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-kadermanager** (or add `https://github.com/FaserF/ha-kadermanager` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`kadermanager`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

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
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-kadermanager/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
