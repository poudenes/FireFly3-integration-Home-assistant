# Changelog

All notable changes to this project are documented here.
Versions follow [Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

## [2.2.1] - 2026-12-07
### Fixed
- Outdated devices can now be deleted by hand. Devices of accounts, piggy banks or subscriptions that no longer
  exist in Firefly III get a **Delete** button on their device page. Devices of items that still exist,
  and the main "Firefly III" device, stay protected.

## [2.2.0] - 2026-12-06
### Added
- Built-in dashboard cards, loaded automatically by the integration: `custom:firefly-accounts-card`,
  `custom:firefly-piggy-banks-card` and `custom:firefly-subscriptions-card`. They need no button-card,
  work in the visual card editor, support `accent_color` and open the sensor's details on click.
- Piggy banks card: leave out `group` to show all piggy banks. Subscriptions card: `show_later` and `sort_later`.
  Accounts card: `show_iban` and `show_share`.

### Changed
- The button-card YAML in `examples/` is kept as an alternative for people who want to edit the code.

## [2.1.0] - 2026-12-03
### Added
- Piggy bank notes from Firefly III as the `notes` attribute on the *Saved* sensor.
- Piggy bank card: `show_notes` option to show those notes in italics below the amount.

## [2.0.0] - 2026-12-01
### Breaking changes
- All sensors, entity IDs, attributes, status values and device names are now in English.
  Existing entity IDs are renamed automatically on the first start (history is kept); IDs you renamed
  yourself are left alone. Dashboards, automations and templates that use the old names need updating.
  See [Upgrading to 2.0](README.md#upgrading-to-20) for the full mapping.
- Subscription status values: `betaald` → `paid`, `te_laat` → `overdue`, `niet_deze_maand` → `not_this_month`,
  `inactief` → `inactive` (`open` is unchanged).
- Integration name: "Firefly III Overzicht" → "Firefly III Overview".

### Changed
- Example cards rewritten in English with new file names, variables and template name (`firefly_piggy_banks`).
  Dates, numbers and currency now follow the Home Assistant language and the sensors' currency.
- Code comments and log messages in English.

## [1.2.1] - 2026-12-01
### Fixed
- Piggy bank progress (`Voortgang` sensor and the `voortgang` attribute) was empty when Firefly III didn't send a
  percentage, for example when nothing has been saved yet. It's now calculated from the saved amount and the target.

### Examples
- Piggy bank card: falls back to saved ÷ target when no progress is available, instead of showing "geen doel ingesteld".
- Subscriptions card: paid first, then still to pay, each group sorted by name; the *Later* list sorted by name.

## [1.2.0] - 2026-12-01
### Changed
- An empty selection list now means **all** accounts, piggy banks or subscriptions, including ones added
  to Firefly III later. Previously an empty list added none. The setup and Configure screens say so next to each list.
  Upgrading: if you left a list empty on purpose, all items of that type will now appear; tick the ones you want instead.

## [1.1.1] - 2026-11-27
### Changed
- The URL field in the setup screen is no longer pre-filled with the author's server; it now shows example URLs as a hint.
  Existing installations are not affected.

## [1.1.0] - 2026-11-08
### Changed
- Restored the integration code that was in use before the HACS releases (0.2.2, "Firefly III Overzicht").
  Versions 1.0.0 to 1.0.3 accidentally shipped a different implementation with other sensor names,
  which broke existing dashboards. Sensors are again named `sensor.rekening_<name>_saldo`,
  `sensor.spaarpot_<name>_gespaard`, `sensor.abonnement_<name>_status` and so on.
- A token stored as `access_token` by 1.0.x is migrated automatically; if no token is stored,
  Home Assistant asks for a new one.
- Restored the original icon.

## [1.0.3] - 2026-11-08
### Added
- Integration icon in `custom_components/firefly3/brand/` (Firefly III logo), shown from Home Assistant 2026.3.

## [1.0.2] - 2026-11-08
### Fixed
- `KeyError: 'access_token'` on startup for existing installations without a token, or with the token stored under another key.
  A token under an old key is migrated automatically; if it is missing, Home Assistant asks for a new token.
- **Configure** and **Reconfigure** returned a 500 error when no token was stored.

## [1.0.1] - 2026-11-08
### Changed
- Example URLs in the setup screen now use description placeholders (required by hassfest).

## [1.0.0] - 2026-11-08
### Added
- First release: Firefly III accounts, piggy banks and subscriptions as sensors.
- Installation and updates via HACS.
