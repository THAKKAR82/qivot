// Light and dark themes. The inline script in each page's <head> sets data-theme before first
// paint (from a saved choice, else the system setting); this module wires the toggle, follows the
// system setting until the visitor picks one, and tells the canvases to repaint.

const root = document.documentElement;
const system = window.matchMedia("(prefers-color-scheme: dark)");
const STORAGE_KEY = "qivot-theme";

function saved() {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    return null; // storage can be unavailable; the system setting then decides
  }
}

export const currentTheme = () => (root.dataset.theme === "dark" ? "dark" : "light");

function apply(theme) {
  root.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#0e1013" : "#f5f5f2");
  for (const button of document.querySelectorAll("[data-theme-toggle]")) {
    // A switch: "Dark mode", on or off.
    button.setAttribute("aria-checked", String(theme === "dark"));
    button.title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
  }
  window.dispatchEvent(new CustomEvent("qivot:themechange", { detail: { theme } }));
}

for (const button of document.querySelectorAll("[data-theme-toggle]")) {
  button.addEventListener("click", () => {
    const next = currentTheme() === "dark" ? "light" : "dark";
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // The choice then lasts only for this page view.
    }
    apply(next);
  });
}

system.addEventListener("change", (event) => {
  if (!saved()) apply(event.matches ? "dark" : "light");
});

apply(saved() || (system.matches ? "dark" : "light"));
