(() => {
  const statusEl = document.getElementById("reg-status");
  const tableBody = document.getElementById("reg-table-body");
  const searchIn = document.getElementById("reg-search");
  const scanBtn = document.getElementById("btn-reg-scan");
  const refreshBtn = document.getElementById("btn-reg-refresh");
  const exitBtn = document.getElementById("btn-exit-portal");

  const kpiTotal = document.getElementById("reg-kpi-total");
  const kpiActive = document.getElementById("reg-kpi-active");
  const kpiOnline = document.getElementById("reg-kpi-online");
  const kpiOnlineFoot = document.getElementById("reg-kpi-online-foot");
  const kpiRevoked = document.getElementById("reg-kpi-revoked");

  let allCreds = [];
  let filterMode = "all";

  function setStatus(msg, kind = "ok") {
    if (!statusEl) return;
    if (!msg) {
      statusEl.hidden = true;
      return;
    }
    statusEl.hidden = false;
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

  function renderTable() {
    const q = (searchIn ? searchIn.value : "").trim().toLowerCase();
    const filtered = allCreds.filter((c) => {
      if (filterMode === "active" && c.status !== "active") return false;
      if (filterMode === "revoked" && c.status === "active") return false;
      if (filterMode === "usb" && c.transport === "virtual") return false;
      if (filterMode === "virtual" && c.transport !== "virtual") return false;
      if (q) {
        const hay = [
          c.owner_name,
          c.display_name,
          c.device_label,
          c.credential_id,
          c.puf_fingerprint,
          c.port,
          c.status,
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    tableBody.replaceChildren();
    if (!filtered.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 7;
      td.className = "muted";
      td.textContent =
        allCreds.length === 0
          ? "No registered ESP32s found yet. Click + Register New ESP32 to enroll one."
          : "No registrations match the current search/filter.";
      tr.appendChild(td);
      tableBody.appendChild(tr);
      return;
    }

    for (const c of filtered) {
      const tr = document.createElement("tr");

      const thOwner = document.createElement("th");
      const nameWrap = document.createElement("div");
      nameWrap.style.display = "flex";
      nameWrap.style.alignItems = "center";
      nameWrap.style.gap = "0.4rem";
      nameWrap.style.flexWrap = "wrap";
      const ownerTxt = document.createElement("span");
      ownerTxt.textContent = c.display_name || c.owner_name || "Unknown";
      nameWrap.appendChild(ownerTxt);
      if (c.locked_identity) {
        const lockBadge = document.createElement("span");
        lockBadge.className = "badge badge-ok";
        lockBadge.title = "Registered ESP32 name is locked and cannot be renamed";
        lockBadge.textContent = "Name Locked";
        nameWrap.appendChild(lockBadge);
      }
      thOwner.appendChild(nameWrap);

      const tdDev = document.createElement("td");
      tdDev.dataset.label = "Device Label & ID";
      tdDev.innerHTML = `
        <div style="font-weight:650;">${c.device_label || c.device_number || "—"}</div>
        <div class="muted mono" style="font-size:0.78rem;">${c.credential_id}</div>
      `;

      const tdPuf = document.createElement("td");
      tdPuf.dataset.label = "PUF Fingerprint";
      if (c.puf_fingerprint) {
        const fpBtn = document.createElement("button");
        fpBtn.type = "button";
        fpBtn.className = "btn btn-secondary btn-sm mono";
        fpBtn.textContent = c.puf_fingerprint;
        fpBtn.title = "Copy PUF key fingerprint";
        fpBtn.addEventListener("click", () => window.BTP3UI && window.BTP3UI.copyText(c.puf_fingerprint, "PUF fingerprint"));
        tdPuf.appendChild(fpBtn);
      } else {
        tdPuf.innerHTML = '<span class="muted">—</span>';
      }

      const tdPort = document.createElement("td");
      tdPort.dataset.label = "Transport & Port";
      const trCls = c.transport === "virtual" ? "badge-accent" : "badge-ok";
      const trTxt = c.transport === "virtual" ? "Virtual" : "USB";
      const liveBadge = c.live_connected
        ? '<span class="badge badge-ok">Online</span>'
        : '<span class="badge badge-warn">Offline</span>';
      tdPort.innerHTML = `
        <div class="row" style="gap:0.3rem;">
          <span class="badge ${trCls}">${trTxt}</span>
          ${liveBadge}
        </div>
        <div class="muted mono" style="font-size:0.78rem;margin-top:0.2rem;">${c.port || "—"}</div>
      `;

      const tdMeta = document.createElement("td");
      tdMeta.dataset.label = "Counter / Pairings";
      tdMeta.innerHTML = `
        <div class="tabular">Counter: <strong>${c.sign_counter ?? 0}</strong></div>
        <div class="muted" style="font-size:0.78rem;">Pairings: ${c.active_pairings ?? 0} active / ${c.total_pairings ?? 0} total</div>
      `;

      const tdSt = document.createElement("td");
      tdSt.dataset.label = "Status";
      const stCls = c.status === "active" ? "badge-ok" : c.status === "suspended" ? "badge-warn" : "badge-err";
      const created = window.BTP3UI ? window.BTP3UI.formatUnixTime(c.created_at) : "";
      tdSt.innerHTML = `
        <span class="badge ${stCls}">${c.status}</span>
        <div class="muted" style="font-size:0.76rem;margin-top:0.2rem;">${created}</div>
      `;

      const tdAct = document.createElement("td");
      tdAct.dataset.label = "Actions";
      const rowDiv = document.createElement("div");
      rowDiv.className = "row";

      if (c.status === "active") {
        const suspBtn = document.createElement("button");
        suspBtn.type = "button";
        suspBtn.className = "btn btn-secondary btn-sm";
        suspBtn.textContent = "Suspend";
        suspBtn.addEventListener("click", async () => {
          await postJson(`/api/credentials/${c.credential_id}/status`, { status: "suspended" });
          toast(`Suspended ${c.display_name}`, "warn");
          await loadRegistrations();
        });
        rowDiv.appendChild(suspBtn);
      } else {
        const reactBtn = document.createElement("button");
        reactBtn.type = "button";
        reactBtn.className = "btn btn-ok btn-sm";
        reactBtn.textContent = "Activate";
        reactBtn.addEventListener("click", async () => {
          await postJson(`/api/credentials/${c.credential_id}/status`, { status: "active" });
          toast(`Activated ${c.display_name}`, "ok");
          await loadRegistrations();
        });
        rowDiv.appendChild(reactBtn);
      }

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-danger btn-sm";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", async () => {
        const ok = window.BTP3UI
          ? await window.BTP3UI.confirm({
              title: "Delete ESP32 Registration",
              body: `Permanently delete '${c.display_name}' (${c.credential_id})? Once deleted, that ESP32 can be registered again under a new name.`,
              confirmLabel: "Delete Registration",
              dangerous: true,
            })
          : true;
        if (!ok) return;
        const dr = await fetch(`/api/credentials/${c.credential_id}`, { method: "DELETE" });
        if (dr.ok) {
          toast(`Removed registration ${c.display_name}. Hardware slot is now free.`, "ok");
          await loadRegistrations();
        }
      });

      rowDiv.appendChild(delBtn);
      tdAct.appendChild(rowDiv);

      tr.append(thOwner, tdDev, tdPuf, tdPort, tdMeta, tdSt, tdAct);
      tableBody.appendChild(tr);
    }
  }

  function updateKPIs() {
    const total = allCreds.length;
    const active = allCreds.filter((c) => c.status === "active").length;
    const online = allCreds.filter((c) => c.live_connected).length;
    const revoked = total - active;
    if (kpiTotal) kpiTotal.textContent = String(total);
    if (kpiActive) kpiActive.textContent = String(active);
    if (kpiOnline) kpiOnline.textContent = String(online);
    if (kpiRevoked) kpiRevoked.textContent = String(revoked);
  }

  async function loadRegistrations() {
    try {
      const res = await fetch("/api/credentials");
      const data = await res.json();
      allCreds = data.credentials || [];
      updateKPIs();
      renderTable();
    } catch (err) {
      setStatus(`Failed loading registrations: ${err.message}`, "err");
    }
  }

  async function scanPresence() {
    if (scanBtn) scanBtn.disabled = true;
    try {
      const pRes = await postJson("/api/devices/probe", {});
      await loadRegistrations();
      if (kpiOnlineFoot) kpiOnlineFoot.textContent = `Scanned (${pRes.roundtrip_ms || 0} ms)`;
      toast(`Hardware presence synced (${pRes.connected_credentials?.length || 0} online).`, "ok");
    } catch (err) {
      setStatus(`Hardware scan failed: ${err.message}`, "err");
      toast(err.message, "err");
    } finally {
      if (scanBtn) scanBtn.disabled = false;
    }
  }

  document.querySelectorAll("[data-reg-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-reg-filter]").forEach((b) => {
        b.setAttribute("aria-pressed", b === btn ? "true" : "false");
      });
      filterMode = btn.dataset.regFilter || "all";
      renderTable();
    });
  });

  if (searchIn) searchIn.addEventListener("input", renderTable);
  if (scanBtn) scanBtn.addEventListener("click", scanPresence);
  if (refreshBtn) refreshBtn.addEventListener("click", loadRegistrations);
  if (window.BTP3UI && exitBtn) window.BTP3UI.bindExitButton(exitBtn, setStatus);

  scanPresence();
})();
