(function () {
  "use strict";
  let previous = -Infinity;
  window.ottoWelcomeMotion = (box) => {
    if (navigator.webdriver || matchMedia("(prefers-reduced-motion: reduce)").matches ||
        document.documentElement.classList.contains("splashing")) return;
    // Choosing a project can redraw the welcome while the bus is still moving.
    const now = performance.now();
    if (now - previous >= 620) previous = now;
    const elapsed = now - previous;
    box.querySelector(".welcome-brand").animate(
      [{ opacity: 0, transform: "translateX(-52px)" }, { opacity: 1, transform: "translateX(0)" }],
      { duration: 450, delay: -elapsed, easing: "ease-out" });
    box.querySelector(".welcome-tagline").animate(
      [{ opacity: 0, transform: "translateY(5px)" }, { opacity: 1, transform: "translateY(0)" }],
      { duration: 330, delay: 290 - elapsed, fill: "backwards", easing: "ease-out" });
  };
})();
