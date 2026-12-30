// Company facts page: links, theme, clocks and the phone menu. No landing-page animations.
import { siteLinks } from "./site-config.js";
import "./theme.js";
import "./clocks.js";

for (const link of document.querySelectorAll("[data-link]")) {
  const href = siteLinks[link.dataset.link];
  if (href) link.href = href;
}

const menuButton = document.querySelector(".menu-toggle");
const navSheet = document.querySelector("#nav-sheet");

function setMenu(open) {
  menuButton.setAttribute("aria-expanded", String(open));
  menuButton.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
  navSheet.hidden = !open;
}

menuButton.addEventListener("click", () => setMenu(menuButton.getAttribute("aria-expanded") !== "true"));
navSheet.addEventListener("click", (event) => {
  if (event.target.closest("a")) setMenu(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !navSheet.hidden) {
    setMenu(false);
    menuButton.focus();
  }
});
