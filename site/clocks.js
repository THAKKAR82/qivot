// Footer clocks: the local time in each city, updated on the minute.

const clocks = [...document.querySelectorAll("[data-clock]")];

if (clocks.length) {
  const formats = new Map();
  const formatFor = (timeZone) => {
    if (!formats.has(timeZone)) {
      formats.set(timeZone, {
        time: new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }),
      });
    }
    return formats.get(timeZone);
  };

  function tick() {
    const now = new Date();
    for (const clock of clocks) {
      const { time } = formatFor(clock.dataset.clock);
      const output = clock.querySelector("time");
      output.textContent = time.format(now);
      output.dateTime = now.toISOString();
    }
    // Next update just after the next minute starts.
    setTimeout(tick, 60_000 - (now.getSeconds() * 1000 + now.getMilliseconds()) + 50);
  }

  tick();
}
