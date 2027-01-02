// "Try it." terminal demo: click a qivot command, watch it type, then step through notes that
// fade in under the line they explain, one at a time, before a one-line summary.
// Every screen follows the plain-text output of Qivot 0.4.0 line for line: the `qivot compare`
// summary (render_summary.py, as in tests/golden/cli/compare/*.summary.txt) and the pre-flight
// `qivot snapshot ages --workload` report (render_ages.py, tests/golden/ages/*.summary.txt).
// Long outputs are shortened where a `⋮` line appears. The IDs, hashes and values are made up.

const section = document.querySelector(".demo");

if (section) {
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const mobile = window.matchMedia("(max-width: 767px)");
  const TYPE_MS = 30;
  const TYPE_BUDGET_MS = 1400; // long commands type faster so no command takes more than ~1.4 s
  const LINE_MS = 45;
  const NOTE_DELAY_MS = 350;
  const NOTE_MS = 2600; // how long each note stays up
  const NOTE_FADE_MS = 220;

  const RUN_A = "01M53RN4JD8M0J8K8EXZZ8WBEE";
  const RUN_B = "01M540PCBN5YP8GN6K1VWXYQDA";
  const SNAP = "01M5D2K7Q0V8T3XN4HC6W1R9BF";
  const BACKEND = "fake_fez";

  // A line is a list of [text, class] segments; `hi` marks the highlighted lines.
  const t = (text, cls = "") => [text, cls];
  const plain = (text, cls = "", hi = false) => ({ parts: [t(text, cls)], hi });
  const wrap = (line) => ({ ...line, wrap: true });
  const muted = (text, hi = false) => plain(text, "muted", hi);
  const more = muted("  ⋮");

  const COMMANDS = {
    // Pre-flight: compile a workload offline against a stored calibration snapshot of ibm_fez.
    ages: {
      typed: "qivot snapshot ages ibm_fez:latest --workload bell.py --seed 7 --as-of 2026-12-26T15:00:00Z",
      lines: [
        muted(`snapshot: ibm_fez:latest -> ${SNAP}`),
        plain("Calibration ages for the footprint of workload bell.py:build (pre-flight for ibm_fez)"),
        plain("Oldest: qubit T2, 31.2 h old as of 2026-12-26 15:00:00Z (22.9 h at capture), on qubit 3.", "", true),
        plain("Pre-flight, compiled offline and not executed: 2 qubits (2, 3); 1 two-qubit gate;", "", true),
        plain("  transpiler seed 7 (given); optimization level 2. Another seed can choose other qubits.", "", true),
        plain(`snapshot ${SNAP}: ibm_fez 1.3.41, calibrated 2026-12-26 06:11:48Z`),
        plain("  first live capture 2026-12-26 06:40:02Z (1 live capture, 0 lookups)"),
        plain("as of 2026-12-26 15:00:00Z (given); capture to as-of 8.3 h"),
        plain("status: complete"),
        plain(""),
        plain("Oldest age per parameter group (medians and interval series: --verbose):"),
        muted("  group                   n  at capture     as of  stored interval, upper bound  held by"),
        plain("  cz gate_error           1       6.8 h    15.1 h  not enough history (0 of 1)   cz(3,2)"),
        plain("  qubit T1                2      21.4 h    29.7 h  not enough history (0 of 2)   qubits 2, 3"),
        plain("  qubit T2                2      22.9 h    31.2 h  not enough history (0 of 2)   qubit 3", "", true),
        plain("  qubit readout_error     2       1.1 h     9.4 h  not enough history (0 of 2)   qubits 2, 3"),
        more,
        plain("An age says when the provider dated a value, not how close the value is to the device's present"),
        plain("  behavior."),
      ],
      notes: [
        { at: "Pre-flight, compiled", text: "Compiled offline against a stored calibration snapshot. Nothing runs." },
        { at: "Oldest:", text: "The oldest value on those qubits, and how old it is." },
        { at: "qubit T2                2", text: "Every parameter group: its age at capture, and now." },
      ],
      callout: "Before the program runs, Qivot shows which qubits it would use and how old their calibration is.",
    },
  };

  // `qivot compare 'latest~1' latest`: the default summary. Each scenario sets the sections.
  const sectionLine = (name, status, detail = "", hi = false) => ({
    parts: [t(`  ${name}: `), t(status, status === "unchanged" ? "muted" : "changed"), t(detail ? `${detail.startsWith(",") ? "" : " "}${detail}` : "")],
    hi,
    wrap: true,
  });
  const SECTIONS = ["source", "environment", "logical circuit", "compilation", "execution", "backend", "physical footprint", "hardware (footprint-scoped)", "result distribution"];

  const SCENARIOS = {
    code: {
      status: "changed",
      changed: {
        source: ["changed", "(source_sha256)"],
        "logical circuit": ["changed", "(op_counts, qasm3_sha256)"],
        compilation: ["changed", "(transpiled.size, transpiled.op_counts, transpiled.qasm3_sha256)"],
        execution: ["changed", "(seed_simulator)"],
        "physical footprint": ["changed", "(operation counts)"],
        "result distribution": ["changed", ", above the sampling floor (tvd 0.113, p95 0.040)"],
      },
      floorNote: "sampling alone gives a difference at least this large less than 0.1% of the time; this does not say why the results differ",
      hi: ["source", "logical circuit"],
      result: ["  tvd = 0.1125 [calculated]", "  hellinger_distance = 0.1047 [calculated]", "  sampling floor of tvd: p95 0.0398, Monte Carlo p = 0.0005 [statistical]"],
      resultHi: [2],
      notes: [
        { at: "source: changed", text: "The workload file changed." },
        { at: "logical circuit: changed", text: "So the circuit itself changed." },
        { at: "Monte Carlo p", text: "Chance alone almost never produces a gap this large." },
      ],
      callout: "Someone changed the code, and the gap is much larger than chance alone produces.",
    },
    qubits: {
      status: "partially_comparable",
      changed: {
        compilation: ["changed", "(seed_transpiler, initial_layout, final_layout, transpiled.qasm3_sha256)"],
        execution: ["changed", "(seed_simulator)"],
        "physical footprint": ["changed", "(qubits, measured_qubits, initial_layout, final_layout, operations)"],
        "hardware (footprint-scoped)": ["partially_comparable:", "physical footprints differ: relevant_hardware_changed is undetermined; calibration is compared only for physical resources present on both sides"],
        "result distribution": ["changed", ", within the sampling floor (tvd 0.031, p95 0.040)"],
      },
      floorNote: "sampling alone gives a difference at least this large about 20% of the time; this does not show the runs are the same",
      hi: ["compilation", "physical footprint", "hardware (footprint-scoped)"],
      hardwareNote: true,
      result: ["  tvd = 0.031 [calculated]", "  hellinger_distance = 0.0362 [calculated]", "  sampling floor of tvd: p95 0.0401, Monte Carlo p = 0.204 [statistical]"],
      resultHi: [],
      notes: [
        { at: "compilation: changed", text: "A different transpiler seed…" },
        { at: "physical footprint: changed", text: "…put the program on different physical qubits." },
        { at: "hardware (footprint-scoped)", text: "Qivot compares calibration only for the qubits that both runs used." },
      ],
      callout: "Same code, different qubits. Qivot compares hardware data only for the qubits both runs used.",
    },
    chance: {
      status: "changed",
      changed: {
        execution: ["changed", "(seed_simulator)"],
        "result distribution": ["changed", ", within the sampling floor (tvd 0.017, p95 0.040)"],
      },
      floorNote: "sampling alone gives a difference at least this large about 61% of the time; this does not show the runs are the same",
      hi: ["execution"],
      result: ["  tvd = 0.017 [calculated]", "  hellinger_distance = 0.0213 [calculated]", "  sampling floor of tvd: p95 0.0398, Monte Carlo p = 0.612 [statistical]"],
      resultHi: [0, 2],
      notes: [
        { at: "source: unchanged", text: "Same code, same compiler, same qubits." },
        { at: "execution: changed", text: "Only the sampling seed differs." },
        { at: "Monte Carlo p", text: "A gap this size is common from chance alone." },
      ],
      callout: "Only the sampling seed was different, and chance alone often produces a gap this size.",
    },
    provider: {
      typed: "qivot compare fake_fez:latest iqm_fake_garnet:latest",
      baselineSel: "fake_fez:latest",
      candidateSel: "iqm_fake_garnet:latest",
      candidateBackend: "iqm_fake_garnet",
      status: "partially_comparable",
      changed: {
        environment: ["changed", "(packages, environment_hash)"],
        "logical circuit": ["changed", "(qasm3_exporter)"],
        compilation: ["changed", "(compiler, initial_layout, final_layout, transpiled.depth, transpiled.size, transpiled.op_counts, transpiled.qasm3_sha256)"],
        execution: ["changed", "(seed_simulator, primitive)"],
        backend: ["changed", "(provider, name, version, num_qubits, calibrated_at, basis_gates, coupling_edges)"],
        "physical footprint": ["not_comparable:", "the runs used different devices (fake_fez, iqm_fake_garnet); components with the same name on different devices are different hardware"],
        "hardware (footprint-scoped)": ["not_comparable:", "cross-provider hardware comparison is not supported"],
        "result distribution": ["changed", ", above the sampling floor (tvd 0.052, p95 0.047)"],
      },
      floorNote: "sampling alone gives a difference at least this large about 3.2% of the time; this does not say why the results differ",
      hi: ["backend", "physical footprint", "hardware (footprint-scoped)"],
      result: [
        "  tvd = 0.052 [calculated]",
        "  sampling floor of tvd: p95 0.047, Monte Carlo p = 0.032 [statistical]",
        "  note: both runs' counts were read under one declared counts convention (qiskit.counts.per_register.rightmost_bit_0.v1); this comparison attributes no difference to a provider, a device or anything else",
      ],
      resultHi: [2],
      notes: [
        { at: "backend: changed", text: "One run on an IBM simulator, one on an IQM simulator." },
        { at: "physical footprint: not_comparable", text: "Different devices: Qivot never compares their qubits as if they were one." },
        { at: "declared counts convention", text: "The results are compared. The difference is not blamed on either provider." },
      ],
      callout: "The same circuit on IBM and IQM. Qivot compares the results and says why it cannot compare the hardware.",
    },
    missing: {
      status: "partially_comparable",
      changed: {
        "logical circuit": ["changed", "(qasm3_sha256)"],
        compilation: ["unavailable:", "candidate run has no compilation record"],
        execution: ["unavailable:", "candidate run has no execution record"],
        backend: ["unavailable:", "candidate run has no backend"],
        "physical footprint": ["unavailable:", "candidate footprint unavailable: run has no compilation record"],
        "hardware (footprint-scoped)": ["unavailable:", "candidate run has no backend snapshot"],
        "result distribution": ["unavailable"],
      },
      hi: ["compilation", "execution", "result distribution"],
      candidateBackend: "-",
      result: ["  note: candidate run has no successful result"],
      resultHi: [0],
      notes: [
        { at: "compilation: unavailable", text: "The second run stopped before it compiled." },
        { at: "result distribution: unavailable", text: "Qivot shows what it cannot compare. It does not guess." },
      ],
      callout: "The second run failed before it compiled. Qivot shows what it cannot compare, and does not guess.",
    },
  };

  function compareCommand(name) {
    const s = SCENARIOS[name];
    const sections = SECTIONS.map((key) => {
      const [status, detail] = s.changed[key] || ["unchanged"];
      return sectionLine(key, status, detail, s.hi.includes(key));
    });
    const lines = [
      muted(`baseline: ${s.baselineSel || "latest~1"} -> ${RUN_A}`),
      muted(`candidate: ${s.candidateSel || "latest"} -> ${RUN_B}`),
      plain("Comparison sha256:5c0d8e21f4a9b7c3e6d1f08a2b4c9e7d3a1f6b8c0e2d4f9a7b3c5e1d8f0a2c46"),
      plain(`  baseline:  ${RUN_A}  ${BACKEND}`),
      plain(`  candidate: ${RUN_B}  ${s.candidateBackend || BACKEND}`),
      { parts: [t("  status:    "), t(s.status, "changed")] },
      plain("Sections (deltas are candidate minus baseline):"),
      ...sections,
      ...(s.floorNote ? [wrap(muted(`    note: ${s.floorNote}`))] : []),
      ...(s.hardwareNote ? [wrap(muted("  note: relevant hardware is the calibration of the physical resources the workload used; it is not a claim that a parameter affects the result"))] : []),
      plain("Result distribution:"),
      ...s.result.map((text, i) => wrap(plain(text, "", s.resultHi.includes(i)))),
      ...(s.result.length > 1 ? [more] : []),
      muted("Full detail: rerun with --verbose. Machine-readable: --json."),
    ];
    return { typed: s.typed || "qivot compare 'latest~1' latest", lines, notes: s.notes, callout: s.callout };
  }

  const buttons = [...section.querySelectorAll("[data-cmd]")];
  const chips = [...section.querySelectorAll("[data-scenario]")];
  const scenarioGroup = section.querySelector(".demo-scenarios");
  const viewport = section.querySelector(".term-viewport");
  const body = section.querySelector(".term-body");
  const live = section.querySelector("[data-term-live]");
  const callout = section.querySelector(".term-callout");
  const calloutText = callout.querySelector("[data-callout-text]");
  let scenario = "code";
  let token = 0;
  let autoPlayed = false;

  const wait = (ms, my) => new Promise((resolve, reject) => setTimeout(() => (my === token ? resolve() : reject(new Error("cancelled"))), ms));

  function lineElement(line) {
    const el = document.createElement("div");
    el.className = "term-line";
    for (const [text, cls] of line.parts) {
      const span = document.createElement("span");
      span.textContent = text;
      if (cls) span.className = `t-${cls}`;
      el.append(span);
    }
    if (line.hi) el.dataset.hi = "";
    if (line.wrap) el.classList.add("term-wrap");
    return el;
  }

  function promptLine() {
    const el = document.createElement("div");
    el.className = "term-line term-prompt";
    el.innerHTML = '<span class="t-muted">$ </span><span class="term-typed"></span><span class="term-cursor" aria-hidden="true"></span>';
    return el;
  }

  function showCallout(text, { muted = false } = {}) {
    calloutText.textContent = text;
    callout.classList.toggle("is-muted", muted);
  }

  // A note opens up directly under the line it explains, pushing the lines below it down, so it
  // never covers output. It folds away again before the next one opens.
  let note = null;

  function hideNote() {
    if (!note) return;
    const el = note;
    note = null;
    el.classList.remove("is-visible");
    setTimeout(() => el.remove(), NOTE_FADE_MS + 80);
  }

  function placeNote(line, text) {
    const el = document.createElement("div");
    el.className = "term-note";
    el.textContent = text;
    line.after(el);
    void el.offsetHeight; // start the open transition from the closed state
    el.classList.add("is-visible");
    note = el;
    // Keep the note in view when the output is taller than the window.
    const overflow = line.offsetTop + line.offsetHeight + 48 - body.clientHeight;
    if (overflow > body.scrollTop) body.scrollTop = overflow;
  }

  function focusLines(lines, targets) {
    for (const el of lines) {
      if (targets.includes(el)) el.dataset.hi = "";
      else delete el.dataset.hi;
    }
  }

  async function play(spec) {
    const my = ++token;
    hideNote();
    showCallout("Running…", { muted: true });
    body.classList.add("is-clearing");
    if (!reducedMotion.matches) await wait(150, my);
    body.replaceChildren();
    body.classList.remove("is-clearing", "has-highlight");

    const prompt = promptLine();
    body.append(prompt);
    const typed = prompt.querySelector(".term-typed");
    if (reducedMotion.matches) typed.textContent = spec.typed;
    else {
      const perChar = Math.min(TYPE_MS, TYPE_BUDGET_MS / spec.typed.length);
      for (const char of spec.typed) { typed.textContent += char; await wait(perChar, my); }
    }
    prompt.querySelector(".term-cursor").remove();

    const lines = spec.lines.map(lineElement);
    for (const el of lines) {
      body.append(el);
      body.scrollTop = body.scrollHeight; // keep the newest line in view when the output is taller than the window
      if (!reducedMotion.matches) await wait(LINE_MS, my);
    }
    const idle = promptLine();
    idle.querySelector(".term-typed").remove();
    body.append(idle);

    // Announce the final output once, not each character.
    live.textContent = `${spec.typed}. ${spec.lines.map((l) => l.parts.map((p) => p[0]).join("").replace(/[─│┌┐└┘├┤┼]/g, " ").replace(/\s+/g, " ").trim()).filter(Boolean).join(". ")}. ${spec.callout}`;

    body.classList.add("has-highlight");
    const highlighted = lines.filter((el) => el.hasAttribute("data-hi"));
    if (reducedMotion.matches) return showCallout(spec.callout);

    // Walk through the notes: light up one line, fade its note in, hold, fade out.
    const steps = (spec.notes || [])
      .map((step) => ({ ...step, target: lines.find((el) => el.textContent.includes(step.at)) }))
      .filter((step) => step.target);
    for (const [i, step] of steps.entries()) {
      const { target } = step;
      showCallout(`Step ${i + 1} of ${steps.length}`, { muted: true });
      await wait(NOTE_DELAY_MS, my);
      focusLines(lines, [target]);
      placeNote(target, step.text);
      live.textContent = step.text;
      await wait(NOTE_MS, my);
      hideNote();
      await wait(NOTE_FADE_MS, my);
    }
    focusLines(lines, highlighted);
    showCallout(spec.callout);
  }

  // Guide people through the tour: once a command finishes, highlight the next one they haven't run
  // (compare → ages), then the compare scenarios they haven't tried.
  const ORDER = ["compare", "ages"];
  const playedCommands = new Set();
  const playedScenarios = new Set();

  function clearHint() {
    [...buttons, ...chips].forEach((el) => el.classList.remove("is-next"));
  }

  function suggestNext(cmd) {
    clearHint();
    const start = ORDER.indexOf(cmd);
    const nextCommand = [...ORDER.slice(start + 1), ...ORDER.slice(0, start)].find((c) => !playedCommands.has(c));
    if (nextCommand) {
      buttons.find((b) => b.dataset.cmd === nextCommand).classList.add("is-next");
      return;
    }
    // Every command has run: point at the next untried scenario (or back at compare to reach them).
    const nextChip = chips.find((c) => !playedScenarios.has(c.dataset.scenario));
    if (!nextChip) return;
    if (cmd === "compare") nextChip.classList.add("is-next");
    else buttons.find((b) => b.dataset.cmd === "compare").classList.add("is-next");
  }

  function select(cmd, { fromUser = true } = {}) {
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cmd === cmd)));
    scenarioGroup.hidden = cmd !== "compare";
    if (fromUser) autoPlayed = true;
    clearHint();
    playedCommands.add(cmd);
    if (cmd === "compare") playedScenarios.add(scenario);
    const spec = cmd === "compare" ? compareCommand(scenario) : COMMANDS[cmd];
    play(spec).then(() => suggestNext(cmd)).catch(() => {});
  }

  buttons.forEach((b) => b.addEventListener("click", () => select(b.dataset.cmd)));
  chips.forEach((chip) => chip.addEventListener("click", () => {
    scenario = chip.dataset.scenario;
    chips.forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
    select("compare");
  }));

  // Idle prompt with a blinking cursor until something plays.
  body.append(promptLine());

  // Auto-play `qivot compare` (Code edited) once, the first time the terminal is half visible.
  new IntersectionObserver(([entry], observer) => {
    if (entry.intersectionRatio < 0.5 || autoPlayed) return;
    observer.disconnect();
    autoPlayed = true;
    select("compare", { fromUser: false });
  }, { threshold: 0.5 }).observe(viewport);
}
