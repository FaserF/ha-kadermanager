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
## 📖 Documentation & Guides

> Browse the interactive documentation UI at **[https://faserf.github.io/ha-kadermanager/](https://faserf.github.io/ha-kadermanager/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-kadermanager/security/)
<!-- readme:docs-end -->

<!-- readme:custom-start -->
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-kadermanager/latest/kadermanager.zip?label=Downloads%20(Current%20release)&style=for-the-badge)](https://github.com/FaserF/ha-kadermanager/releases)
<!-- ha-marketplace:exclude-end -->

# Kadermanager Home Assistant Integration ⚽

The `kadermanager` integration retrieves event and participant information from [Kadermanager](https://kadermanager.de/).

<img src="https://assets1.nimenhuuto.com/assets/logos/kadermanager.de/logo_h128-9f99c175236041ce4e42e770ed364faad6945c046539b14d1828720df6baa426.png" alt="Kadermanager" width="300px">
<img src="images/sensor.png" alt="Kadermanager Sensor" width="300px">

---

## ❤️ Support This Project

> I maintain this integration in my **free time alongside my regular job** — bug hunting, new features, and testing on real hardware. Test devices cost money, and every donation helps me stay independent and free up more time for open-source work.
>
> Donations are completely voluntary — but the more support I receive, the less I depend on other income sources and the more time I can realistically invest into these GitHub projects. 💪

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;

</div>

---

## 🔌 Recommended Hardware & Ecosystem Links

| Device / Service | Integration Use Case | Link |
| :--- | :--- | :--- |
| **Trade Republic (Zinsen & kostenlose ETF-Sparpläne)** | Kompatibel mit Home Assistant Depot- & Cashflow-Sensoren | [Offizielle Geräte-Seite →](https://fabiseitz.de/go/tr) |
| **Finanzfluss Copilot Dashboard** | Automatische Konto-, Depot- & Freistellungsauftrag-Synchronisation | [Offizielle Geräte-Seite →](https://fabiseitz.de/go/finanzfluss) |

---

## Features ✨

- **Smart Dynamic Interval**: Intelligently scales update frequency based on event proximity (e.g. 30min during games, 12h when idle) to maximize data freshness while protecting your IP.
- **Force Update**: Manual override to bypass all back-offs and jitter for an immediate refresh.
- **Event Tracking**: See upcoming games/trainings, dates, and locations.
- **Participation Stats**: Monitor how many people accepted or declined.
- **Comments**: View latest comments on events.
- **Modern Communication**: Uses asynchronous `aiohttp` and browsers-like headers to blend in and avoid blocking.
- **Persistent Sessions**: Maintains login state across updates to minimize redundant authentication.
- **Persistence & Survival**: Caches data locally to survive Home Assistant restarts and temporary IP bans.
- **Bot Protection**: Implements automated back-off, randomized jitter, and rotated User-Agents to mimic human behavior.
- **Self-Repair**: Automatically detects persistent failures (>24h) and creates a generic Repair issue in Home Assistant.

> [!TIP]
> **Smart Dynamic Interval Logic**:
>
> - **Active Phase**: During and up to 3h after event start -> **30 min** updates (catches live updates & comments).
> - **Recap Phase**: 3h to 6h after event start -> **2h** updates.
> - **Proximity Phase**: Within 24h before event -> **60 min** updates.
> - **Idle Phase**: Otherwise -> **12h** updates.

<!-- -->

> [!WARNING]
> **Softbans & Scraping Policy**: Since this integration uses web scraping, it is subject to the website's anti-bot measures. To ensure long-term stability and avoid permanent IP bans, the minimum update interval is generally enforced at **60 minutes** unless using the Smart Interval feature or manual Force Update.

<!-- ha-marketplace:exclude-start -->
## Installation 🛠️

### 1. Using Home Assistant Marketplace (fka HACS) (Recommended)

This integration works as a **Custom Repository** in Home Assistant Marketplace (fka HACS).

1.  Open Home Assistant Marketplace (fka HACS).
2.  Add Custom Repository: `https://github.com/FaserF/ha-kadermanager` (Category: Integration).
3.  Click **Download**.
4.  Restart Home Assistant.


### 2. Manual Installation

1.  Download the latest [Release](https://github.com/FaserF/ha-kadermanager/releases/latest).
2.  Extract the ZIP file.
3.  Copy the `kadermanager` folder to `<config>/custom_components/`.
4.  Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration ⚙️

1.  Go to **Settings** -> **Devices & Services**.
2.  Click **Add Integration**.
3.  Search for "Kadermanager".


### Configuration Variables

- **Team Name**: Your subdomain (e.g., `teamname` for `teamname.kadermanager.de`).
- **Username/Password**: (Optional) Providing credentials allows the integration to log in and fetch non-public events/details.
- **Additional Settings**: Smart update interval, manual force update, event limits, comment fetching.

## Sensor Attributes

The data is being refreshed every 60 minutes by default.

### General attributes

- events:
  - original_date: Displays the Date and Time for the event
  - comments: Displays event specific comments (author, text)
  - date: extracted date (ISO format)
  - time: extracted time
  - in_count: Current count of people in for the event
  - title: Event title
  - type: Event type (Training/Spiel/Sonstiges)
  - link: Link to the event
  - location: Location of the event

### Attributes available with public events

If your events are public, the following data can also be fetched:

- events:
  - players:
    - accepted_players: Players that accepted
    - declined_players: Players that declined
    - no_response_players: Players that gave no response

## Troubleshooting ⚠️

### Status "Unknown"

If the sensor status shows "Unknown":

1.  **Check Team Name**: Ensure your team name corresponds exactly to the subdomain (e.g., `https://myteam.kadermanager.de` -> `myteam`).
2.  **Access/Login**: Ensure your "Events" page allows public viewing OR that you have provided valid username/password in the configuration. The integration attempts to log in if credentials are provided.
3.  **Logs**: Enable debug logging to see what the scraper is receiving.

```yaml
logger:
    logs:
        custom_components.kadermanager: debug
```

## Automation Examples 🤖

<details>
<summary><b>📅 Reminder: Upcoming Event (2 days before)</b></summary>

Send a notification 48 hours before the next event starts.

```yaml
automation:
  - alias: "Kadermanager Reminder - 2 Days Warning"
    trigger:
      - platform: template
        value_template: >
          {% set events = state_attr('sensor.kadermanager_teamname', 'events') %}
          {% if events and events | count > 0 %}
            {{ as_timestamp(events[0].date) - as_timestamp(now()) <= 2 * 24 * 3600 }}
          {% else %}
            false
          {% endif %}
    action:
      - service: notify.notify
        data:
          title: "Upcoming Event"
          message: >
            {% set event = state_attr('sensor.kadermanager_teamname', 'events')[0] %}
            Next Event: {{ event.title }}
            Date: {{ event.original_date }}
            Participants: {{ event.in_count }}
```

</details>

<details>
<summary><b>⚠️ Alert: Low Participation Count</b></summary>

Warn if less than 6 players are signed up 24 hours before a game.

```yaml
automation:
  - alias: "Kadermanager - Low Participation Warning"
    trigger:
      - platform: template
        value_template: >
          {% set events = state_attr('sensor.kadermanager_teamname', 'events') %}
          {% if events and events | count > 0 %}
            {{ as_timestamp(events[0].date) - as_timestamp(now()) < 24 * 3600 }}
          {% else %}
            false
          {% endif %}
    condition:
      # Check it is a Game ("Spiel") and count is low
      - condition: template
        value_template: >
          {% set events = state_attr('sensor.kadermanager_teamname', 'events') %}
          {{ events and events | count > 0 and events[0].type == 'Spiel' and events[0].in_count | int(0) < 6 }}
    action:
      - service: notify.notify
        data:
          title: "Low Player Count!"
          message: >
            {% set event = state_attr('sensor.kadermanager_teamname', 'events')[0] %}
            Warning: Only {{ event.in_count }} players for tomorrow's game!
```

</details>

<details>
<summary><b>💬 Notification: New Comment Posted</b></summary>

Get notified when a teammate writes a new comment.

```yaml
automation:
  - alias: "Notification on New Comment"
    trigger:
      - platform: state
        entity_id: sensor.kadermanager_teamname
    condition:
      - condition: template
        value_template: >
          {% set old_events = trigger.from_state.attributes.events if trigger.from_state and trigger.from_state.attributes.events else [] %}
          {% set new_events = trigger.to_state.attributes.events if trigger.to_state and trigger.to_state.attributes.events else [] %}
          {% if old_events | count > 0 and new_events | count > 0 %}
            {{ new_events[0].comments | length > old_events[0].comments | length }}
          {% else %}
            false
          {% endif %}
    action:
      - service: notify.notify
        data:
          message: >
            {% set event = state_attr('sensor.kadermanager_teamname', 'events')[0] %}
            New comment by {{ event.comments[0].author }}:
            {{ event.comments[0].text }}
```

</details>

<details>
<summary><b>🏟️ Announcement: Game Day!</b></summary>

Send a morning briefing if a game is scheduled for today.

```yaml
automation:
  - alias: "Kadermanager - Game Day"
    trigger:
      - platform: time
        at: "08:00:00"
    condition:
      - condition: template
        value_template: >
          {% set events = state_attr('sensor.kadermanager_teamname', 'events') %}
          {{ events and events | count > 0 and events[0].date == now().strftime('%Y-%m-%d') and events[0].type == 'Spiel' }}
    action:
      - service: notify.notify
        data:
          title: "Matchday!"
          message: >
            {% set event = state_attr('sensor.kadermanager_teamname', 'events')[0] %}
            Ready for the game against {{ event.title }} today at {{ event.time }}?
```

</details>

## Bug reporting

Open an issue over at [github issues](https://github.com/FaserF/ha-kadermanager/issues). Please prefer sending over a log with debugging enabled.

To enable debugging enter the following in your configuration.yaml

```yaml
logger:
    logs:
        custom_components.kadermanager: debug
```

You can then find the log in the HA settings -> System -> Logs -> Enter "kadermanager" in the search bar -> "Load full logs"

## Thanks to

Thanks to Kadermanager for their great free software!
The data is coming from the [kadermanager.de](https://kadermanager.de/) website.
<!-- readme:custom-end -->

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

More sponsorship options: [https://fabiseitz.de/sponsor.html](https://fabiseitz.de/sponsor.html)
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
