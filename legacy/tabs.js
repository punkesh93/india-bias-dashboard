(function () {
  "use strict";
  const IDS = ["kahani", "trapwatch", "levels", "ctx"];
  let active = "kahani";
  function apply() {
    IDS.forEach((id) => { const el = document.getElementById(id); if (el) el.style.display = id === active ? "" : "none"; });
    const c = document.getElementById("ctx");
    if (c && active === "ctx" && c.tagName === "DETAILS") c.open = true;
    document.querySelectorAll(".psub a").forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + active));
    if (window.MP_MAP) setTimeout(window.MP_MAP.drawAll, 40);
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest(".psub a");
    if (a) {
      const id = (a.getAttribute("href") || "").replace("#", "");
      if (IDS.includes(id)) { e.preventDefault(); e.stopPropagation(); active = id; apply(); window.scrollTo({ top: 0, behavior: "smooth" }); }
      return;
    }
    if (e.target.closest("#idxbar button") || e.target.closest(".mode button")) setTimeout(apply, 120);
  }, true);
  window.addEventListener("load", () => { setTimeout(apply, 300); setTimeout(apply, 1500); });
  window.MP_TABS = apply;
})();
