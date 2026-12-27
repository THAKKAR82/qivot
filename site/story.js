// "Built and working today": six feature tabs beside one panel, in one of two modes.
// - Pinned (wide, tall screens): the section holds still while the page scrolls, and the scroll
//   position picks the tab; the active tab's progress line fills with the scroll. Choosing a tab
//   scrolls to that tab's place.
// - Auto (phones, short windows): it advances on its own while on screen. The active tab's
//   progress line is the timer (its CSS animation ending moves on), so hovering, which pauses the
//   animation, pauses the switching too. Choosing a tab stops the auto-advance.

const story = document.querySelector(".story");

if (story) {
  const section = story.closest(".features");
  const track = section.querySelector(".features-track");
  const pin = section.querySelector(".features-pin");
  const steps = [...story.querySelectorAll(".story-step")];
  const tabs = steps.map((step) => step.querySelector(".story-tab"));
  const scenes = [...story.querySelectorAll(".scene")];
  const stage = story.querySelector(".story-stage");
  const count = story.querySelector("[data-story-count]");
  const title = story.querySelector("[data-story-title]");
  const caption = story.querySelector("[data-story-caption]");
  const code = story.querySelector("[data-story-code]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const pinnable = window.matchMedia("(min-width: 900px) and (min-height: 620px)");
  let active = -1;
  let pinned = false;
  let userPicked = false;

  function activate(index, { focus = false } = {}) {
    index = Math.min(steps.length - 1, Math.max(0, index));
    if (index === active) return;
    active = index;
    steps.forEach((step, i) => step.classList.toggle("is-active", i === active));
    tabs.forEach((tab, i) => {
      tab.setAttribute("aria-selected", String(i === active));
      tab.tabIndex = i === active ? 0 : -1;
    });
    scenes.forEach((scene, i) => scene.classList.toggle("is-active", i === active));
    stage.setAttribute("aria-labelledby", tabs[active].id);
    count.textContent = String(active + 1).padStart(2, "0");
    title.textContent = tabs[active].querySelector(".story-title").textContent;
    caption.textContent = steps[active].querySelector(".story-detail p").textContent;
    code.textContent = steps[active].querySelector(".story-detail code").textContent;
    // Keep the active chip in view in the phone row, without moving the page.
    const row = steps[active].parentElement;
    if (row.scrollWidth > row.clientWidth) {
      row.scrollTo({ left: steps[active].offsetLeft - steps[0].offsetLeft, behavior: reducedMotion.matches ? "auto" : "smooth" });
    }
    if (focus) tabs[active].focus();
  }

  // ---- Pinned scroll mode ----
  const headerHeight = () => document.querySelector(".site-header").getBoundingClientRect().height;
  const distance = () => Math.max(1, track.offsetHeight - pin.offsetHeight);

  function scrollToStep(i) {
    const top = window.scrollY + track.getBoundingClientRect().top - headerHeight();
    window.scrollTo({ top: top + ((i + 0.5) / steps.length) * distance(), behavior: reducedMotion.matches ? "auto" : "smooth" });
  }

  function onScroll() {
    if (!pinned) return;
    const scrolled = Math.min(Math.max(headerHeight() - track.getBoundingClientRect().top, 0), distance());
    const position = (scrolled / distance()) * steps.length;
    activate(Math.floor(position));
    const fill = Math.min(1, position - active);
    steps[active].querySelector(".story-progress i").style.setProperty("--p", fill.toFixed(3));
  }

  // ---- Auto mode ----
  function stopAutoplay() {
    story.classList.remove("is-playing");
  }

  story.addEventListener("animationend", (event) => {
    if (event.animationName !== "story-progress" || !story.classList.contains("is-playing")) return;
    activate(active + 1 === steps.length ? 0 : active + 1);
  });
  story.addEventListener("pointerenter", () => story.classList.add("is-paused"));
  story.addEventListener("pointerleave", () => story.classList.remove("is-paused"));
  story.addEventListener("focusin", () => story.classList.add("is-paused"));
  story.addEventListener("focusout", (event) => {
    if (!story.contains(event.relatedTarget)) story.classList.remove("is-paused");
  });
  new IntersectionObserver(([entry]) => story.classList.toggle("is-visible", entry.isIntersecting), { threshold: 0.35 }).observe(story);

  // ---- Choosing a tab ----
  function choose(i, { focus = false } = {}) {
    userPicked = true;
    stopAutoplay();
    if (pinned) scrollToStep(i);
    activate(i, { focus });
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => choose(i));
    // Arrow keys move between tabs, as in any tab list.
    tab.addEventListener("keydown", (event) => {
      const keys = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
      if (event.key in keys) {
        event.preventDefault();
        choose(active + keys[event.key], { focus: true });
      } else if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        choose(event.key === "Home" ? 0 : steps.length - 1, { focus: true });
      }
    });
  });

  function setMode() {
    pinned = pinnable.matches;
    section.classList.toggle("is-pinned", pinned);
    story.classList.toggle("is-scroll", pinned);
    if (pinned) {
      stopAutoplay();
      onScroll();
    } else if (!reducedMotion.matches && !userPicked) {
      story.classList.add("is-playing");
    }
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  pinnable.addEventListener("change", setMode);

  activate(0);
  setMode();
}
