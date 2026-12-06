# Firefly III for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/poudenes/FireFly3-integration-Home-assistant)](https://github.com/poudenes/FireFly3-integration-Home-assistant/releases)
[![Validate](https://github.com/poudenes/FireFly3-integration-Home-assistant/actions/workflows/validate.yml/badge.svg)](https://github.com/poudenes/FireFly3-integration-Home-assistant/actions/workflows/validate.yml)

A custom Home Assistant integration that brings your [Firefly III](https://www.firefly-iii.org/) **accounts**,
**piggy banks** and **subscriptions (bills)** into Home Assistant as sensors, so you can build dashboards
and automations around your personal finances.

- Read-only: the integration never changes anything in Firefly III, and it doesn't import individual transactions.
- You choose exactly which accounts, piggy banks and subscriptions become sensors.
- Subscriptions get a monthly status: paid, open, overdue or not due this month.
- Comes with its own dashboard cards, no extra plugins needed (see [Dashboard cards](#dashboard-cards)).

> **Upgrading from 1.x?** Version 2.0 renamed all sensors, attributes and status values from Dutch to English.
> See [Upgrading to 2.0](#upgrading-to-20).

## Requirements
- Home Assistant 2024.12 or newer (the integration icon shows from 2026.3).
- A Firefly III server reachable from Home Assistant, with API access.
- A Firefly III **Personal Access Token**.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=poudenes&repository=FireFly3-integration-Home-assistant&category=integration)

1. In HACS, open ⋮ → **Custom repositories**.
2. Add `https://github.com/poudenes/FireFly3-integration-Home-assistant` with type **Integration**.
3. Search for **Firefly III** in HACS, click **Download** and restart Home Assistant.

New versions then show up as updates in HACS and under **Settings → Updates**.

### Manual
1. Download `firefly3.zip` from the [latest release](https://github.com/poudenes/FireFly3-integration-Home-assistant/releases/latest).
2. Extract it to `/config/custom_components/firefly3/` in Home Assistant.
3. Restart Home Assistant.

## Configuration

### 1. Create a token in Firefly III
In Firefly III, go to **Options → Profile → OAuth → Personal Access Tokens → Create new token**.
Copy the token right away: Firefly III shows it only once.

### 2. Add the integration
Go to **Settings → Devices & services → Add integration** and search for **Firefly III**.

1. Enter the URL of your Firefly III server (for example `http://192.168.1.10:8080` or
   `https://firefly.example.com`, without `/api`) and the token.
   Turn off **Verify SSL certificate** if your server uses a self-signed certificate.
2. Tick the accounts, piggy banks and subscriptions you want in Home Assistant.
   **Leave a list empty to include all items of that type**, including ones you add to Firefly III later.

### Changing settings later
- **Configure** on the integration: change the selection and the update interval (default 15 minutes).
  Items you untick are removed from Home Assistant automatically. An empty list means "all".
- When the token expires or is revoked, Home Assistant shows a repair notification asking for a new token.
- To change the URL or the SSL setting, remove the integration and add it again.

## Sensors
Every selected item becomes a device with one or more sensors. Entity IDs follow the pattern
`sensor.<device name>_<sensor name>`, for example `sensor.account_checking_balance`.

| Device | Sensors | Example entity ID |
|---|---|---|
| Firefly III | Total balance (active accounts that count towards net worth) | `sensor.firefly_iii_total_balance` |
| Account *name* | Balance | `sensor.account_<name>_balance` |
| Piggy bank *name* | Saved, Target, Left to save, Progress (%) | `sensor.piggy_bank_<name>_saved` |
| Subscription *name* | Status, Expected date, Paid on, Amount paid, Expected amount | `sensor.subscription_<name>_status` |

### Subscription status values
| State | Meaning |
|---|---|
| `paid` | Paid this month |
| `open` | Due later this month, not paid yet |
| `overdue` | Expected date has passed this month, not paid yet |
| `not_this_month` | Not due this month |
| `inactive` | Subscription is inactive in Firefly III |

In the Home Assistant UI these states are shown translated (English and Dutch are included).

### Attributes
| Sensor | Attributes |
|---|---|
| Total balance | `per_currency`, `account_count`, `period_start`, `period_end` |
| Balance | `iban`, `account_number`, `role`, `active`, `include_net_worth`, `balance_date` |
| Saved | `target`, `progress` (%), `group` (Firefly III group), `accounts` (linked accounts), `start_date`, `target_date`, `active`, `notes` |
| Status | `expected_date`, `next_expected_date`, `paid_on`, `amount_paid`, `payments_this_month`, `amount_min`, `amount_max`, `currency`, `frequency`, `group`, `period_start`, `period_end` |

When Firefly III doesn't send a piggy bank's progress (for example when nothing has been saved yet),
the integration calculates it from the saved amount and the target.

The domain is `firefly3`, deliberately different from Home Assistant's built-in `firefly_iii`
integration, so both can be installed side by side.

## Dashboard cards
The integration ships its own dashboard cards. They load automatically after installing and restarting:
you don't need to add resources or install other plugins such as button-card.

On a dashboard click ✏️ → **Add card** and search for **Firefly III**, or add them in YAML:

| Card | Type |
|---|---|
| Accounts | `custom:firefly-accounts-card` |
| Piggy banks | `custom:firefly-piggy-banks-card` |
| Subscriptions | `custom:firefly-subscriptions-card` |

All cards can be set up in the visual editor. Dates, numbers and currency follow your Home Assistant language
and the currency of your sensors. Click a row to open the sensor's details.

The cards find sensors by their entity ID, so don't rename the sensors. Renaming the *devices* is fine:
the cards show the device name.

### Options for every card
| Option | Default | Meaning |
|---|---|---|
| `title` | – | Title at the top of the card. |
| `accent_color` | `#4ECDC4` | Accent colour, see below. |

### Accent colour
`accent_color` is the same option the [Hevy to HA](https://github.com/poudenes/Hevy-To-HA) cards use, so both
sets can share one look. It colours the totals and highlights, and gives the card a soft glow from the top-right
corner that fades to the left. Any CSS colour works, such as `'rgb(77, 34, 179)'`, `'#FF7A59'` or `'var(--primary-color)'`.

The red-to-green colours of the piggy bank progress and the status colours of subscriptions don't change with the accent.

### Accounts – `custom:firefly-accounts-card`
```yaml
type: custom:firefly-accounts-card
title: Accounts
accent_color: 'rgb(77, 34, 179)'
```
- **Shows:** the total balance (red when negative), then every account with its initial, name,
  the last 4 digits of the IBAN and its balance. A bar shows each account's share of the positive total.
- **Reads:** all `sensor.account_*_balance` sensors of this integration and their `iban` attribute.
- **Sorting:** highest balance first. Negative balances are red and have no bar.

| Option | Default | Meaning |
|---|---|---|
| `show_iban` | `true` | Show the last 4 digits of the IBAN. |
| `show_share` | `true` | Show the share bar below each account. |

### Piggy banks – `custom:firefly-piggy-banks-card`
Add one card per piggy bank group in Firefly III, or leave out `group` for one card with all piggy banks.
```yaml
type: custom:firefly-piggy-banks-card
title: Fixed costs
group: Fixed costs
show_notes: true
exclude_from_total:
  - Groceries
```
- **Shows:** the total saved, "of … · …%" with a progress bar towards the combined target, then a divider,
  then per piggy bank the amount / target with its own bar and percentage. The percentage and the bars change
  colour smoothly from red (0%) via orange and yellow to green (100%). Piggy banks without a target show
  "/ —" and "no target set".
- **Reads:** `sensor.piggy_bank_*_saved` and the attributes `group`, `target`, `progress` and `notes`.
- **Sorting:** highest progress first; piggy banks without a target last.

| Option | Default | Meaning |
|---|---|---|
| `group` | all | Group name exactly as in Firefly III (case-sensitive). Piggy banks without a group count as `Other`. |
| `show_progress` | `true` | Show a progress bar per piggy bank. |
| `show_header` | `false` | Show a grey line "*group* · N piggy banks" above the total. |
| `show_notes` | `false` | Show the piggy bank's notes from Firefly III in italics below the amount. |
| `exclude_from_total` | `[]` | Piggy bank names (without the "Piggy bank " prefix) that are listed but left out of the total and target. |

**Seeing "No piggy banks found in group …"?** The group name doesn't match exactly, or those piggy banks
aren't selected under **Configure**.

### Subscriptions – `custom:firefly-subscriptions-card`
```yaml
type: custom:firefly-subscriptions-card
title: Monthly expenses
```
- **Shows:** the amount still to pay this month, "… paid of …" with a progress bar, a red badge when
  something is overdue, and a divider. Below that, two lists:
  - **This month:** subscriptions that are paid, open or overdue, with a date tile
    (payment date when paid, otherwise the expected date), name, amount and a coloured label.
  - **Later:** subscriptions not due this month (dimmed).
- **Reads:** `sensor.subscription_*_status` and the attributes `amount_min`, `amount_max`,
  `amount_paid`, `paid_on`, `expected_date` and `currency`. Inactive subscriptions are skipped.
- **Sorting:** paid subscriptions first, then the ones still to pay, each group by name.
- **Amounts:** the actual amount paid when paid; otherwise the average of the minimum and maximum amount.

| Option | Default | Meaning |
|---|---|---|
| `show_later` | `true` | Show the *Later* list. |
| `sort_later` | `name` | Sort the *Later* list by `name` or by expected `date`. |

### button-card and Markdown versions
The [`examples/`](examples) folder still has the older YAML versions of these cards. They need
[button-card](https://github.com/custom-cards/button-card) and are useful if you want to change the code yourself.
[`accounts-markdown-card.yaml`](examples/accounts-markdown-card.yaml) is a simple *Account | Balance* table
in a standard Markdown card.

### Cards not showing up?
- Restart Home Assistant after installing or updating, then reload the browser (on the app: clear the frontend cache).
- The browser console should show `FIREFLY-CARDS v…`. If it doesn't, add `/firefly3/firefly-cards.js`
  as a JavaScript module under **Settings → Dashboards → ⋮ → Resources**.

## Upgrading to 2.0
Version 2.0 renamed everything from Dutch to English. On the first start after updating, the integration
**renames existing entity IDs automatically** and keeps their history. Entity IDs you renamed yourself are
left alone, and so is any ID whose new name is already taken (a warning appears in the log).

| Before (1.x) | After (2.0) |
|---|---|
| `sensor.firefly_iii_totaal_saldo` | `sensor.firefly_iii_total_balance` |
| `sensor.rekening_<name>_saldo` | `sensor.account_<name>_balance` |
| `sensor.spaarpot_<name>_gespaard` / `_doel` / `_nog_te_sparen` / `_voortgang` | `sensor.piggy_bank_<name>_saved` / `_target` / `_left_to_save` / `_progress` |
| `sensor.abonnement_<name>_status` / `_verwachte_datum` / `_betaald_op` / `_betaald_bedrag` / `_verwacht_bedrag` | `sensor.subscription_<name>_status` / `_expected_date` / `_paid_on` / `_amount_paid` / `_expected_amount` |
| Status `betaald` / `open` / `te_laat` / `niet_deze_maand` / `inactief` | `paid` / `open` / `overdue` / `not_this_month` / `inactive` |
| Attributes such as `doel`, `voortgang`, `groep`, `betaald_op`, `verwachte_datum` | `target`, `progress`, `group`, `paid_on`, `expected_date` (see [Attributes](#attributes)) |
| Device names "Rekening …", "Spaarpot …", "Abonnement …" | "Account …", "Piggy bank …", "Subscription …" |

What you need to update yourself:
- **Dashboards:** replace the cards with the built-in cards (see [Dashboard cards](#dashboard-cards)) or the new versions from [`examples/`](examples). Old cards look for the Dutch names.
- **Automations, scripts and templates** that use the old status values or attribute names.
- If you used `device_attr(..., 'name')` or the device name in templates: the prefix is now English.

## Troubleshooting
- **Cannot connect:** check that Home Assistant can reach the URL, and turn off SSL verification for self-signed certificates.
- **Invalid token:** create a new Personal Access Token in Firefly III.
- **Debug logging:** add this to `configuration.yaml` and restart:
  ```yaml
  logger:
    logs:
      custom_components.firefly3: debug
  ```
- Found a bug? [Open an issue](https://github.com/poudenes/FireFly3-integration-Home-assistant/issues)
  and include your versions and the log lines for `firefly3`.

## Releasing (maintainers)
Versions follow [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).
1. Bump `version` in `custom_components/firefly3/manifest.json`.
2. Add an entry to `CHANGELOG.md`.
3. Commit and push to `main`.

The **Release** workflow then creates the tag `vX.Y.Z` and a GitHub release with `firefly3.zip`,
which HACS offers as an update. Versions such as `1.2.0b1` are published as pre-releases.

## License
MIT – see [LICENSE](LICENSE).

Firefly III is a project by James Cole; this integration is not affiliated with it.
