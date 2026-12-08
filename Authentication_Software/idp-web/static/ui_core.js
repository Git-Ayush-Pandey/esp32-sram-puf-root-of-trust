(() => {
  const COLOR_SCHEME_KEY = "color-scheme";

  function systemIsDark() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function currentMetaScheme() {
    const meta = document.querySelector('meta[name="color-scheme"]');
    return meta ? meta.getAttribute("content") || "light dark" : "light dark";
  }

  function applyColorScheme(value) {
    const meta = document.querySelector('meta[name="color-scheme"]');
    if (meta) meta.setAttribute("content", value);
  }

  function toggleColorScheme() {
    const stored = (() => {
      try { return localStorage.getItem(COLOR_SCHEME_KEY); } catch { return null; }
    })();
    const renderedDark = stored === "dark" || (stored !== "light" && systemIsDark());
    const target = renderedDark ? "light" : "dark";
    const matchesSystem = (target === "dark") === systemIsDark();
    try {
      if (matchesSystem) {
        localStorage.removeItem(COLOR_SCHEME_KEY);
        applyColorScheme("light dark");
      } else {
        localStorage.setItem(COLOR_SCHEME_KEY, target);
        applyColorScheme(target);
      }
    } catch {
      applyColorScheme(matchesSystem ? "light dark" : target);
    }
    syncThemeButtonAria();
  }

  function syncThemeButtonAria() {
    const btn = document.getElementById("btn-theme-toggle");
    if (!btn) return;
    const mode = currentMetaScheme();
    const isDark = mode === "dark" || (mode === "light dark" && systemIsDark());
    btn.setAttribute("aria-pressed", isDark ? "true" : "false");
    btn.title = isDark ? "Switch to Light Theme" : "Switch to Dark Theme";
  }

  window.addEventListener("storage", (ev) => {
    if (ev.key === COLOR_SCHEME_KEY) {
      applyColorScheme(ev.newValue || "light dark");
      syncThemeButtonAria();
    }
  });

  if (window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", syncThemeButtonAria);
  }

  function initResponsiveNavbar() {
    const header = document.querySelector(".site-header");
    const inner = header ? header.querySelector(".header-inner") : null;
    const menu = document.getElementById("site-menu");
    if (!header || !inner || !menu) return;

    let lastObservedWidth = inner.clientWidth;

    function updateNavLayout(forceMeasure = false) {
      const currentWidth = inner.clientWidth;
      const wasWide = header.classList.contains("is-wide");
      if (!forceMeasure && !wasWide && currentWidth <= lastObservedWidth) {
        lastObservedWidth = currentWidth;
        return;
      }
      lastObservedWidth = currentWidth;

      let wasOpen = false;
      try { wasOpen = menu.matches(":popover-open"); } catch {}
      if (wasOpen && typeof menu.hidePopover === "function") {
        try { menu.hidePopover(); } catch {}
      }

      header.classList.add("is-measuring");
      menu.removeAttribute("popover");
      header.classList.add("is-wide");
      const fitsInline = inner.scrollWidth <= inner.clientWidth + 1;
      header.classList.toggle("is-wide", fitsInline);
      if (!fitsInline) {
        menu.setAttribute("popover", "auto");
        if (wasOpen && typeof menu.showPopover === "function") {
          try { menu.showPopover(); } catch {}
        }
      }
      requestAnimationFrame(() => header.classList.remove("is-measuring"));
    }

    updateNavLayout(true);
    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => updateNavLayout(false));
      ro.observe(header);
      ro.observe(menu);
    }
  }

  function ensureToastRegion() {
    let region = document.getElementById("btp3-toast-region");
    if (!region) {
      region = document.createElement("div");
      region.id = "btp3-toast-region";
      region.className = "toast-region";
      region.setAttribute("role", "status");
      region.setAttribute("aria-live", "polite");
      document.body.appendChild(region);
    }
    return region;
  }

  function showToast(message, variant = "ok", timeoutMs = 4200) {
    const region = ensureToastRegion();
    const item = document.createElement("div");
    item.className = `toast-item toast-item--${variant}`;

    const iconMap = { ok: "✓", warn: "!", err: "✕", info: "i" };
    const textWrap = document.createElement("span");
    textWrap.textContent = `[${iconMap[variant] || "i"}] ${message}`;

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "toast-close";
    closeBtn.setAttribute("aria-label", "Dismiss notification");
    closeBtn.textContent = "×";
    closeBtn.addEventListener("click", () => item.remove());

    item.appendChild(textWrap);
    item.appendChild(closeBtn);
    region.appendChild(item);

    if (timeoutMs > 0) {
      window.setTimeout(() => item.remove(), timeoutMs);
    }
  }

  function ensureConfirmDialog() {
    let dlg = document.getElementById("btp3-confirm-dialog");
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.id = "btp3-confirm-dialog";
      dlg.setAttribute("aria-labelledby", "btp3-confirm-title");
      dlg.innerHTML = `
        <h1 id="btp3-confirm-title">Confirm Action</h1>
        <p id="btp3-confirm-body" class="muted" style="font-size:0.95rem;"></p>
        <form method="dialog" class="dialog-actions">
          <button type="submit" value="cancel" class="btn btn-secondary" autofocus>Cancel</button>
          <button type="submit" value="confirm" id="btp3-confirm-ok" class="btn btn-danger">Confirm</button>
        </form>
      `;
      document.body.appendChild(dlg);

      if (!("closedBy" in HTMLDialogElement.prototype)) {
        const outside = (e) => {
          const r = dlg.getBoundingClientRect();
          return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        };
        let pressedOut = false;
        dlg.addEventListener("pointerdown", (e) => { pressedOut = outside(e); });
        dlg.addEventListener("pointerup", (e) => { if (pressedOut && outside(e)) dlg.close(""); });
      }
    }
    return dlg;
  }

  function confirmDialog({ title, body, confirmLabel = "Confirm", dangerous = true }) {
    return new Promise((resolve) => {
      const dlg = ensureConfirmDialog();
      dlg.setAttribute("closedby", "any");
      dlg.querySelector("#btp3-confirm-title").textContent = title || "Confirm Action";
      dlg.querySelector("#btp3-confirm-body").textContent = body || "";
      const okBtn = dlg.querySelector("#btp3-confirm-ok");
      okBtn.textContent = confirmLabel;
      okBtn.className = dangerous ? "btn btn-danger" : "btn btn-primary";
      dlg.returnValue = "";

      const onClose = () => {
        const val = dlg.returnValue;
        dlg.returnValue = "";
        resolve(val === "confirm");
      };
      dlg.addEventListener("close", onClose, { once: true });
      dlg.showModal();
    });
  }

  async function copyText(value, label = "Value") {
    try {
      await navigator.clipboard.writeText(String(value || ""));
      showToast(`${label} copied to clipboard`, "ok", 2500);
    } catch {
      showToast(`Could not copy ${label}`, "warn", 3000);
    }
  }

  function formatUnixTime(ts) {
    const n = Number(ts || 0);
    if (!n) return "—";
    try {
      return new Date(n * 1000).toLocaleString();
    } catch {
      return String(n);
    }
  }

  function initHeaderButtons() {
    const themeBtn = document.getElementById("btn-theme-toggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", toggleColorScheme);
    }
    syncThemeButtonAria();
  }

  function bindExitButton(exitBtn, onStatus) {
    if (!exitBtn || exitBtn.dataset.boundExit === "1") return;
    exitBtn.dataset.boundExit = "1";
    const restartBtn = document.getElementById("btn-restart-portal");
    const quitBtn = document.getElementById("btn-quit-portal");
    const updateStatus = (msg, kind) => {
      if (typeof onStatus === "function") onStatus(msg, kind);
    };

    async function postStandbyRetry(url, maxWaitMs = 3000) {
      const deadline = Date.now() + maxWaitMs;
      while (Date.now() < deadline) {
        try {
          const res = await fetch(url, { method: "POST", cache: "no-store" });
          if (res.ok) return await res.json().catch(() => ({}));
        } catch {}
        await new Promise((r) => setTimeout(r, 200));
      }
      throw new Error("Timed out waiting for launcher standby control");
    }

    async function waitIdpHealthyAndReload() {
      const deadline = Date.now() + 20000;
      while (Date.now() < deadline) {
        try {
          const res = await fetch("/health", { cache: "no-store" });
          if (res.ok) {
            if (window.location.pathname === "/login") {
              window.location.assign("/");
            } else {
              window.location.reload();
            }
            return;
          }
        } catch {}
        await new Promise((r) => setTimeout(r, 250));
      }
      updateStatus("Restart triggered — refresh the page if it does not reload automatically.", "warn");
    }

    exitBtn.addEventListener("click", async () => {
      exitBtn.disabled = true;
      exitBtn.textContent = "Stopping…";
      let data = {};
      try {
        const res = await fetch("/api/shutdown", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        data = await res.json().catch(() => ({}));
      } catch {}

      const canRestart = Boolean(restartBtn && data.restart_available !== false && (data.restart_available || exitBtn.dataset.restart === "1"));
      if (canRestart && restartBtn) {
        exitBtn.hidden = true;
        restartBtn.hidden = false;
        restartBtn.disabled = false;
        restartBtn.textContent = "Restart Portal";
        if (quitBtn) {
          quitBtn.hidden = false;
          quitBtn.disabled = false;
        }
        updateStatus(
          "Portal stopped (servers, simulators & agents stopped; state cached). Click Restart Portal to start again.",
          "err"
        );
        showToast("Portal stopped cleanly — Restart Portal is ready.", "warn", 5000);
      } else {
        exitBtn.textContent = "Portal Stopped";
        updateStatus("All BTP3 processes stopped. You may close these browser tabs.", "err");
      }
    });

    if (restartBtn) {
      restartBtn.addEventListener("click", async () => {
        restartBtn.disabled = true;
        restartBtn.textContent = "Restarting…";
        if (quitBtn) quitBtn.disabled = true;
        updateStatus("Restarting IDP, Demo Sign-in Portal, Local Authenticator, and hardware scan…", "warn");
        try {
          await postStandbyRetry("/api/restart", 4000);
          await waitIdpHealthyAndReload();
        } catch (err) {
          restartBtn.disabled = false;
          restartBtn.textContent = "Restart Portal";
          if (quitBtn) quitBtn.disabled = false;
          updateStatus(`Could not restart portal: ${err.message}`, "err");
        }
      });
    }

    if (quitBtn) {
      quitBtn.addEventListener("click", async () => {
        quitBtn.disabled = true;
        if (restartBtn) restartBtn.disabled = true;
        try {
          await postStandbyRetry("/api/quit", 2000);
        } catch {}
        if (restartBtn) restartBtn.hidden = true;
        quitBtn.hidden = true;
        updateStatus("BTP3 launcher terminated completely and released all ports.", "err");
      });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    initResponsiveNavbar();
    initHeaderButtons();
  });

  window.BTP3UI = {
    toast: showToast,
    confirm: confirmDialog,
    copyText,
    formatUnixTime,
    toggleColorScheme,
    bindExitButton,
  };
  window.BTP3DevicePortal = window.BTP3DevicePortal || { bindExitButton };
})();
