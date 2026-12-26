// Pings the kernel and shows its answer; no answer means busy or gone.
// Each ping counts as kernel activity, which keeps a Binder session alive. So there
// are none while the tab is hidden or after a while without the user doing anything.

const INTERVAL = 3000; // ms between pings
const SLOW = 10000; // ms without an answer
const LOST = 60000;
const IDLE = 5 * 60000; // ms without interaction
const ACTIVITY = ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"];

const gigabytes = (bytes) => (bytes / 1024 ** 3).toFixed(1);

function meter(label) {
  const node = document.createElement("span");
  node.className = "ec-meter";
  const name = document.createElement("span");
  name.textContent = label;
  const bar = document.createElement("meter");
  bar.min = 0;
  bar.max = 100;
  bar.high = 85;
  bar.value = 0;
  bar.setAttribute("aria-label", label);
  const value = document.createElement("span");
  value.textContent = "–";
  node.append(name, bar, value);
  return { node, bar, value };
}

function render({ model, el }) {
  const root = document.createElement("div");
  root.className = "ec-monitor";
  const status = document.createElement("span");
  status.className = "ec-status";
  status.setAttribute("role", "status");
  const cpu = meter("CPU");
  const ram = meter("RAM");
  root.append(status, cpu.node, ram.node);
  el.append(root);

  let waiting = null; // when the oldest unanswered ping was sent
  let answered = false;
  let lastActivity = Date.now();
  let timer = null;

  const show = (state, text) => {
    root.dataset.state = state;
    if (status.textContent !== text) status.textContent = text;
  };

  const check = () => {
    const silence = waiting === null ? 0 : Date.now() - waiting;
    const seconds = Math.round(silence / 1000);
    if (silence >= LOST) {
      show("lost", `Kernel unavailable: no answer for ${seconds} s. Reload the page`);
    } else if (silence >= SLOW) {
      show("slow", `Kernel not answering for ${seconds} s, it may be busy`);
    } else if (answered) {
      show("ok", "Kernel connected");
    } else {
      show("waiting", "Connecting to the kernel…");
    }
  };

  const ping = () => {
    waiting ??= Date.now();
    try {
      model.send({ type: "ping" });
    } catch {
      // A closed connection may throw; the missing answer is reported by check().
    }
  };

  const tick = () => {
    if (Date.now() - lastActivity >= IDLE) {
      stop("Monitor paused. Move the mouse to resume");
      return;
    }
    ping();
    check();
  };

  const stop = (text) => {
    clearInterval(timer);
    timer = null;
    waiting = null;
    answered = false;
    show("paused", text);
  };

  const start = () => {
    if (timer !== null || document.hidden) return;
    show("waiting", "Connecting to the kernel…");
    timer = setInterval(tick, INTERVAL);
    ping();
  };

  const onMessage = (message) => {
    if (message?.type !== "pong" || timer === null) return;
    waiting = null;
    answered = true;
    if (message.cpu_percent !== null) {
      cpu.bar.value = message.cpu_percent;
      cpu.value.textContent = `${Math.round(message.cpu_percent)} %`;
    }
    ram.bar.value = (100 * message.memory_used) / message.memory_total;
    ram.value.textContent =
      `${gigabytes(message.memory_used)} / ${gigabytes(message.memory_total)} GB`;
    const where = message.container ? "of this session" : "of this computer";
    cpu.node.title = `${+message.cpu_count.toFixed(2)} CPU cores ${where}`;
    ram.node.title = `Memory ${where}`;
    check();
  };

  const onActivity = () => {
    lastActivity = Date.now();
    start();
  };

  const onVisibility = () => {
    if (document.hidden) stop("Monitor paused");
    else onActivity();
  };

  model.on("msg:custom", onMessage);
  document.addEventListener("visibilitychange", onVisibility);
  for (const name of ACTIVITY) document.addEventListener(name, onActivity, { passive: true });
  if (document.hidden) show("paused", "Monitor paused");
  else start();

  return () => {
    clearInterval(timer);
    model.off("msg:custom", onMessage);
    document.removeEventListener("visibilitychange", onVisibility);
    for (const name of ACTIVITY) document.removeEventListener(name, onActivity);
  };
}

export default { render };
