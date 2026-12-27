// "Built and working today": six feature tabs beside one panel. While the section is on screen it
// advances on its own; the active tab's progress line is the timer (its CSS animation ending moves
// to the next tab), so hovering, which pauses the animation, also pauses the switching. Choosing a
// tab stops the auto-advance for good.

const story = document.querySelector(".story");

if (story) {
  const steps = [...story.querySelectorAll(".story-step")];
  const tabs = steps.map((step) => step.querySelector(".story-tab"));
  const scenes = [...story.querySelectorAll(".scene")];
  const stage = story.querySelector(".story-stage");
  const count = story.querySelector("[data-story-count]");
  const title = story.querySelector("[data-story-title]");
  const caption = story.querySelector("[data-story-caption]");
  const code = story.querySelector("[data-story-code]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let active = 0;

  function activate(index, { focus = false } = {}) {
    active = (index + steps.length) % steps.length;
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

  function stopAutoplay() {
    story.classList.remove("is-playing");
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => {
      stopAutoplay();
      activate(i);
    });
    // Arrow keys move between tabs, as in any tab list.
    tab.addEventListener("keydown", (event) => {
      const keys = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
      if (event.key in keys) {
        event.preventDefault();
        stopAutoplay();
        activate(active + keys[event.key], { focus: true });
      } else if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        stopAutoplay();
        activate(event.key === "Home" ? 0 : steps.length - 1, { focus: true });
      }
    });
  });

  // The progress line finishing is the signal to move on.
  story.addEventListener("animationend", (event) => {
    if (event.animationName !== "story-progress" || !story.classList.contains("is-playing")) return;
    activate(active + 1);
  });

  // Pause while the pointer or keyboard focus is in the section.
  story.addEventListener("pointerenter", () => story.classList.add("is-paused"));
  story.addEventListener("pointerleave", () => story.classList.remove("is-paused"));
  story.addEventListener("focusin", () => story.classList.add("is-paused"));
  story.addEventListener("focusout", (event) => {
    if (!story.contains(event.relatedTarget)) story.classList.remove("is-paused");
  });

  // Run only while at least a third of the section is on screen.
  new IntersectionObserver(([entry]) => story.classList.toggle("is-visible", entry.isIntersecting), { threshold: 0.35 }).observe(story);

  activate(0);
  if (!reducedMotion.matches) story.classList.add("is-playing");
}
