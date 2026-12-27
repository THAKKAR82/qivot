// Docs page: code-block headers with copy buttons, a sidebar that follows the scroll, the
// "On this page" list for the current group, and the sidebar drawer on narrow screens.
import { siteLinks } from "./site-config.js";
import "./theme.js";
import "./clocks.js";

for (const link of document.querySelectorAll("[data-link]")) {
  const href = siteLinks[link.dataset.link];
  if (href) link.href = href;
}

// Code blocks: a header with the language (or file name) and a copy button.
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
}

const copyStatus = document.createElement("p");
copyStatus.className = "visually-hidden";
copyStatus.setAttribute("role", "status");
copyStatus.setAttribute("aria-live", "polite");
document.body.append(copyStatus);

for (const block of document.querySelectorAll(".code")) {
  const head = document.createElement("div");
  head.className = "code-head";
  const label = document.createElement("span");
  label.textContent = block.dataset.file || block.dataset.lang || "";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "code-copy";
  button.textContent = "Copy";
  button.setAttribute("aria-label", `Copy ${label.textContent || "code"}`);
  button.addEventListener("click", async () => {
    await copyText(block.querySelector("code").textContent);
    button.textContent = "Copied";
    copyStatus.textContent = "Copied to clipboard";
    setTimeout(() => {
      button.textContent = "Copy";
      copyStatus.textContent = "";
    }, 1600);
  });
  head.append(label, button);
  block.prepend(head);
}

// Sidebar drawer below the desktop breakpoint.
const sidebar = document.querySelector(".docs-sidebar");
const toggle = document.querySelector(".docs-menu-toggle");
const scrim = document.querySelector(".docs-scrim");
const wide = window.matchMedia("(min-width: 960px)");

function setDrawer(open) {
  toggle.setAttribute("aria-expanded", String(open));
  sidebar.classList.toggle("is-open", open);
  scrim.hidden = !open;
}

toggle.addEventListener("click", () => setDrawer(toggle.getAttribute("aria-expanded") !== "true"));
scrim.addEventListener("click", () => setDrawer(false));
sidebar.addEventListener("click", (event) => {
  if (event.target.closest("a") && !wide.matches) setDrawer(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
    setDrawer(false);
    toggle.focus();
  }
});
wide.addEventListener("change", (event) => {
  if (event.matches) setDrawer(false);
});

// Scroll spy: the section whose top has passed the header is current.
const links = [...sidebar.querySelectorAll("a[href^='#']")];
const sections = links.map((a) => document.querySelector(a.getAttribute("href"))).filter(Boolean);
const toc = document.querySelector("[data-toc]");
let current = null;

// "On this page": every section of the current sidebar group, with its subheadings.
function renderToc(link) {
  const group = link.closest(".docs-nav-group");
  toc.replaceChildren();
  for (const a of group.querySelectorAll("a")) {
    const id = a.getAttribute("href");
    const item = document.createElement("a");
    item.href = id;
    item.textContent = a.textContent;
    if (a === link) item.setAttribute("aria-current", "true");
    toc.append(item);
    if (a !== link) continue;
    for (const h3 of document.querySelector(id).querySelectorAll("h3[id]")) {
      const sub = document.createElement("a");
      sub.href = `#${h3.id}`;
      sub.className = "toc-sub";
      sub.textContent = h3.textContent;
      toc.append(sub);
    }
  }
}

function setCurrent(index) {
  if (index === current) return;
  current = index;
  links.forEach((a, i) => (i === index ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
  renderToc(links[index]);
}

function update() {
  const offset = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--header-height")) + 32;
  let index = 0;
  sections.forEach((section, i) => {
    if (section.getBoundingClientRect().top - offset <= 0) index = i;
  });
  // At the very bottom, the last section is current even if its top never reaches the header.
  if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) index = sections.length - 1;
  setCurrent(index);
}

let queued = false;
window.addEventListener("scroll", () => {
  if (queued) return;
  queued = true;
  requestAnimationFrame(() => {
    queued = false;
    update();
  });
}, { passive: true });
window.addEventListener("hashchange", update);
update();

// Copy-link buttons: one beside every h2 and h3 with a target.
for (const heading of document.querySelectorAll(".docs-article h2, .docs-article h3")) {
  // An h2 links to its section; an h3 to its own id.
  const id = heading.tagName === "H3" ? heading.id : heading.closest("section")?.id;
  if (!id) continue;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "heading-link";
  button.setAttribute("aria-label", `Copy link to "${heading.textContent.trim()}"`);
  button.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false"><path d="M6.8 9.2a2.8 2.8 0 0 0 4 0l2-2a2.8 2.8 0 0 0-4-4l-.7.7" /><path d="M9.2 6.8a2.8 2.8 0 0 0-4 0l-2 2a2.8 2.8 0 0 0 4 4l.7-.7" /></svg>';
  button.addEventListener("click", async () => {
    const url = `${location.origin}${location.pathname}#${id}`;
    await copyText(url);
    history.replaceState(null, "", `#${id}`);
    button.classList.add("is-copied");
    let note = button.querySelector(".copied");
    if (!note) {
      note = document.createElement("span");
      note.className = "copied";
      note.textContent = "Link copied";
      button.append(note);
    }
    copyStatus.textContent = "Link copied";
    clearTimeout(button.resetTimer);
    button.resetTimer = setTimeout(() => {
      button.classList.remove("is-copied");
      note.remove();
      copyStatus.textContent = "";
    }, 1600);
  });
  heading.append(button);
}

// Search: Ctrl K (Cmd K on a Mac) or "/" opens a palette over every section and subsection.
const search = document.querySelector("[data-search]");
const searchInput = search.querySelector("[data-search-input]");
const searchResults = search.querySelector("[data-search-results]");
const isMac = /Mac|iPhone|iPad/.test(navigator.platform);
document.querySelector("[data-search-key]").textContent = isMac ? "⌘K" : "Ctrl K";

const groupOf = (id) => document.querySelector(`.docs-sidebar a[href="#${id}"]`)?.closest(".docs-nav-group")?.querySelector(".docs-nav-title")?.textContent || "";
const clean = (node) => {
  const copy = node.cloneNode(true);
  copy.querySelectorAll(".heading-link, .code-head").forEach((el) => el.remove());
  return copy.textContent.replace(/\s+/g, " ").trim();
};
const searchIndex = [];
for (const section of document.querySelectorAll(".docs-article > section")) {
  const h2 = section.querySelector("h1, h2");
  const subs = [...section.querySelectorAll("h3[id]")];
  // Section text without its subsections' text, so a hit points at the closest heading.
  const own = section.cloneNode(true);
  own.querySelectorAll("h3[id]").forEach((h3) => {
    let node = h3;
    while (node && !(node !== h3 && node.matches?.("h3[id]"))) {
      const next = node.nextElementSibling;
      node.remove();
      node = next;
    }
  });
  searchIndex.push({ id: section.id, group: groupOf(section.id), title: clean(h2), text: clean(own) });
  for (const h3 of subs) {
    let text = "";
    for (let node = h3.nextElementSibling; node && !node.matches("h3"); node = node.nextElementSibling) text += ` ${clean(node)}`;
    searchIndex.push({ id: h3.id, group: groupOf(section.id), title: `${clean(h2)} › ${clean(h3)}`, text: text.trim() });
  }
}

const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const escapeRegex = (s) => s.replace(/[.*+?^$()|[\]\\{}]/g, "\\$&");
const highlight = (s, terms) => {
  let html = escapeHtml(s);
  for (const term of terms) html = html.replace(new RegExp(`(${escapeRegex(term)})`, "gi"), "<mark>$1</mark>");
  return html;
};

function snippet(text, terms) {
  const lower = text.toLowerCase();
  const at = Math.max(0, Math.min(...terms.map((t) => lower.indexOf(t)).filter((i) => i >= 0)) - 40);
  const cut = text.slice(at, at + 150);
  return `${at > 0 ? "…" : ""}${cut}${at + 150 < text.length ? "…" : ""}`;
}

let selected = 0;
let hits = [];

function runSearch() {
  const terms = searchInput.value.toLowerCase().split(/\s+/).filter(Boolean);
  searchResults.dataset.empty = terms.length ? "No matches. Try another word." : "Type to search every section.";
  hits = terms.length
    ? searchIndex
      .map((entry) => {
        const title = entry.title.toLowerCase();
        const text = entry.text.toLowerCase();
        if (!terms.every((t) => title.includes(t) || text.includes(t))) return null;
        const score = terms.reduce((sum, t) => sum + (title.includes(t) ? 10 : 0) + (title.startsWith(t) ? 5 : 0) + Math.min(3, text.split(t).length - 1), 0);
        return { ...entry, score };
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .slice(0, 8)
    : [];
  selected = 0;
  searchResults.innerHTML = hits.map((hit, i) => `<li role="option" id="hit-${i}" aria-selected="${i === 0}"><a href="#${hit.id}"><span class="search-group">${escapeHtml(hit.group)}</span><span class="search-title">${highlight(hit.title, terms)}</span><span class="search-snippet">${highlight(snippet(hit.text, terms), terms)}</span></a></li>`).join("");
  searchInput.setAttribute("aria-activedescendant", hits.length ? "hit-0" : "");
}

function select(index) {
  const items = [...searchResults.children];
  if (!items.length) return;
  selected = (index + items.length) % items.length;
  items.forEach((item, i) => item.setAttribute("aria-selected", String(i === selected)));
  items[selected].scrollIntoView({ block: "nearest" });
  searchInput.setAttribute("aria-activedescendant", `hit-${selected}`);
}

let opener = null;
function openSearch() {
  opener = document.activeElement;
  search.hidden = false;
  document.body.style.overflow = "hidden";
  searchInput.select();
  runSearch();
  searchInput.focus();
}
function closeSearch() {
  search.hidden = true;
  document.body.style.overflow = "";
  opener?.focus?.();
}

document.querySelector("[data-search-open]").addEventListener("click", openSearch);
search.querySelector("[data-search-close]").addEventListener("click", closeSearch);
searchInput.addEventListener("input", runSearch);
searchInput.addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown") { event.preventDefault(); select(selected + 1); }
  else if (event.key === "ArrowUp") { event.preventDefault(); select(selected - 1); }
  else if (event.key === "Enter") {
    const link = searchResults.children[selected]?.querySelector("a");
    if (link) { event.preventDefault(); closeSearch(); location.hash = link.getAttribute("href"); }
  }
});
searchResults.addEventListener("click", (event) => {
  if (event.target.closest("a")) closeSearch();
});
document.addEventListener("keydown", (event) => {
  const typing = event.target.closest?.("input, textarea, [contenteditable='true']");
  if ((event.key === "k" || event.key === "K") && (event.metaKey || event.ctrlKey)) {
    event.preventDefault();
    if (search.hidden) openSearch(); else closeSearch();
  } else if (event.key === "/" && !typing && search.hidden) {
    event.preventDefault();
    openSearch();
  } else if (event.key === "Escape" && !search.hidden) {
    closeSearch();
  }
});
