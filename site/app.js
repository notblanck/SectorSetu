"use strict";

const pageSize = 24;
const source = "https://www.nitiforstates.gov.in";
const element = (id) => document.getElementById(id);
const sectorInputs = [...document.querySelectorAll('input[name="sector"]')];
const search = element("search");
const state = element("state");
const theme = element("theme");
const resultList = element("results-list");
const status = element("results-status");
const loadMore = element("load-more");
const number = new Intl.NumberFormat("en-IN");
const formatDate = new Intl.DateTimeFormat("en-IN", { dateStyle: "long", timeZone: "UTC" });

let sectors = [];
let catalog = null;
let catalogRequest = null;
let matches = [];
let shown = 0;

function textElement(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

// Only the official website can be used for record links, including imported data.
function sourceLink(url, label) {
  const link = textElement("a", label);
  const address = new URL(url);
  if (address.origin !== source && address.origin !== "https://nitiforstates.gov.in") {
    throw new Error("A record links outside of NITI for States.");
  }
  link.href = address.href;
  return link;
}

function loadLocalScript() {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "./local-catalog.js";
    script.onload = () => resolve(window.sectorSetuCatalog);
    script.onerror = reject;
    document.head.append(script);
  });
}

async function downloadCatalog() {
  // A local file cannot fetch JSON. The scraper also writes a local copy for double-clicking.
  if (location.protocol === "file:") return loadLocalScript();

  for (const path of ["./data/initiatives.json", "../data/initiatives.json"]) {
    try {
      const response = await fetch(path);
      if (response.ok) return await response.json();
    } catch {
      // Try the other static folder layout.
    }
  }
  throw new Error("Catalog unavailable");
}

function setCatalog(records) {
  if (!Array.isArray(records) || !records.length) throw new Error("Catalog is empty");

  const dateNumbers = [];
  const parsed = records.map((record) => {
    const { title, sector, themes, state_or_ut: location, summary, full_description: full } = record;
    if (typeof title !== "string" || typeof sector !== "string" || !Array.isArray(themes)) {
      throw new Error("Invalid initiative record");
    }
    sourceLink(record.source_url, "");
    const timestamp = Date.parse(record.scraped_at);
    if (Number.isFinite(timestamp)) dateNumbers.push(timestamp);
    return {
      ...record,
      searchText: [title, sector, ...themes, location, summary, full].join(" ").toLowerCase(),
    };
  });

  catalog = parsed;
  element("index-notice").hidden = parsed.some((record) => record.full_description);
  if (dateNumbers.length) {
    const date = new Date(Math.max(...dateNumbers));
    const time = textElement("time", formatDate.format(date));
    time.dateTime = date.toISOString();
    element("updated").replaceChildren("Last updated ", time);
  }
}

function loadCatalog() {
  if (!catalogRequest) catalogRequest = downloadCatalog().then(setCatalog).catch(() => {});
  return catalogRequest;
}

function makeCard(record) {
  const article = document.createElement("article");
  const title = textElement("h2", record.title);
  article.className = "practice";
  article.append(textElement("span", record.sector, "practice-sector"), title);

  const location = [record.state_or_ut, record.year].filter(Boolean).join(" · ");
  if (location) article.append(textElement("p", location, "practice-location"));
  if (record.summary) article.append(textElement("p", record.summary, "practice-summary"));

  const actions = document.createElement("div");
  actions.className = "practice-actions";
  const original = sourceLink(record.source_url, "View original on NITI for States");
  if (record.full_description) {
    const details = document.createElement("details");
    const preview = article.querySelector(".practice-summary");
    details.append(
      textElement("summary", "Read more"),
      textElement("p", record.full_description, "practice-text"),
    );
    details.addEventListener("toggle", () => {
      details.firstElementChild.textContent = details.open ? "Show less" : "Read more";
      if (preview) preview.hidden = details.open;
    });
    article.append(details);
  }
  const disclaimer = document.createElement("details");
  const notice = element("source-disclaimer").cloneNode(true);
  notice.removeAttribute("id");
  notice.removeAttribute("tabindex");
  disclaimer.className = "practice-disclaimer";
  disclaimer.append(textElement("summary", "Source disclaimer"), notice);
  actions.append(original, disclaimer);
  article.append(actions);
  return article;
}

function appendResults(moveFocus = false) {
  const batch = matches.slice(shown, shown + pageSize);
  const cards = batch.map(makeCard);
  resultList.append(...cards);
  shown += batch.length;
  loadMore.hidden = shown >= matches.length;
  const label = matches.length === 1 ? "initiative" : "initiatives";
  status.textContent = matches.length
    ? `Showing ${number.format(shown)} of ${number.format(matches.length)} ${label}`
    : "No initiatives match these filters.";
  if (moveFocus && cards.length) {
    const heading = cards[0].querySelector("h2");
    heading.tabIndex = -1;
    heading.focus();
  }
}

function filterResults() {
  if (!catalog) return;
  const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  matches = catalog.filter((record) =>
    sectors.includes(record.sector)
    && (!state.value || record.state_or_ut === state.value)
    && (!theme.value || record.themes.includes(theme.value))
    && words.every((word) => record.searchText.includes(word))
  );
  shown = 0;
  resultList.replaceChildren();
  appendResults();
}

function showCatalog() {
  const locations = new Set();
  for (const record of catalog) {
    if (sectors.includes(record.sector) && record.state_or_ut) locations.add(record.state_or_ut);
  }
  const previous = state.value;
  const options = [...locations].sort((a, b) => a.localeCompare(b)).map((value) => new Option(value));
  state.replaceChildren(new Option("All states and UTs", ""), ...options);
  state.value = locations.has(previous) ? previous : "";
  element("source-fallback").hidden = true;
  document.querySelector(".filters").hidden = false;
  filterResults();
}

function showSourceFallback() {
  const links = sectors.map((sector) => {
    const item = document.createElement("li");
    const url = source + "/best-practice-explore#?sector=" + encodeURIComponent(sector);
    item.append(sourceLink(url, sector));
    return item;
  });
  element("source-sector-links").replaceChildren(...links);
  element("source-fallback").hidden = false;
  status.textContent = "A local catalog has not been loaded.";
}

async function showCurrentScreen(moveFocus = false) {
  const params = new URLSearchParams(location.hash.slice(1));
  const values = params.getAll("sector");
  if (values.length || location.hash === "") {
    for (const input of sectorInputs) input.checked = values.includes(input.value);
  }
  sectors = sectorInputs.filter((input) => input.checked).map((input) => input.dataset.label);

  const viewingResults = values.length > 0 && sectors.length > 0;
  element("selection").hidden = viewingResults;
  element("results").hidden = !viewingResults;

  if (element("results").hidden) {
    if (moveFocus) {
      element("question").tabIndex = -1;
      element("question").focus();
    }
    return;
  }

  element("selected-sectors").textContent = sectors.join(" · ");
  if (moveFocus) element("results-heading").focus();
  if (catalog) {
    showCatalog();
    return;
  }

  document.querySelector(".filters").hidden = true;
  status.textContent = "Loading initiatives…";
  await loadCatalog();
  if (element("results").hidden) return;
  if (catalog) showCatalog();
  else showSourceFallback();
}

element("sector-form").addEventListener("change", () => {
  const count = sectorInputs.filter((input) => input.checked).length;
  element("selection-status").textContent = count ? `${count} selected` : "";
});

element("sector-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const selected = sectorInputs.filter((input) => input.checked);
  if (!selected.length) {
    element("selection-status").textContent = "Choose at least one sector.";
    sectorInputs[0].focus();
    return;
  }
  const params = new URLSearchParams();
  for (const input of selected) params.append("sector", input.value);
  location.hash = params.toString();
});

element("edit-sectors").addEventListener("click", () => {
  // Keep the selected checkboxes when the visitor returns to the sector picker.
  history.pushState(null, "", "#choose");
  showCurrentScreen(true);
});
window.addEventListener("hashchange", () => showCurrentScreen(true));

search.addEventListener("input", filterResults);
state.addEventListener("change", filterResults);
theme.addEventListener("change", filterResults);
loadMore.addEventListener("click", () => appendResults(true));

document.querySelector(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  element("main").focus();
});

element("catalog-file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    setCatalog(JSON.parse(await file.text()));
    showCatalog();
    status.focus();
  } catch {
    status.textContent = "This file could not be loaded. Choose the initiatives.json file from the scraper.";
  }
});

showCurrentScreen();
loadCatalog();
