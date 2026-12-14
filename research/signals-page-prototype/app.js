import { SYMBOLS } from "./lib/venues.js";
const $ = id => document.getElementById(id);
const worker = new Worker("./worker.js", { type: "module" });
let rows = [];
let busy = false;
const fmtPrice = value => value == null ? "—" : new Intl.NumberFormat("en-US", { maximumFractionDigits: value < 1 ? 6 : 3 }).format(value);
const fmtRsi = value => value == null ? "—" : value.toFixed(1);
const fmtTime = value => value == null ? "—" : new Date(value).toLocaleString("uk-UA", { dateStyle: "short", timeStyle: "short" });

function renderAssets() {
  const query = $("search").value.trim().toUpperCase();
  const filter = $("signalFilter").value;
  const sort = $("sort").value;
  let visible = rows.filter(row => row.symbol.includes(query));
  if (filter === "entry") visible = visible.filter(row => row.events.some(e => e.type === "entry"));
  if (filter === "none") visible = visible.filter(row => !row.error && !row.events.some(e => e.type === "entry"));
  if (filter === "error") visible = visible.filter(row => row.error);
  visible.sort((a,b) => sort === "price" ? (b.price ?? -Infinity)-(a.price ?? -Infinity) : sort === "rsi" ? (b.rsi ?? -Infinity)-(a.rsi ?? -Infinity) : sort === "signal" ? Number(b.events.some(e=>e.type==="entry"))-Number(a.events.some(e=>e.type==="entry")) : a.symbol.localeCompare(b.symbol));
  $("assets").innerHTML = visible.map(row => {
    const hasEntry = row.events.some(e => e.type === "entry");
    const state = row.error ? '<span class="state-pill error">Помилка</span>' : hasEntry ? '<span class="state-pill entry">Є вхід</span>' : '<span class="state-pill">Очікування</span>';
    const rsiClass = row.rsi != null && row.rsi >= 45 && row.rsi <= 65 ? "positive" : "muted";
    return '<tr><td class="coin">' + row.symbol + (row.symbol === "ACE" ? '<span class="sub warn">Інцидент 22.11.2026</span>' : '') + '</td><td>' + fmtPrice(row.price) + '</td><td class="' + rsiClass + '">' + fmtRsi(row.rsi) + '</td><td>' + state + '</td><td class="muted">' + (row.error ? row.error.replaceAll("<","&lt;") : fmtTime(row.candleTime)) + '</td></tr>';
  }).join("") || '<tr><td colspan="5" class="empty">Нічого не знайдено.</td></tr>';
}

function renderSignals() {
  const events = rows.flatMap(row => row.events.map(event => ({ ...event, symbol: row.symbol }))).sort((a,b) => b.time-a.time).slice(0,30);
  $("signals").innerHTML = events.length ? events.map(event => '<article class="signal"><div class="signal-type ' + event.type + '">' + (event.type === "entry" ? "ВХІД LONG" : "ВИХІД") + '</div><div><strong>' + event.symbol + ' · ' + fmtPrice(event.price) + ' USDT</strong><p>' + event.reason + '</p></div><time>' + fmtTime(event.time) + '</time></article>').join("") : '<p class="empty">За доступною закритою історією подій не знайдено.</p>';
}
function setBusy(value) { busy = value; $("refresh").disabled = value; $("refresh").textContent = value ? "Оновлення…" : "Оновити дані"; }
$("refresh").addEventListener("click", () => { if (busy) return; rows = []; $("assets").innerHTML = '<tr><td colspan="5" class="empty">Завантаження 15 монет…</td></tr>'; $("signals").innerHTML = '<p class="empty">Фоновий розрахунок…</p>'; setBusy(true); $("status").textContent = "Підключення до " + $("venue").selectedOptions[0].text + "…"; worker.postMessage({ type: "scan", venue: $("venue").value }); });
worker.onmessage = event => {
  const data = event.data;
  if (data.type === "progress") $("status").textContent = "Оброблено " + data.completed + "/" + data.total + " · " + data.symbol;
  if (data.type === "complete") { rows = data.results; renderAssets(); renderSignals(); setBusy(false); $("updated").textContent = "Оновлено: " + fmtTime(data.updatedAt); const errors = rows.filter(r=>r.error).length; $("status").textContent = errors ? "Готово з помилками: " + errors + " мон." : "Дані завантажено для " + rows.length + " монет."; }
  if (data.type === "error") { setBusy(false); $("status").textContent = data.message; $("signals").innerHTML = '<p class="empty">' + data.message + '</p>'; }
};
["search","signalFilter","sort"].forEach(id => $(id).addEventListener("input", renderAssets));
$("venue").addEventListener("change", () => { if (rows.length) $("status").textContent = "Виберіть «Оновити дані» для іншої біржі."; });
$("assets").innerHTML = '<tr><td colspan="5" class="empty">Доступні активи: ' + SYMBOLS.join(", ") + '</td></tr>';