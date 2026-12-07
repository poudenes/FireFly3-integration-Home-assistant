/*!
 * Firefly III Cards for Home Assistant
 * Lovelace cards for the Firefly III Overview integration:
 *   custom:firefly-accounts-card
 *   custom:firefly-piggy-banks-card
 *   custom:firefly-subscriptions-card
 * Bundled with the integration: https://github.com/poudenes/FireFly3-integration-Home-assistant
 * No other frontend plugins (such as button-card) are needed.
 */
const VERSION = "2.2.1";
const DOCS = "https://github.com/poudenes/FireFly3-integration-Home-assistant";
const DEFAULT_ACCENT = "#4ECDC4";

/* ------------------------------------------------------------------ helpers */

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/* Red (0%) via orange and yellow to green (100%). */
const pctColour = (p) => `hsl(${Math.round(Math.max(0, Math.min(100, p)) * 1.2)}, 75%, 50%)`;
const pctGradient = (p) => {
  const hue = Math.round(Math.max(0, Math.min(100, p)) * 1.2);
  return `linear-gradient(90deg, hsl(${hue}, 75%, 45%), hsl(${hue}, 75%, 55%))`;
};

/* ------------------------------------------------------------- shared styles */

const BASE_CSS = `
  :host {
    --ff-accent: ${DEFAULT_ACCENT};
    --ff-accent-2: color-mix(in srgb, var(--ff-accent) 80%, black);
    --ff-text: #F8F9FA;
    --ff-muted: #ADB5BD;
    --ff-faint: #6C757D;
    --ff-track: #2B3035;
    --ff-divider: #3A4046;
    --ff-negative: #E53935;
    display: block;
  }
  * { box-sizing: border-box; }
  ha-card {
    padding: 18px;
    overflow: hidden;
    color: var(--ff-text);
    background-image: radial-gradient(560px 340px at 100% 0%, color-mix(in srgb, var(--ff-accent) 14%, transparent), transparent 70%);
  }
  .title { font-size: 16px; font-weight: 600; margin-bottom: 12px; color: var(--ff-text); }
  .total { color: var(--ff-accent); font-size: 18px; font-weight: 700; }
  .total.neg { color: var(--ff-negative); }
  .sub { color: var(--ff-muted); font-size: 12px; margin: 2px 0 8px; }
  .faint { color: var(--ff-faint); font-size: 11px; }
  .track { height: 6px; background: var(--ff-track); border-radius: 3px; overflow: hidden; }
  .track > div { height: 100%; border-radius: inherit; }
  .divider { height: 2px; background: var(--ff-divider); }
  .row { padding: 7px 0; }
  .row:not(:last-child) { border-bottom: 1px solid var(--ff-track); }
  .name { color: var(--ff-text); font-size: 13px; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .empty { color: var(--ff-faint); font-size: 13px; }
  .clickable { cursor: pointer; }
`;

/* -------------------------------------------------------------- base class */

class FireflyBaseCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._sig = null;
  }

  static get defaults() { return {}; }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { ...this.constructor.defaults, ...config };
    this._sig = null;
    this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  get hass() { return this._hass; }

  get _lang() { return this._hass?.locale?.language || this._hass?.language || "en"; }

  /* Firefly III sensors whose entity ID starts with prefix and ends with suffix. */
  _sensors(prefix, suffix) {
    const out = [];
    for (const [id, s] of Object.entries(this._hass.states)) {
      if (!id.startsWith(prefix) || !id.endsWith(suffix)) continue;
      const reg = this._hass.entities?.[id];
      if (!reg || reg.platform !== "firefly3") continue;
      const dev = reg.device_id ? this._hass.devices?.[reg.device_id] : null;
      out.push({ id, s, name: (dev && (dev.name_by_user || dev.name)) || s.attributes.friendly_name || id });
    }
    return out;
  }

  _money(v, currency) {
    try {
      return (parseFloat(v) || 0).toLocaleString(this._lang, { style: "currency", currency: currency || "EUR" });
    } catch (e) {
      return `${(parseFloat(v) || 0).toLocaleString(this._lang, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${esc(currency)}`;
    }
  }

  /* Re-render only when one of the card's sensors changed. */
  _signature() {
    const parts = [this._lang];
    for (const [id, s] of Object.entries(this._hass.states)) {
      if (this._watch(id)) parts.push(id, s.last_updated);
    }
    return parts.join("|");
  }

  _watch() { return false; }

  _update() {
    if (!this._config || !this._hass) return;
    const sig = this._signature();
    if (sig === this._sig) return;
    this._sig = sig;
    const accent = this._config.accent_color;
    this.shadowRoot.innerHTML = `
      <style>${BASE_CSS}${this.constructor.css || ""}
      ${accent ? `:host { --ff-accent: ${esc(accent)}; }` : ""}
      </style>
      <ha-card>
        ${this._config.title ? `<div class="title">${esc(this._config.title)}</div>` : ""}
        ${this._body()}
      </ha-card>`;
    this.shadowRoot.querySelectorAll("[data-entity]").forEach((el) =>
      el.addEventListener("click", () =>
        this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: el.dataset.entity } }))
      )
    );
  }

  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
}

const ACCENT_FIELD = { name: "accent_color", selector: { text: {} } };
const TITLE_FIELD = { name: "title", selector: { text: {} } };

/* ============================================================ ACCOUNTS CARD */

class FireflyAccountsCard extends FireflyBaseCard {
  static get defaults() { return { show_iban: true, show_share: true }; }
  static getStubConfig() { return { title: "Accounts" }; }
  static getConfigForm() {
    return {
      schema: [
        TITLE_FIELD,
        ACCENT_FIELD,
        { type: "grid", name: "", schema: [
          { name: "show_iban", selector: { boolean: {} } },
          { name: "show_share", selector: { boolean: {} } },
        ] },
      ],
      computeLabel: (s) => ({ title: "Title", accent_color: "Accent colour (CSS, e.g. rgb(77, 34, 179))", show_iban: "Show last 4 digits of IBAN", show_share: "Show share bars" })[s.name],
    };
  }

  static get css() {
    return `
      .acc { display: flex; align-items: center; gap: 10px; }
      .initial { width: 30px; height: 30px; flex-shrink: 0; border-radius: 50%; background: var(--ff-track); color: var(--ff-accent);
        font-size: 13px; font-weight: 700; display: flex; align-items: center; justify-content: center; }
      .initial.neg, .amount.neg { color: var(--ff-negative); }
      .amount { flex-shrink: 0; text-align: right; color: var(--ff-text); font-size: 13px; font-weight: 600; white-space: nowrap; }
      .iban { color: var(--ff-faint); font-size: 11px; letter-spacing: .5px; }
      .share { height: 4px; background: var(--ff-track); border-radius: 2px; overflow: hidden; margin: 6px 0 0 40px; }
      .share > div { height: 100%; border-radius: 2px; background: linear-gradient(90deg, var(--ff-accent), var(--ff-accent-2)); }
    `;
  }

  _watch(id) { return id.startsWith("sensor.account_") && id.endsWith("_balance"); }

  _body() {
    let currency = "EUR";
    let sum = 0;
    const rows = [];
    for (const { id, s, name } of this._sensors("sensor.account_", "_balance")) {
      if (s.state === "unavailable" || s.state === "unknown") continue;
      if (s.attributes.unit_of_measurement) currency = s.attributes.unit_of_measurement;
      const iban = String(s.attributes.iban || "").replace(/\s/g, "");
      const balance = parseFloat(s.state) || 0;
      rows.push({ id, name: name.replace(/^Account /, ""), balance, iban: iban ? `•••• ${iban.slice(-4)}` : "" });
      sum += balance;
    }
    if (!rows.length) return `<div class="empty">No accounts found. Is the Firefly III Overview integration set up?</div>`;
    rows.sort((a, b) => b.balance - a.balance);
    const positive = rows.reduce((n, r) => n + Math.max(0, r.balance), 0);

    let h = `<div class="total${sum < 0 ? " neg" : ""}" style="margin-bottom:12px;">${this._money(sum, currency)}</div>`;
    for (const r of rows) {
      const neg = r.balance < 0;
      const share = positive > 0 && !neg ? (r.balance / positive) * 100 : 0;
      h += `<div class="row clickable" data-entity="${esc(r.id)}">
        <div class="acc">
          <div class="initial${neg ? " neg" : ""}">${esc(r.name.charAt(0).toUpperCase())}</div>
          <div style="flex:1;min-width:0;">
            <div class="name">${esc(r.name)}</div>
            ${this._config.show_iban && r.iban ? `<div class="iban">${esc(r.iban)}</div>` : ""}
          </div>
          <div class="amount${neg ? " neg" : ""}">${this._money(r.balance, currency)}</div>
        </div>
        ${this._config.show_share && !neg ? `<div class="share"><div style="width:${share}%;"></div></div>` : ""}
      </div>`;
    }
    return h;
  }
}

/* ========================================================= PIGGY BANKS CARD */

class FireflyPiggyBanksCard extends FireflyBaseCard {
  static get defaults() {
    return { show_progress: true, show_header: false, show_notes: false, exclude_from_total: [] };
  }
  static getStubConfig() { return { title: "Piggy banks" }; }
  static getConfigForm() {
    return {
      schema: [
        TITLE_FIELD,
        { name: "group", selector: { text: {} } },
        ACCENT_FIELD,
        { type: "grid", name: "", schema: [
          { name: "show_progress", selector: { boolean: {} } },
          { name: "show_notes", selector: { boolean: {} } },
          { name: "show_header", selector: { boolean: {} } },
        ] },
        { name: "exclude_from_total", selector: { text: { multiple: true } } },
      ],
      computeLabel: (s) => ({
        title: "Title",
        group: "Group (exactly as in Firefly III; empty = all piggy banks)",
        accent_color: "Accent colour (CSS, e.g. rgb(77, 34, 179))",
        show_progress: "Progress bars",
        show_notes: "Notes in italics",
        show_header: "Group line above the total",
        exclude_from_total: "Leave out of the total (piggy bank names)",
      })[s.name],
    };
  }

  static get css() {
    return `
      .line { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
      .amounts { flex-shrink: 0; font-size: 13px; white-space: nowrap; }
      .amounts b { color: var(--ff-text); font-weight: 600; }
      .amounts span { color: var(--ff-faint); font-size: 12px; }
      .notes { color: var(--ff-muted); font-size: 12px; font-style: italic; margin-top: 2px; white-space: pre-line; }
      .prog { display: flex; align-items: center; gap: 8px; margin-top: 5px; }
      .prog .track { flex: 1; height: 8px; }
      .pct { width: 44px; flex-shrink: 0; font-size: 12px; font-weight: 600; text-align: right; }
    `;
  }

  _watch(id) { return id.startsWith("sensor.piggy_bank_") && id.endsWith("_saved"); }

  _body() {
    const group = this._config.group ? String(this._config.group) : "";
    const exclude = [].concat(this._config.exclude_from_total || []).map(String);
    let currency = "EUR";
    let saved = 0;
    let target = 0;
    const rows = [];
    for (const { id, s, name } of this._sensors("sensor.piggy_bank_", "_saved")) {
      if (s.state === "unavailable" || s.state === "unknown") continue;
      const a = s.attributes;
      if (group && (a.group || "Other") !== group) continue;
      if (a.unit_of_measurement) currency = a.unit_of_measurement;
      const label = name.replace(/^Piggy bank /, "");
      const g = parseFloat(s.state) || 0;
      const d = a.target != null ? parseFloat(a.target) : null;
      const p = a.progress != null ? parseFloat(a.progress) : d ? (g / d) * 100 : null;
      rows.push({ id, name: label, g, d, p, notes: a.notes || "", sort: p != null ? p : -1 });
      if (!exclude.includes(label)) {
        saved += g;
        if (d != null) target += d;
      }
    }
    if (!rows.length) {
      return group
        ? `<div class="empty">No piggy banks found in group “${esc(group)}”. Does the name match exactly (case-sensitive)?</div>`
        : `<div class="empty">No piggy banks found. Is the Firefly III Overview integration set up?</div>`;
    }
    rows.sort((a, b) => b.sort - a.sort);
    const totPct = target > 0 ? (saved / target) * 100 : null;

    let h = "";
    if (this._config.show_header) {
      h += `<div class="faint" style="margin-bottom:4px;">${esc(group || "All")} · ${rows.length} piggy banks</div>`;
    }
    h += `<div class="total">${this._money(saved, currency)}</div>`;
    if (target > 0) {
      h += `<div class="sub">of ${this._money(target, currency)} · ${Math.round(totPct)}%</div>
        <div class="track" style="margin-bottom:16px;"><div style="width:${Math.min(100, totPct)}%;background:${pctGradient(totPct)};"></div></div>`;
    } else {
      h += `<div style="margin-bottom:14px;"></div>`;
    }
    h += `<div class="divider" style="margin:0 0 6px;"></div>`;

    for (const r of rows) {
      h += `<div class="row clickable" data-entity="${esc(r.id)}">
        <div class="line">
          <div class="name">${esc(r.name)}</div>
          <div class="amounts"><b>${this._money(r.g, currency)}</b><span> / ${r.d != null ? this._money(r.d, currency) : "—"}</span></div>
        </div>
        ${this._config.show_notes && r.notes ? `<div class="notes">${esc(r.notes)}</div>` : ""}
        ${this._config.show_progress
          ? `<div class="prog">${r.p != null
              ? `<div class="track"><div style="width:${Math.min(100, r.p)}%;background:${pctGradient(r.p)};"></div></div>
                 <div class="pct" style="color:${pctColour(r.p)};">${Math.round(r.p)}%</div>`
              : `<div class="faint">no target set</div>`}</div>`
          : ""}
      </div>`;
    }
    return h;
  }
}

/* ======================================================= SUBSCRIPTIONS CARD */

const SUB_STATES = {
  paid: { label: "Paid", color: "#43A047" },
  open: { label: "Open", color: "#ff0000" },
  overdue: { label: "Overdue", color: "#0000ff" },
};

class FireflySubscriptionsCard extends FireflyBaseCard {
  static get defaults() { return { show_later: true, sort_later: "name" }; }
  static getStubConfig() { return { title: "Monthly expenses" }; }
  static getConfigForm() {
    return {
      schema: [
        TITLE_FIELD,
        ACCENT_FIELD,
        { type: "grid", name: "", schema: [
          { name: "show_later", selector: { boolean: {} } },
          { name: "sort_later", selector: { select: { mode: "dropdown", options: [
            { value: "name", label: "By name" },
            { value: "date", label: "By expected date" },
          ] } } },
        ] },
      ],
      computeLabel: (s) => ({
        title: "Title",
        accent_color: "Accent colour (CSS, e.g. rgb(77, 34, 179))",
        show_later: "Show subscriptions due later",
        sort_later: "Sort 'Later'",
      })[s.name],
    };
  }

  static get css() {
    return `
      .head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
      .badge { font-size: 10px; font-weight: 700; padding: 1px 7px; border-radius: 8px; }
      .total span { color: var(--ff-muted); font-size: 12px; font-weight: 400; }
      .section { display: flex; align-items: center; gap: 6px; margin: 14px 0 4px; }
      .section .dot { width: 8px; height: 8px; border-radius: 50%; }
      .section .label { color: var(--ff-muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; }
      .sub-row { display: flex; align-items: center; gap: 10px; padding: 6px 0; }
      .sub-row:not(:last-child) { border-bottom: 1px solid var(--ff-track); }
      .chip { width: 38px; flex-shrink: 0; text-align: center; border-radius: 6px; padding: 3px 0; background: var(--ff-track); }
      .chip .d { color: var(--ff-text); font-size: 14px; font-weight: 700; line-height: 1.1; }
      .chip .m { color: var(--ff-muted); font-size: 9px; text-transform: uppercase; letter-spacing: .5px; }
      .chip .none { color: var(--ff-faint); font-size: 14px; line-height: 2; }
      .later .name, .later .amount { color: var(--ff-muted); }
      .later .chip { opacity: .6; }
      .amount { color: var(--ff-text); font-size: 13px; font-weight: 600; white-space: nowrap; }
    `;
  }

  _watch(id) { return id.startsWith("sensor.subscription_") && id.endsWith("_status"); }

  _body() {
    const lang = this._lang;
    let currency = "EUR";
    let paid = 0;
    let open = 0;
    const thisMonth = [];
    const later = [];
    for (const { id, s, name } of this._sensors("sensor.subscription_", "_status")) {
      const st = s.state;
      if (!["paid", "open", "overdue", "not_this_month"].includes(st)) continue;
      const a = s.attributes;
      if (a.currency) currency = a.currency;
      const expected = ((parseFloat(a.amount_min) || 0) + (parseFloat(a.amount_max) || 0)) / 2;
      let amount = expected;
      if (st === "paid" && a.amount_paid != null) {
        const b = parseFloat(a.amount_paid);
        amount = isNaN(b) ? expected : b;
      }
      const date = (st === "paid" ? a.paid_on : a.expected_date) || "9999-12-31";
      const row = { id, name: name.replace(/^Subscription /, ""), st, date, amount };
      if (st === "not_this_month") later.push(row);
      else {
        thisMonth.push(row);
        if (st === "paid") paid += amount;
        else open += amount;
      }
    }

    const byName = (x, y) => x.name.localeCompare(y.name, lang, { sensitivity: "base" });
    const byDate = (x, y) => (x.date < y.date ? -1 : x.date > y.date ? 1 : 0);
    const order = { paid: 0, open: 1, overdue: 1 };
    thisMonth.sort((x, y) => order[x.st] - order[y.st] || byName(x, y));
    later.sort(this._config.sort_later === "date" ? (x, y) => byDate(x, y) || byName(x, y) : byName);

    const shortMonth = (m) => new Date(2000, m - 1, 1).toLocaleDateString(lang, { month: "short" });
    const chip = (d, color) => {
      const inner = d && !d.startsWith("9999")
        ? `<div class="d">${parseInt(d.slice(8, 10), 10)}</div><div class="m">${esc(shortMonth(parseInt(d.slice(5, 7), 10)))}</div>`
        : `<div class="none">—</div>`;
      return `<div class="chip" style="${color ? `border-left:3px solid ${color};` : ""}">${inner}</div>`;
    };
    const row = (r, isLater) => {
      const sc = SUB_STATES[r.st];
      return `<div class="sub-row clickable${isLater ? " later" : ""}" data-entity="${esc(r.id)}">
        ${chip(r.date, sc && sc.color)}
        <div class="name" style="flex:1;">${esc(r.name)}</div>
        <div style="flex-shrink:0;text-align:right;">
          <div class="amount">${this._money(r.amount, currency)}</div>
          ${sc ? `<div class="badge" style="display:inline-block;margin-top:2px;background:${sc.color}26;color:${sc.color};">${sc.label}</div>` : ""}
        </div>
      </div>`;
    };
    const section = (label, color, count) =>
      `<div class="section"><div class="dot" style="background:${color};"></div><div class="label">${label}</div><div class="faint">· ${count}</div></div>`;

    const total = paid + open;
    const pct = total > 0 ? (paid / total) * 100 : 0;
    const overdue = thisMonth.filter((r) => r.st === "overdue").length;
    const monthName = new Date().toLocaleDateString(lang, { month: "long" });

    let h = `<div class="head"><div class="faint">Subscriptions · ${esc(monthName)}</div>
      ${overdue ? `<div class="badge" style="background:#E5393526;color:#E53935;">${overdue} overdue</div>` : ""}</div>`;
    h += `<div class="total">${this._money(open, currency)} <span>still to pay</span></div>`;
    h += `<div class="sub">${this._money(paid, currency)} paid of ${this._money(total, currency)}</div>`;
    h += `<div class="track"><div style="width:${pct}%;background:linear-gradient(90deg,#43A047,#388E3C);"></div></div>`;
    h += `<div class="divider" style="margin:14px 0 0;"></div>`;

    if (thisMonth.length) {
      h += section("This month", "var(--ff-accent)", thisMonth.length);
      h += `<div>${thisMonth.map((r) => row(r, false)).join("")}</div>`;
    } else {
      h += `<div class="empty" style="margin-top:14px;">No subscriptions this month</div>`;
    }
    if (this._config.show_later && later.length) {
      h += section("Later", "var(--ff-faint)", later.length);
      h += `<div>${later.map((r) => row(r, true)).join("")}</div>`;
    }
    return h;
  }
}

/* --------------------------------------------------------------- register */

const CARDS = [
  ["firefly-accounts-card", FireflyAccountsCard, "Firefly III Accounts", "All accounts with their balance, the total and each account's share."],
  ["firefly-piggy-banks-card", FireflyPiggyBanksCard, "Firefly III Piggy Banks", "Piggy banks of one group (or all) with progress, target and notes."],
  ["firefly-subscriptions-card", FireflySubscriptionsCard, "Firefly III Subscriptions", "This month's subscriptions (paid, open, overdue) and the ones due later."],
];

window.customCards = window.customCards || [];
for (const [tag, cls, name, description] of CARDS) {
  if (!customElements.get(tag)) customElements.define(tag, cls);
  if (!window.customCards.some((c) => c.type === tag)) {
    window.customCards.push({ type: tag, name, description, preview: true, documentationURL: DOCS });
  }
}

console.info(
  `%c FIREFLY-CARDS %c v${VERSION} `,
  "color:#0b1d1c;background:#4ECDC4;font-weight:700;border-radius:4px 0 0 4px;padding:2px 4px",
  "color:#4ECDC4;background:#1c2125;border-radius:0 4px 4px 0;padding:2px 4px"
);
