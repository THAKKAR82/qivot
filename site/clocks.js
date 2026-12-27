// Footer clocks: the local time in each city, updated on the minute.

const clocks = [...document.querySelectorAll("[data-clock]")];

if (clocks.length) {
  const formats = new Map();
  const formatFor = (timeZone) => {
    if (!formats.has(timeZone)) {
      formats.set(timeZone, {
        time: new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }),
        hour: new Intl.DateTimeFormat("en-US", { timeZone, hour: "numeric", hourCycle: "h23" }),
      });
    }
    return formats.get(timeZone);
  };

  function tick() {
    const now = new Date();
    for (const clock of clocks) {
      const { time, hour } = formatFor(clock.dataset.clock);
      const output = clock.querySelector("time");
      output.textContent = time.format(now);
      output.dateTime = now.toISOString();
      // Daytime from 7:00 to 18:59 local, for the small sun or moon dot.
      const h = Number(hour.format(now));
      clock.classList.toggle("is-night", h < 7 || h >= 19);
    }
    // Next update just after the next minute starts.
    setTimeout(tick, 60_000 - (now.getSeconds() * 1000 + now.getMilliseconds()) + 50);
  }

  tick();
}
