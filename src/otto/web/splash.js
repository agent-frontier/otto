(function arrive() {
  "use strict";
  const root = document.documentElement;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  if (navigator.webdriver || reduced.matches) return;
  try {
    if (sessionStorage.getItem("otto.splashed")) return;
    sessionStorage.setItem("otto.splashed", "1");
  } catch { return; } // A blocked session store cannot enforce once per tab.

  const overlay = document.createElement("div");
  overlay.id = "splash";
  overlay.setAttribute("aria-hidden", "true");
  document.body.prepend(overlay);
  root.classList.add("splashing");
  const timeout = setTimeout(finish, 3200);
  function finish() {
    clearTimeout(timeout);
    removeEventListener("keydown", finish);
    reduced.removeEventListener("change", finish);
    root.classList.remove("splashing");
    overlay.remove();
  }
  overlay.addEventListener("pointerdown", finish, { once: true });
  addEventListener("keydown", finish, { once: true });
  reduced.addEventListener("change", finish);

  fetch("/logo-on-light.svg").then((r) => r.ok ? r.text() : Promise.reject(new Error(r.status))).then((source) => {
    if (!overlay.isConnected) return;
    const svg = new DOMParser().parseFromString(source, "image/svg+xml").documentElement;
    const bus = svg.querySelector(".mark"), word = svg.querySelector(".word"), ink = word?.querySelector("path");
    if (!bus || !ink) return finish();
    overlay.append(svg);
    const dark = matchMedia("(prefers-color-scheme: dark)");
    const ease = (k) => 1 - (1 - Math.min(1, Math.max(0, k))) ** 3;
    const start = performance.now();
    let from;
    function frame(now) {
      if (!overlay.isConnected) return;
      const t = now - start;
      const theme = root.dataset.theme;
      const night = theme === "dark" || (theme !== "light" && dark.matches);
      ink.setAttribute("fill", night ? "rgb(245,245,242)" : "rgb(11,11,12)");
      bus.setAttribute("transform", `translate(${(ease(t / 540) - 1) * 155} 0)`);
      word.style.opacity = ease((t - 270) / 390);
      if (t >= 850) {
        overlay.style.pointerEvents = "none";
        from ||= svg.getBoundingClientRect();
        const target = [...document.querySelectorAll("#side .logo img")].find((img) => img.offsetWidth);
        const to = target?.getBoundingClientRect();
        const k = ease((t - 850) / 420);
        if (to && to.right > 0 && to.left < innerWidth && !target.closest('[aria-hidden="true"]')) {
          const x = (to.left - from.left) * k, y = (to.top - from.top) * k;
          svg.style.transform = `translate(${x}px,${y}px) scale(${1 + k * (to.width / from.width - 1)})`;
        } else svg.style.opacity = 1 - k;
        overlay.style.backgroundColor = `color-mix(in srgb, var(--bg) ${(1 - k) * 100}%, transparent)`;
        if (k === 1) return finish();
      }
      requestAnimationFrame(frame);
    }
    frame(start);
  }).catch(finish);
})();
