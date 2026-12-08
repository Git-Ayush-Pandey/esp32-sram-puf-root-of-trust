(() => {
  const statusEl = document.getElementById("admin-status");
  const probeBtn = document.getElementById("btn-probe");
  const refreshBtn = document.getElementById("btn-refresh");
  const exitBtn = document.getElementById("btn-exit-portal");

  const kpiRegCount = document.getElementById("kpi-reg-count");
  const kpiRegFoot = document.getElementById("kpi-reg-foot");
  const kpiConnCount = document.getElementById("kpi-conn-count");
  const kpiConnFoot = document.getElementById("kpi-conn-foot");
  const kpiAgentDot = document.getElementById("kpi-agent-dot");
  const kpiActiveKid = document.getElementById("kpi-active-kid");
  const kpiAutoBadge = document.getElementById("kpi-auto-badge");
  const kpiKeyFoot = document.getElementById("kpi-key-foot");
  const kpiAvailCount = document.getElementById("kpi-avail-count");
  const kpiAvailFoot = document.getElementById("kpi-avail-foot");

  const roundtripBadge = document.getElementById("scan-roundtrip-badge");
  const agentBadge = document.getElementById("scan-agent-badge");

  const credsBody = document.getElementById("creds-body");
  const pairingsBody = document.getElementById("pairings-body");
  const revokedPairingsPanel = document.getElementById("revoked-pairings-panel");
  const revokedPairingsSummary = document.getElementById("revoked-pairings-summary");
  const revokedPairingsBody = document.getElementById("revoked-pairings-body");
  const auditBody = document.getElementById("audit-body");
  const auditSearch = document.getElementById("audit-search");

  const vaultChalKidEl = document.getElementById("vault-active-challenge-kid");
  const vaultChalThumbEl = document.getElementById("vault-chal-thumb");
  const vaultOidcKidEl = document.getElementById("vault-active-oidc-kid");
  const vaultOidcThumbEl = document.getElementById("vault-oidc-thumb");
  const vaultCustomKidIn = document.getElementById("vault-custom-kid");
  const rotateKeyBtn = document.getElementById("btn-rotate-key");
  const rotateOidcBtn = document.getElementById("btn-rotate-oidc");
  const rotateBothBtn = document.getElementById("btn-rotate-both");
  const syncKeysBtn = document.getElementById("btn-sync-keys");
  const vaultSyncReport = document.getElementById("vault-sync-report");
  const vaultCountdownLabel = document.getElementById("vault-countdown-label");
  const vaultCountdownBar = document.getElementById("vault-countdown-bar");
  const autoSyncToggle = document.getElementById("vault-auto-sync-toggle");
  const includeOidcToggle = document.getElementById("vault-include-oidc-toggle");
  const keyRingBody = document.getElementById("key-ring-body");
  const copyChalThumbBtn = document.getElementById("btn-copy-chal-thumb");
  const copyOidcThumbBtn = document.getElementById("btn-copy-oidc-thumb");

  let latestVault = null;
  let latestAudit = [];
  let countdownTimerId = null;

  function setStatus(msg, kind = "ok") {
    if (!statusEl) return;
    statusEl.className = `status-box status-${kind}`;
    statusEl.textContent = msg;
  }

  function toast(msg, kind = "ok") {
    if (window.BTP3UI) window.BTP3UI.toast(msg, kind);
  }

  async function postJson(url, body = {}) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || data.error || `HTTP ${res.status}`);
    return data;
  }

  // --- Workspace Tabs ---
  const tabs = [...document.querySelectorAll('.tab-btn[role="tab"]')];
  const panels = [...document.querySelectorAll('[role="tabpanel"]')];

  function activateTab(tab, moveFocus = false) {
    if (!tab) return;
    const targetId = tab.dataset.panel;
    tabs.forEach((t) => {
      const selected = t === tab;
      t.setAttribute("aria-selected", selected ? "true" : "false");
      t.toggleAttribute("focusgroupstart", selected);
    });
    panels.forEach((p) => {
      const active = p.id === targetId;
      if (active) {
        p.removeAttribute("hidden");
        p.setAttribute("tabindex", "0");
      } else {
        p.setAttribute("hidden", "until-found");
        p.removeAttribute("tabindex");
      }
    });
    try {
      tab.scrollIntoView({ block: "nearest", inline: "nearest", container: "nearest" });
    } catch {
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    if (moveFocus) tab.focus();
  }

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => activateTab(tab, false));
    tab.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowRight") {
        ev.preventDefault();
        activateTab(tabs[(idx + 1) % tabs.length], true);
      } else if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        activateTab(tabs[(idx - 1 + tabs.length) % tabs.length], true);
      } else if (ev.key === "Home") {
        ev.preventDefault();
        activateTab(tabs[0], true);
      } else if (ev.key === "End") {
        ev.preventDefault();
        activateTab(tabs[tabs.length - 1], true);
      }
    });
  });

  panels.forEach((panel) => {
    panel.addEventListener("beforematch", () => {
      const tab = tabs.find((t) => t.dataset.panel === panel.id);
      if (tab) activateTab(tab, false);
    });
  });

  const kpiVaultBtn = document.getElementById("kpi-vault-jump");
  if (kpiVaultBtn) {
    kpiVaultBtn.addEventListener("click", () => {
      const vaultTab = document.getElementById("tab-vault");
      if (vaultTab) activateTab(vaultTab, true);
    });
  }

  // --- Quick Enroll Native Modal ---
  const qeDialog = document.getElementById("quick-enroll-dialog");
  const qeForm = document.getElementById("quick-enroll-form");
  const qePort = document.getElementById("qe-port");
  const qeSubtitle = document.getElementById("qe-subtitle");
  const qeOwner = document.getElementById("qe-owner");
  const qeLabel = document.getElementById("qe-label");
  const qeDevId = document.getElementById("qe-devid");
  const qeCancel = document.getElementById("qe-cancel");
  const qeSubmit = document.getElementById("qe-submit");

  if (qeDialog && !("closedBy" in HTMLDialogElement.prototype)) {
    let out = false;
    const isOut = (e) => {
      const r = qeDialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    qeDialog.addEventListener("pointerdown", (e) => { out = isOut(e); });
    qeDialog.addEventListener("pointerup", (e) => { if (out && isOut(e)) qeDialog.close(); });
  }
  if (qeCancel && qeDialog) {
    qeCancel.addEventListener("click", () => qeDialog.close());
  }

  function openQuickEnroll(dev) {
    if (!qeDialog) return;
    if (qePort) qePort.value = dev.port || "";
    if (qeSubtitle) {
      qeSubtitle.textContent = `Hardware port ${dev.port} (${dev.transport === "virtual" ? "Virtual SIM" : "Physical USB"}). Registered owner names are permanently locked.`;
    }
    if (qeOwner) qeOwner.value = "";
    if (qeLabel) qeLabel.value = "";
    if (qeDevId) qeDevId.value = "";
    qeDialog.showModal();
  }

  // --- Cache & Live Portal ---
  const cachePanel = window.BTP3DevicePortal.mountCachePanel({
    onStatus: setStatus,
    onChanged: async () => {
      await loadAll();
      await portal.scanDevices();
    },
  });

  const portal = window.BTP3DevicePortal.mount({
    listEl: document.getElementById("live-devices-list"),
    summaryEl: document.getElementById("live-device-summary"),
    diagnosticsEl: document.getElementById("scan-diagnostics"),
    virtualControlsEl: document.getElementById("virtual-controls"),
    inlineEnrollForm: false,
    onQuickEnroll: openQuickEnroll,
    onStatus: setStatus,
    onStatsChange: (stats) => {
      if (roundtripBadge) {
        roundtripBadge.textContent = stats.roundtripMs != null ? `Roundtrip: ${stats.roundtripMs} ms` : "Roundtrip: —";
      }
      if (agentBadge) {
        agentBadge.textContent = `Host Agents: ${stats.agentCount}`;
        agentBadge.className = `badge ${stats.agentCount > 0 ? "badge-ok" : "badge-err"}`;
      }
      if (kpiConnCount) kpiConnCount.textContent = String(stats.totalScanned);
      if (kpiConnFoot) kpiConnFoot.textContent = `${stats.usbCount} USB · ${stats.virtualCount} Virtual live`;
      if (kpiAgentDot) kpiAgentDot.className = `pulse-dot ${stats.agentCount > 0 ? "" : "pulse-dot--warn"}`;
      if (kpiAvailCount) kpiAvailCount.textContent = String(stats.readyCount);
      if (kpiAvailFoot) kpiAvailFoot.textContent = `${stats.lockedCount} registered & locked`;
    },
    onDeviceChange: () => {
      loadAll();
    },
  });

  if (qeForm) {
    qeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const port = qePort ? qePort.value.trim() : "";
      const owner = qeOwner ? qeOwner.value.trim() : "";
      if (!port || !owner) return;
      if (qeSubmit) {
        qeSubmit.disabled = true;
        qeSubmit.textContent = "Enrolling…";
      }
      try {
        const data = await postJson("/api/devices/enroll-port", {
          port,
          display_name: owner,
          device_label: qeLabel ? qeLabel.value.trim() : "",
          device_id: qeDevId ? qeDevId.value.trim() : "",
          force: true,
        });
        qeDialog.close();
        const msg = `Registered '${data.display_name}' on ${data.port} (ID: ${data.credential_id}).`;
        setStatus(msg, "ok");
        toast(msg, "ok");
        await portal.scanDevices();
        await loadAll();
      } catch (err) {
        setStatus(`Registration blocked: ${err.message}`, "err");
        toast(err.message, "err");
      } finally {
        if (qeSubmit) {
          qeSubmit.disabled = false;
          qeSubmit.textContent = "Register & Pair ESP32";
        }
      }
    });
  }

  // Available Pool Filter & Search
  document.querySelectorAll("[data-avail-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-avail-filter]").forEach((b) => {
        b.setAttribute("aria-pressed", b === btn ? "true" : "false");
      });
      portal.setFilter(btn.dataset.availFilter || "all");
    });
  });

  const availSearch = document.getElementById("available-search");
  if (availSearch) {
    availSearch.addEventListener("input", () => portal.setSearch(availSearch.value));
  }

  // --- Signing Key Vault ---
  function formatCountdown(secs) {
    const s = Math.max(0, Math.floor(secs));
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  function updateCountdownDisplay() {
    if (!latestVault || !latestVault.auto_rotate) return;
    const ar = latestVault.auto_rotate;
    const interval = Number(ar.interval_seconds || 0);
    if (!ar.enabled || interval <= 0 || !ar.next_rotation_at) {
      if (vaultCountdownLabel) vaultCountdownLabel.textContent = "Auto-rotate: Off";
      if (vaultCountdownBar) vaultCountdownBar.style.width = "0%";
      if (kpiAutoBadge) {
        kpiAutoBadge.textContent = "Manual";
        kpiAutoBadge.className = "badge";
      }
      if (kpiKeyFoot) kpiKeyFoot.textContent = "Click to rotate or configure schedule →";
      return;
    }
    const remaining = Math.max(0, Number(ar.next_rotation_at) - Math.floor(Date.now() / 1000));
    const pct = Math.max(0, Math.min(100, Math.round(((interval - remaining) / interval) * 100)));
    if (vaultCountdownLabel) vaultCountdownLabel.textContent = `Next auto-rotate in ${formatCountdown(remaining)}`;
    if (vaultCountdownBar) vaultCountdownBar.style.width = `${pct}%`;
    if (kpiAutoBadge) {
      kpiAutoBadge.textContent = `Auto ${interval}s`;
      kpiAutoBadge.className = "badge badge-ok";
    }
    if (kpiKeyFoot) kpiKeyFoot.textContent = `Next rotation in ${formatCountdown(remaining)} →`;
    if (remaining === 0) {
      loadVaultOnly();
    }
  }

  function renderKeyVault(vault) {
    latestVault = vault;
    const chalList = vault.challenge_keys || [];
    const oidcList = vault.oidc_keys || [];
    const activeChal = chalList.find((k) => k.kid === vault.active_kid);
    const activeOidc = oidcList.find((k) => k.kid === vault.active_oidc_kid);

    if (kpiActiveKid) kpiActiveKid.textContent = vault.active_kid || "—";
    if (vaultChalKidEl) vaultChalKidEl.textContent = vault.active_kid || "—";
    if (vaultChalThumbEl) {
      vaultChalThumbEl.textContent = `SHA-256 Thumbprint: ${activeChal ? activeChal.thumbprint : "—"}`;
    }
    if (vaultOidcKidEl) vaultOidcKidEl.textContent = vault.active_oidc_kid || "—";
    if (vaultOidcThumbEl) {
      vaultOidcThumbEl.textContent = `SHA-256 Thumbprint: ${activeOidc ? activeOidc.thumbprint : "—"}`;
    }

    const ar = vault.auto_rotate || {};
    document.querySelectorAll("[data-rotate-interval]").forEach((btn) => {
      const iv = Number(btn.dataset.rotateInterval || 0);
      btn.setAttribute("aria-pressed", iv === Number(ar.interval_seconds || 0) ? "true" : "false");
    });
    if (autoSyncToggle && typeof ar.sync_connected === "boolean") {
      autoSyncToggle.checked = ar.sync_connected;
    }
    if (includeOidcToggle && typeof ar.include_oidc === "boolean") {
      includeOidcToggle.checked = ar.include_oidc;
    }

    if (vaultSyncReport) {
      const sync = vault.sync || ar.last_sync;
      if (sync) {
        const synced = (sync.synced_ports || []).map((s) => s.port).join(", ") || "none";
        const failedCount = (sync.failed_ports || []).length;
        vaultSyncReport.textContent = `Last Sync (${sync.kid || vault.active_kid}): ${sync.pinned_agents || 0}/${sync.agent_count || 0} host agent(s) · ESP32 ports: ${synced}${failedCount ? ` (${failedCount} slot full/err)` : ""}`;
      } else {
        vaultSyncReport.textContent = `Connected Local Authenticators: ${vault.connected_agents ?? 0}. Rotating pushes keys automatically when sync is enabled.`;
      }
    }

    if (keyRingBody) {
      keyRingBody.replaceChildren();
      const combined = [...chalList, ...oidcList];
      if (!combined.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 6;
        td.className = "muted";
        td.textContent = "No signing keys recorded.";
        tr.appendChild(td);
        keyRingBody.appendChild(tr);
      } else {
        combined.forEach((k) => {
          const tr = document.createElement("tr");
          const thKid = document.createElement("th");
          thKid.className = "mono";
          thKid.textContent = k.kid;

          const tdPurpose = document.createElement("td");
          tdPurpose.dataset.label = "Purpose";
          tdPurpose.innerHTML =
            k.purpose === "oidc_jwt"
              ? '<span class="badge badge-accent">OIDC JWT</span>'
              : '<span class="badge">Challenge Sig</span>';

          const tdThumb = document.createElement("td");
          tdThumb.dataset.label = "Thumbprint";
          const copyBtn = document.createElement("button");
          copyBtn.type = "button";
          copyBtn.className = "btn btn-secondary btn-sm mono";
          copyBtn.textContent = k.thumbprint || "—";
          copyBtn.title = "Copy thumbprint";
          copyBtn.addEventListener("click", () => window.BTP3UI && window.BTP3UI.copyText(k.thumbprint, "Key thumbprint"));
          tdThumb.appendChild(copyBtn);

          const tdStatus = document.createElement("td");
          tdStatus.dataset.label = "Status";
          const stCls = k.status === "active" ? "badge-ok" : k.status === "overlap" ? "badge-warn" : "badge-err";
          tdStatus.innerHTML = `<span class="badge ${stCls}">${k.status}</span>`;

          const tdCreated = document.createElement("td");
          tdCreated.dataset.label = "Created";
          tdCreated.textContent = window.BTP3UI ? window.BTP3UI.formatUnixTime(k.created_at) : String(k.created_at || "—");

          const tdAct = document.createElement("td");
          tdAct.dataset.label = "Action";
          if (k.status === "overlap") {
            const revBtn = document.createElement("button");
            revBtn.type = "button";
            revBtn.className = "btn btn-danger btn-sm";
            revBtn.textContent = "Revoke";
            revBtn.addEventListener("click", async () => {
              const ok = window.BTP3UI
                ? await window.BTP3UI.confirm({
                    title: "Revoke Overlap Signing Key",
                    body: `Revoke '${k.kid}' (${k.purpose})? It will be removed from future signature verification & JWKS.`,
                    confirmLabel: "Revoke Key",
                    dangerous: true,
                  })
                : true;
              if (!ok) return;
              revBtn.disabled = true;
              try {
                const res = await postJson("/api/keys/revoke", { kid: k.kid, purpose: k.purpose });
                renderKeyVault(res);
                toast(`Revoked key ${k.kid}`, "warn");
              } catch (err) {
                toast(err.message, "err");
                revBtn.disabled = false;
              }
            });
            tdAct.appendChild(revBtn);
          } else {
            tdAct.innerHTML = '<span class="muted">—</span>';
          }

          tr.append(thKid, tdPurpose, tdThumb, tdStatus, tdCreated, tdAct);
          keyRingBody.appendChild(tr);
        });
      }
    }

    updateCountdownDisplay();
    if (!countdownTimerId) {
      countdownTimerId = window.setInterval(updateCountdownDisplay, 1000);
    }
  }

  async function loadVaultOnly() {
    try {
      const res = await fetch("/api/keys/idp-challenge");
      const data = await res.json();
      renderKeyVault(data);
    } catch {}
  }

  if (copyChalThumbBtn) {
    copyChalThumbBtn.addEventListener("click", () => {
      const active = (latestVault?.challenge_keys || []).find((k) => k.kid === latestVault?.active_kid);
      window.BTP3UI && window.BTP3UI.copyText(active?.thumbprint || "", "Challenge key thumbprint");
    });
  }
  if (copyOidcThumbBtn) {
    copyOidcThumbBtn.addEventListener("click", () => {
      const active = (latestVault?.oidc_keys || []).find((k) => k.kid === latestVault?.active_oidc_kid);
      window.BTP3UI && window.BTP3UI.copyText(active?.thumbprint || "", "OIDC key thumbprint");
    });
  }

  async function triggerRotate(purpose) {
    const kidVal = vaultCustomKidIn ? vaultCustomKidIn.value.trim() : "";
    const syncConnected = autoSyncToggle ? autoSyncToggle.checked : true;
    try {
      const payload = { purpose, sync_connected: syncConnected };
      if (kidVal && purpose === "challenge_sig") payload.kid = kidVal;
      const data = await postJson("/api/keys/rotate-challenge", payload);
      if (vaultCustomKidIn) vaultCustomKidIn.value = "";
      renderKeyVault(data);
      const msg = `Rotated signing key -> Challenge: ${data.active_kid} · OIDC: ${data.active_oidc_kid}`;
      setStatus(msg, "ok");
      toast(msg, "ok");
      await loadAuditOnly();
    } catch (err) {
      setStatus(`Key rotation failed: ${err.message}`, "err");
      toast(err.message, "err");
    }
  }

  if (rotateKeyBtn) rotateKeyBtn.addEventListener("click", () => triggerRotate("challenge_sig"));
  if (rotateOidcBtn) rotateOidcBtn.addEventListener("click", () => triggerRotate("oidc_jwt"));
  if (rotateBothBtn) rotateBothBtn.addEventListener("click", () => triggerRotate("both"));

  if (syncKeysBtn) {
    syncKeysBtn.addEventListener("click", async () => {
      syncKeysBtn.disabled = true;
      try {
        const data = await postJson("/api/keys/sync", { sync_devices: true });
        renderKeyVault(data);
        const s = data.sync || {};
        const msg = `Synced ${data.active_kid} to ${s.pinned_agents || 0} agent(s) & ${(s.synced_ports || []).length} ESP32 device(s).`;
        setStatus(msg, "ok");
        toast(msg, "ok");
      } catch (err) {
        setStatus(`Key sync failed: ${err.message}`, "err");
        toast(err.message, "err");
      } finally {
        syncKeysBtn.disabled = false;
      }
    });
  }

  async function updateAutoRotate(intervalSeconds) {
    try {
      const data = await postJson("/api/keys/auto-rotate", {
        interval_seconds: intervalSeconds,
        sync_connected: autoSyncToggle ? autoSyncToggle.checked : true,
        include_oidc: includeOidcToggle ? includeOidcToggle.checked : false,
      });
      renderKeyVault(data);
      const label = intervalSeconds > 0 ? `Auto-rotation enabled every ${intervalSeconds}s.` : "Auto-rotation disabled (manual mode).";
      toast(label, "ok");
      await loadAuditOnly();
    } catch (err) {
      toast(err.message, "err");
    }
  }

  document.querySelectorAll("[data-rotate-interval]").forEach((btn) => {
    btn.addEventListener("click", () => updateAutoRotate(Number(btn.dataset.rotateInterval || 0)));
  });
  if (autoSyncToggle) {
    autoSyncToggle.addEventListener("change", () => {
      updateAutoRotate(Number(latestVault?.auto_rotate?.interval_seconds || 0));
    });
  }
  if (includeOidcToggle) {
    includeOidcToggle.addEventListener("change", () => {
      updateAutoRotate(Number(latestVault?.auto_rotate?.interval_seconds || 0));
    });
  }

  // --- Audit Filtering ---
  function renderAudit(events) {
    latestAudit = events || [];
    const q = (auditSearch ? auditSearch.value : "").trim().toLowerCase();
    const filtered = latestAudit.filter((ev) => {
      if (!q) return true;
      return `${ev.action} ${ev.actor_type} ${ev.outcome} ${ev.target_id} ${ev.details_json}`.toLowerCase().includes(q);
    });
    auditBody.replaceChildren();
    if (!filtered.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "muted";
      td.textContent = "No matching audit activity.";
      tr.appendChild(td);
      auditBody.appendChild(tr);
      return;
    }
    filtered.slice(0, 40).forEach((ev) => {
      const tr = document.createElement("tr");
      const thAct = document.createElement("th");
      thAct.className = "mono";
      thAct.textContent = ev.action;

      const tdTime = document.createElement("td");
      tdTime.dataset.label = "Time";
      tdTime.textContent = window.BTP3UI ? window.BTP3UI.formatUnixTime(ev.timestamp) : String(ev.timestamp || "");

      const tdActor = document.createElement("td");
      tdActor.dataset.label = "Actor";
      tdActor.textContent = ev.actor_type || "system";

      const tdOut = document.createElement("td");
      tdOut.dataset.label = "Outcome";
      const cls = ev.outcome === "success" ? "badge-ok" : ev.outcome === "empty" ? "badge-warn" : "badge-err";
      tdOut.innerHTML = `<span class="badge ${cls}">${ev.outcome}</span>`;

      const tdTarget = document.createElement("td");
      tdTarget.dataset.label = "Target";
      tdTarget.innerHTML = `<code class="mono">${ev.target_id || "—"}</code>`;

      const tdDet = document.createElement("td");
      tdDet.dataset.label = "Details";
      tdDet.className = "mono";
      tdDet.style.fontSize = "0.78rem";
      tdDet.textContent = ev.details_json || "{}";

      tr.append(tdTime, thAct, tdActor, tdOut, tdTarget, tdDet);
      auditBody.appendChild(tr);
    });
  }

  async function loadAuditOnly() {
    try {
      const res = await fetch("/api/audit");
      const data = await res.json();
      renderAudit(data.events || []);
    } catch {}
  }

  if (auditSearch) {
    auditSearch.addEventListener("input", () => renderAudit(latestAudit));
  }

  // --- Full Refresh ---
  async function loadAll() {
    const [credRes, pairRes, auditRes, keyRes] = await Promise.all([
      fetch("/api/credentials").then((r) => r.json()),
      fetch("/api/pairings").then((r) => r.json()),
      fetch("/api/audit").then((r) => r.json()),
      fetch("/api/keys/idp-challenge").then((r) => r.json()),
    ]);

    const creds = credRes.credentials || [];
    const activeCreds = creds.filter((c) => c.status === "active");
    if (kpiRegCount) kpiRegCount.textContent = String(activeCreds.length);
    if (kpiRegFoot) kpiRegFoot.textContent = `${creds.length} total (${creds.length - activeCreds.length} revoked/suspended) →`;

    renderKeyVault(keyRes);

    // Credentials snapshot table
    credsBody.replaceChildren();
    if (!creds.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 7;
      td.className = "muted";
      td.textContent = "No registered ESP32s yet.";
      tr.appendChild(td);
      credsBody.appendChild(tr);
    } else {
      for (const c of creds) {
        const tr = document.createElement("tr");
        const stCls = c.status === "active" ? "badge-ok" : "badge-err";
        tr.innerHTML = `
          <th><code class="mono">${c.credential_id}</code></th>
          <td data-label="Owner">${c.display_name || "—"} ${c.locked_identity ? '<span class="badge badge-ok">Locked</span>' : ""}</td>
          <td data-label="Device Label">${c.device_label || "—"}</td>
          <td data-label="Status"><span class="badge ${stCls}">${c.status}</span></td>
          <td data-label="Counter" class="tabular">${c.sign_counter}</td>
          <td data-label="Live"><span class="badge ${c.live_connected ? "badge-ok" : "badge-warn"}">${c.live_connected ? "Online" : "Offline"}</span></td>
        `;
        const act = document.createElement("td");
        act.dataset.label = "Actions";
        const rowDiv = document.createElement("div");
        rowDiv.className = "row";

        const nextStatus = c.status === "active" ? "revoked" : "active";
        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = c.status === "active" ? "btn btn-secondary btn-sm" : "btn btn-ok btn-sm";
        toggleBtn.textContent = c.status === "active" ? "Revoke" : "Reactivate";
        toggleBtn.addEventListener("click", async () => {
          await postJson(`/api/credentials/${c.credential_id}/status`, { status: nextStatus });
          await loadAll();
          await portal.scanDevices();
        });

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-danger btn-sm";
        delBtn.textContent = "Delete";
        delBtn.addEventListener("click", async () => {
          const ok = window.BTP3UI
            ? await window.BTP3UI.confirm({
                title: "Delete ESP32 Registration",
                body: `Permanently delete '${c.display_name}' (${c.credential_id})? This frees the ESP32 hardware/virtual slot for fresh registration.`,
                confirmLabel: "Delete Registration",
                dangerous: true,
              })
            : true;
          if (!ok) return;
          const dr = await fetch(`/api/credentials/${c.credential_id}`, { method: "DELETE" });
          if (dr.ok) {
            toast(`Deleted registration ${c.credential_id}.`, "ok");
            await portal.scanDevices();
            await loadAll();
          }
        });

        rowDiv.append(toggleBtn, delBtn);
        act.appendChild(rowDiv);
        tr.appendChild(act);
        credsBody.appendChild(tr);
      }
    }

    // Host Pairings
    const allPairings = pairRes.pairings || [];
    const activePairings = allPairings.filter((p) => p.status === "active");
    const revokedPairings = allPairings.filter((p) => p.status !== "active");

    pairingsBody.replaceChildren();
    if (activePairings.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 5;
      td.className = "muted";
      td.textContent = "No active host trust pairings.";
      tr.appendChild(td);
      pairingsBody.appendChild(tr);
    } else {
      for (const p of activePairings) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <th><code class="mono">${p.host_key_id}</code></th>
          <td data-label="Credential"><code class="mono">${p.credential_id}</code></td>
          <td data-label="Host"><code class="mono">${p.lae_key_id}</code></td>
          <td data-label="Status"><span class="badge badge-ok">${p.status}</span></td>
        `;
        const act = document.createElement("td");
        act.dataset.label = "Action";
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn btn-danger btn-sm";
        btn.textContent = "Revoke";
        btn.addEventListener("click", async () => {
          await postJson(`/api/pairings/${p.host_key_id}/status`, { status: "revoked" });
          toast(`Revoked host pairing ${p.host_key_id}`, "warn");
          await loadAll();
        });
        act.appendChild(btn);
        tr.appendChild(act);
        pairingsBody.appendChild(tr);
      }
    }

    if (revokedPairingsSummary && revokedPairingsBody) {
      revokedPairingsSummary.textContent = `Revoked Pairings History (${revokedPairings.length})`;
      if (revokedPairingsPanel && revokedPairings.length === 0) revokedPairingsPanel.open = false;
      revokedPairingsBody.replaceChildren();
      for (const p of revokedPairings) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <th><code class="mono">${p.host_key_id}</code></th>
          <td data-label="Credential"><code class="mono">${p.credential_id}</code></td>
          <td data-label="Host"><code class="mono">${p.lae_key_id}</code></td>
          <td data-label="Status"><span class="badge badge-err">${p.status}</span></td>
        `;
        revokedPairingsBody.appendChild(tr);
      }
    }

    renderAudit(auditRes.events || []);
    await cachePanel.refresh();
    cachePanel.syncPortsFromProbe(portal.getLatestProbe());
  }

  probeBtn.addEventListener("click", async () => {
    probeBtn.disabled = true;
    try {
      const p = await portal.scanDevices();
      cachePanel.syncPortsFromProbe(p);
      await loadAll();
    } finally {
      probeBtn.disabled = false;
    }
  });

  refreshBtn.addEventListener("click", async () => {
    refreshBtn.disabled = true;
    try {
      await loadAll();
      toast("Control panel refreshed.", "ok", 2200);
    } finally {
      refreshBtn.disabled = false;
    }
  });

  window.BTP3DevicePortal.bindExitButton(exitBtn, setStatus);

  (async () => {
    const p = await portal.scanDevices();
    cachePanel.syncPortsFromProbe(p);
    await loadAll();
  })();
})();
