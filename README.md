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
- Comes with ready-made dashboard cards (see [Dashboard cards](#dashboard-cards)).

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
Ready-made cards are in the [`examples/`](examples) folder. Most of them need
[button-card](https://github.com/custom-cards/button-card) (install it via HACS → **Frontend**).
Dates, numbers and currency follow your Home Assistant language and the currency of your sensors.

The cards find sensors by their entity ID, so don't rename the sensors. Renaming the *devices* is fine:
the cards show the device name.

### Accent colour
The button-cards (1–3) have an `accent_color` variable, the same option the
[Hevy to HA](https://github.com/poudenes/Hevy-To-HA) cards use, so both sets can share one look.
It colours the totals and highlights, and gives the card a soft glow from the top-right corner that fades to the left.
The default is `#4ECDC4`; any CSS colour works:

```yaml
variables:
  accent_color: 'rgb(77, 34, 179)'   # or '#FF7A59', 'var(--primary-color)', …
```

The red-to-green colours of the piggy bank progress and the status colours of subscriptions don't change with the accent.

### 1. Accounts – [`accounts-card.yaml`](examples/accounts-card.yaml)
- **Shows:** the total balance (red when negative), then every account with its initial, name,
  the last 4 digits of the IBAN and its balance. A bar shows each account's share of the positive total.
- **Reads:** all `sensor.account_*_balance` sensors of this integration and their `iban` attribute.
- **Sorting:** highest balance first. Negative balances are red and have no bar.
- **Setup:** none. New accounts appear automatically.

### 2. Piggy banks per group – [`piggy-banks-template.yaml`](examples/piggy-banks-template.yaml) + [`piggy-banks-card.yaml`](examples/piggy-banks-card.yaml)
One card you reuse for each piggy bank group in Firefly III. The code lives in a single button-card
template, and each card only sets the group.

- **Shows:** the total saved, "of … · …%" with a progress bar towards the combined target, then a divider,
  then per piggy bank the amount / target with its own bar and percentage. The percentage and the bars change
  colour smoothly from red (0%) via orange and yellow to green (100%). Piggy banks without a target show
  "/ —" and "no target set".
- **Reads:** `sensor.piggy_bank_*_saved` and the attributes `group`, `target` and `progress`.
- **Sorting:** highest progress first; piggy banks without a target last.
- **Install:**
  1. Open your dashboard → ✏️ → ⋮ → **Raw configuration editor**.
  2. Paste the `button_card_templates:` block from `piggy-banks-template.yaml` at the very top, at the same level as `views:`.
  3. Add one card per group, as in `piggy-banks-card.yaml`.
- **Variables:**

  | Variable | Default | Meaning |
  |---|---|---|
  | `group` | `Other` | Group name exactly as in Firefly III (case-sensitive). Piggy banks without a group count as `Other`. |
  | `show_progress` | `true` | Show a progress bar per piggy bank. |
  | `show_header` | `false` | Show a grey line "*group* · N piggy banks" above the total. |
  | `exclude_from_total` | `[]` | Piggy bank names (without the "Piggy bank " prefix) that are listed but left out of the total and target. |
  | `show_notes` | `false` | Show the piggy bank's notes from Firefly III in italics below the amount. |
  | `accent_color` | `#4ECDC4` | Accent colour for the total and the background glow (see [Accent colour](#accent-colour)). |

- **Seeing "No piggy banks found in group …"?** The group name doesn't match exactly, or those piggy banks
  aren't selected under **Configure**.

### 3. Monthly subscriptions – [`subscriptions-card.yaml`](examples/subscriptions-card.yaml)
- **Shows:** the amount still to pay this month, "… paid of …" with a progress bar, a red badge when
  something is overdue, and a divider. Below that, two lists:
  - **This month:** subscriptions that are paid, open or overdue, with a date tile
    (payment date when paid, otherwise the expected date), name, amount and a coloured label.
  - **Later:** subscriptions not due this month (dimmed).
- **Reads:** `sensor.subscription_*_status` and the attributes `amount_min`, `amount_max`,
  `amount_paid`, `paid_on`, `expected_date` and `currency`. Inactive subscriptions are skipped.
- **Sorting:** paid subscriptions first, then the ones still to pay, each group by name.
  The *Later* list is sorted by name.
- **Amounts:** the actual amount paid when paid; otherwise the average of the minimum and maximum amount.
- **Colours:** change them in the `stat` block at the top of the code.

### 4. Accounts as a table – [`accounts-markdown-card.yaml`](examples/accounts-markdown-card.yaml)
- **Shows:** a simple *Account | Balance* table with a total row; negative balances in red.
- **Reads:** the same `sensor.account_*_balance` sensors as card 1, via `integration_entities('firefly3')`.
- **Why use it:** it's a standard Markdown card, so it doesn't need button-card.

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
- **Dashboards:** replace the cards with the new versions from [`examples/`](examples). Old cards look for the Dutch names.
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
