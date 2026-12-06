"""Constants for Firefly III Overview."""

DOMAIN = "firefly3"

CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 15  # minutes

MANUFACTURER = "Firefly III"

SUBSCRIPTION_STATES = ["paid", "open", "overdue", "not_this_month", "inactive"]

CONF_ACCOUNTS = "accounts"
CONF_PIGGY_BANKS = "piggy_banks"
CONF_BILLS = "bills"

# Other keys the token may be stored under (for example by version 1.0.x).
LEGACY_TOKEN_KEYS = ("access_token", "token", "api_key", "personal_access_token")

# Bundled Lovelace cards, served at /firefly3/firefly-cards.js
FRONTEND_URL_BASE = f"/{DOMAIN}"
FRONTEND_CARDS_FILE = "firefly-cards.js"
