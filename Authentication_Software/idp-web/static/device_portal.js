window.BTP3DevicePortal = (() => {
  function bindExitButton(exitBtn, onStatus) {
    if (window.BTP3UI && typeof window.BTP3UI.bindExitButton === "function") {
      window.BTP3UI.bindExitButton(exitBtn, onStatus);
    }
  }

  function toast(msg, kind = "ok") {
    if (window.BTP3UI && typeof window.BTP3UI.toast === "function") {
      window.BTP3UI.toast(msg, kind);
    }
  }

  function _normalizeError(data, fallback) {
    return (data && (data.message || data.error)) || fallback;
  }

  function mount(options) {
    const {
      listEl,
      summaryEl,
      diagnosticsEl = null,
      virtualControlsEl = null,
      inlineEnrollForm = true,
      onQuickEnroll = null,
      onStatus = () => {},
      onDeviceChange = () => {},
      onStatsChange = () => {},
    } = options;

    let virtualState = { enabled: false, devices: [] };
    let lastProbeData = null;
    let filterMode = "all";
    let searchQuery = "";
    let customCount = 2;
    let customPrefix = "";
    let customBusy = false;

    function computeStats(probeData) {
      const scanned = (probeData && probeData.scanned_devices) || [];
      const unresponsive = (probeData && probeData.unresponsive_ports) || [];
      let lockedCount = 0;
      let readyCount = 0;
      let usbCount = 0;
      let virtualCount = 0;
      for (const dev of scanned) {
        if (dev.registered) lockedCount += 1;
        else readyCount += 1;
        if (dev.transport === "virtual") virtualCount += 1;
        else usbCount += 1;
      }
      return {
        totalScanned: scanned.length,
        lockedCount,
        readyCount,
        usbCount,
        virtualCount,
        unresponsiveCount: unresponsive.length,
        agentCount: Number((probeData && probeData.agent_count) || 0),
        roundtripMs: (probeData && probeData.roundtrip_ms) != null ? probeData.roundtrip_ms : null,
        scannedDevices: scanned,
        unresponsivePorts: unresponsive,
      };
    }

    function renderDiagnostics(unresponsive) {
      if (!diagnosticsEl) return;
      if (!unresponsive || !unresponsive.length) {
        diagnosticsEl.hidden = true;
        diagnosticsEl.replaceChildren();
        return;
      }
      diagnosticsEl.hidden = false;
      diagnosticsEl.replaceChildren();
      const box = document.createElement("div");
      box.className = "status-box status-err";
      box.style.marginBlockEnd = "0";
      const title = document.createElement("div");
      title.textContent = `Serial Port Attention (${unresponsive.length} unresponsive):`;
      box.appendChild(title);
      unresponsive.forEach((u) => {
        const line = document.createElement("div");
        line.style.fontWeight = "500";
        line.style.marginTop = "0.25rem";
        line.textContent = `${u.port || "USB"} (${u.usb_description || "USB-UART"}): ${u.reason || "No response"}`;
        box.appendChild(line);
      });
      diagnosticsEl.appendChild(box);
    }

    function renderDeviceList(probeData) {
      lastProbeData = probeData;
      const stats = computeStats(probeData);
      onStatsChange(stats);

      const scanned = stats.scannedDevices;
      const unresponsive = stats.unresponsivePorts;

      if (summaryEl) {
        if (stats.agentCount === 0) {
          summaryEl.textContent = "Local Authenticator Offline";
          summaryEl.className = "badge badge-err";
        } else if (scanned.length > 0) {
          summaryEl.textContent = `${scanned.length} ESP32${scanned.length === 1 ? "" : "s"} (${stats.usbCount} USB · ${stats.virtualCount} Virtual)`;
          summaryEl.className = "badge badge-ok";
        } else if (unresponsive.length > 0) {
          summaryEl.textContent = `${unresponsive.length} serial port issue(s)`;
          summaryEl.className = "badge badge-err";
        } else {
          summaryEl.textContent = "0 ESP32s detected";
          summaryEl.className = "badge badge-warn";
        }
      }

      renderDiagnostics(unresponsive);
      if (!listEl) return;
      listEl.replaceChildren();

      const filtered = scanned.filter((dev) => {
        if (filterMode === "ready" && dev.registered) return false;
        if (filterMode === "locked" && !dev.registered) return false;
        if (searchQuery) {
          const hay = [
            dev.display_name,
            dev.device_label,
            dev.port,
            dev.reported_credential_id,
            dev.usb_serial,
            dev.transport,
          ]
            .filter(Boolean)
            .join(" ")
            .toLowerCase();
          if (!hay.includes(searchQuery)) return false;
        }
        return true;
      });

      if (filtered.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.style.gridColumn = "1 / -1";
        empty.innerHTML =
          scanned.length === 0
            ? "<strong>No connected ESP32 hardware found.</strong> Plug in an ESP32 via USB or create Virtual ESP32s below, then click <strong>Scan ESP32 Hardware</strong>."
            : "<strong>No ESP32 matches the current filter.</strong> Try switching filter pills or clearing the search box.";
        listEl.appendChild(empty);
        return;
      }

      filtered.forEach((dev, idx) => {
        const isLocked = Boolean(dev.registered);
        const card = document.createElement("article");
        card.className = `device-card ${isLocked ? "device-card--locked" : "device-card--ready"}`;

        const head = document.createElement("div");
        head.className = "device-card-head";

        const titleWrap = document.createElement("div");
        const title = document.createElement("div");
        title.className = "device-title";
        title.textContent = isLocked
          ? `${dev.display_name || "Registered Owner"}`
          : `Blank ESP32 (#${idx + 1})`;
        const sub = document.createElement("div");
        sub.className = "muted";
        sub.textContent = isLocked
          ? dev.device_label || dev.reported_credential_id || "Registered ESP32"
          : `Port ${dev.port}`;
        titleWrap.append(title, sub);

        const badgeStack = document.createElement("div");
        badgeStack.className = "row";
        badgeStack.style.gap = "0.3rem";
        const trBadge = document.createElement("span");
        trBadge.className = `badge ${dev.transport === "virtual" ? "badge-accent" : "badge-ok"}`;
        trBadge.textContent = dev.transport === "virtual" ? "Virtual" : "USB";
        badgeStack.appendChild(trBadge);

        const stateBadge = document.createElement("span");
        stateBadge.className = `badge ${isLocked ? "badge-ok" : "badge-warn"}`;
        stateBadge.textContent = isLocked ? "Name Locked" : "Ready";
        badgeStack.appendChild(stateBadge);

        head.append(titleWrap, badgeStack);
        card.appendChild(head);

        const meta = document.createElement("div");
        meta.className = "device-meta";
        const credShow =
          dev.reported_credential_id && dev.reported_credential_id !== "cred_esp32_unprovisioned"
            ? dev.reported_credential_id
            : "unprovisioned";
        meta.innerHTML = `
          <div>Port: <code class="mono">${dev.port || "—"}</code> · FW <code class="mono">${dev.firmware_version || "0.1.0"}</code></div>
          <div>Device ID: <code class="mono">${credShow}</code></div>
        `;
        card.appendChild(meta);

        if (isLocked) {
          const foot = document.createElement("div");
          foot.className = "row";
          foot.style.justifyContent = "space-between";
          foot.style.marginTop = "0.25rem";

          const lockNote = document.createElement("span");
          lockNote.className = "muted";
          lockNote.style.fontSize = "0.8rem";
          lockNote.textContent = "Registered name is immutable.";

          const link = document.createElement("a");
          link.className = "btn btn-secondary btn-sm";
          link.href = "/registrations";
          link.textContent = "Manage →";

          foot.append(lockNote, link);
          card.appendChild(foot);
        } else if (typeof onQuickEnroll === "function") {
          const actRow = document.createElement("div");
          actRow.className = "row";
          actRow.style.justifyContent = "flex-end";
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "btn btn-sm";
          btn.textContent = "Register ESP32";
          btn.addEventListener("click", () => onQuickEnroll(dev));
          actRow.appendChild(btn);
          card.appendChild(actRow);
        } else if (inlineEnrollForm) {
          const form = document.createElement("form");
          form.className = "field-stack";
          form.style.gap = "0.45rem";

          const nameIn = document.createElement("input");
          nameIn.type = "text";
          nameIn.required = true;
          nameIn.placeholder = "Owner Name (locked once enrolled)";

          const row2 = document.createElement("div");
          row2.className = "row";
          const labelIn = document.createElement("input");
          labelIn.type = "text";
          labelIn.placeholder = "Label (e.g. desk-01)";
          labelIn.style.flex = "1 1 110px";

          const idIn = document.createElement("input");
          idIn.type = "text";
          idIn.placeholder = "Custom Device ID (opt)";
          idIn.style.flex = "1 1 120px";
          row2.append(labelIn, idIn);

          const submitBtn = document.createElement("button");
          submitBtn.type = "submit";
          submitBtn.className = "btn btn-sm";
          submitBtn.textContent = "Register & Pair ESP32";

          form.append(nameIn, row2, submitBtn);
          form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const owner = nameIn.value.trim();
            if (!owner) {
              nameIn.focus();
              return;
            }
            submitBtn.disabled = true;
            submitBtn.textContent = "Enrolling PUF Keys…";
            onStatus(`Enrolling ESP32 on ${dev.port} for ${owner}…`, "warn");
            try {
              const res = await fetch("/api/devices/enroll-port", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  port: dev.port,
                  display_name: owner,
                  device_label: labelIn.value.trim(),
                  device_id: idIn.value.trim(),
                  force: true,
                }),
              });
              const data = await res.json().catch(() => ({}));
              if (!res.ok) throw new Error(_normalizeError(data, `HTTP ${res.status}`));
              const msg = `Registered "${data.display_name}" on ${data.port} (ID: ${data.credential_id}).`;
              onStatus(msg, "ok");
              toast(msg, "ok");
              await scanDevices();
              onDeviceChange(data);
            } catch (err) {
              onStatus(`Registration blocked: ${err.message}`, "err");
              toast(err.message, "err");
              submitBtn.disabled = false;
              submitBtn.textContent = "Register & Pair ESP32";
            }
          });
          card.appendChild(form);
        }

        listEl.appendChild(card);
      });
    }

    function renderVirtualBar() {
      if (!virtualControlsEl) return;
      virtualControlsEl.replaceChildren();
      if (!virtualState.enabled) {
        const msg = document.createElement("div");
        msg.className = "muted";
        msg.textContent = "Virtual ESP32 simulator is unavailable (check compiled esp32_sim binary).";
        virtualControlsEl.appendChild(msg);
        return;
      }

      const builder = document.createElement("div");
      builder.className = "row";
      builder.style.marginBlockEnd = "0.85rem";

      const countIn = document.createElement("input");
      countIn.type = "number";
      countIn.min = "1";
      countIn.max = "10";
      countIn.value = String(customCount);
      countIn.style.inlineSize = "4.6rem";
      countIn.title = "Number of Virtual ESP32s to create";
      countIn.addEventListener("input", () => {
        customCount = Math.max(1, Math.min(10, parseInt(countIn.value || "1", 10) || 1));
      });

      const idIn = document.createElement("input");
      idIn.type = "text";
      idIn.value = customPrefix;
      idIn.placeholder = "Device ID or Prefix (optional, e.g. esp-lab)";
      idIn.style.flex = "1 1 220px";
      idIn.addEventListener("input", () => { customPrefix = idIn.value; });

      const addCustomBtn = document.createElement("button");
      addCustomBtn.type = "button";
      addCustomBtn.className = "btn";
      addCustomBtn.textContent = "+ Add Blank Virtual ESP32(s)";
      addCustomBtn.disabled = customBusy;
      addCustomBtn.addEventListener("click", () => {
        runVirtualAction({
          action: "spawn_custom",
          device_id: customPrefix.trim(),
          count: Math.max(1, Math.min(10, parseInt(countIn.value || "1", 10) || 1)),
          provisioned: false,
        });
      });

      const addBlankBtn = document.createElement("button");
      addBlankBtn.type = "button";
      addBlankBtn.className = "btn btn-secondary";
      addBlankBtn.textContent = "+ Ready Demo ESP32";
      addBlankBtn.disabled = customBusy;
      addBlankBtn.addEventListener("click", () => runVirtualAction({ action: "spawn_demo" }));

      builder.append(countIn, idIn, addCustomBtn, addBlankBtn);
      if (virtualState.devices && virtualState.devices.length > 0) {
        const clearBtn = document.createElement("button");
        clearBtn.type = "button";
        clearBtn.className = "btn btn-danger btn-sm";
        clearBtn.textContent = "Remove All Virtuals";
        clearBtn.disabled = customBusy;
        clearBtn.addEventListener("click", () => runVirtualAction({ action: "clear" }));
        builder.appendChild(clearBtn);
      }
      virtualControlsEl.appendChild(builder);

      if (!virtualState.devices || virtualState.devices.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.textContent = "No Virtual ESP32s currently running. Create one above to test without extra hardware.";
        virtualControlsEl.appendChild(empty);
        return;
      }

      const grid = document.createElement("div");
      grid.className = "device-grid";
      virtualState.devices.forEach((vd, idx) => {
        const card = document.createElement("div");
        card.className = "device-card";

        const head = document.createElement("div");
        head.className = "device-card-head";
        const nameEl = document.createElement("div");
        nameEl.className = "device-title";
        nameEl.textContent = `Virtual #${idx + 1} · ${vd.virtual_device_id || vd.initial_credential_id || vd.kind}`;

        const stBadge = document.createElement("span");
        stBadge.className = "badge badge-ok";
        stBadge.textContent = "Online";
        head.append(nameEl, stBadge);

        const meta = document.createElement("div");
        meta.className = "device-meta";
        meta.innerHTML = `
          <div>Port: <code class="mono">${vd.port || "—"}</code> · PID <code class="mono">${vd.pid || "—"}</code></div>
          <div>Mode: <code class="mono">${vd.kind}</code> · Slot ID: <code class="mono">${vd.virtual_device_id || vd.initial_credential_id || "blank"}</code></div>
        `;

        const actRow = document.createElement("div");
        actRow.className = "row";
        actRow.style.justifyContent = "flex-end";

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-danger btn-sm";
        delBtn.textContent = "Unplug / Remove";
        delBtn.addEventListener("click", () => runVirtualAction({ action: "remove", port: vd.port }));

        actRow.append(delBtn);
        card.append(head, meta, actRow);
        grid.appendChild(card);
      });
      virtualControlsEl.appendChild(grid);
    }

    async function loadVirtualStatus() {
      try {
        const res = await fetch("/api/virtual-devices");
        const data = await res.json();
        virtualState = data || { enabled: false, devices: [] };
        renderVirtualBar();
      } catch {
        // Ignore transient status failures
      }
    }

    async function runVirtualAction(payload) {
      customBusy = true;
      renderVirtualBar();
      onStatus("Updating Virtual ESP32 simulator fleet…", "warn");
      try {
        const res = await fetch("/api/virtual-devices", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(_normalizeError(data, `HTTP ${res.status}`));
        if (payload.action === "spawn_custom") customPrefix = "";
        await loadVirtualStatus();
        if (data.probe) {
          renderDeviceList(data.probe);
        } else {
          await scanDevices();
        }
        onStatus("Virtual ESP32 simulator fleet updated.", "ok");
        toast("Virtual ESP32 simulator fleet updated.", "ok");
        onDeviceChange(data);
      } catch (err) {
        onStatus(`Virtual device error: ${err.message}`, "err");
        toast(err.message, "err");
      } finally {
        customBusy = false;
        renderVirtualBar();
      }
    }

    async function scanDevices() {
      onStatus("Scanning connected USB ports & Virtual ESP32 simulators…", "warn");
      try {
        await loadVirtualStatus();
        const res = await fetch("/api/devices/probe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        const data = await res.json();
        renderDeviceList(data);
        const total = (data.scanned_devices || []).length;
        const unresp = (data.unresponsive_ports || []).length;
        if (data.agent_count === 0) {
          onStatus("Local Authenticator agent is not connected yet. Keep python scripts/run_demo.py running.", "err");
        } else if (total > 0) {
          onStatus(`Scan complete (${data.roundtrip_ms} ms): detected ${total} ESP32 device(s).`, "ok");
        } else if (unresp > 0) {
          onStatus(`USB serial port detected (${unresp}), but handshake failed — check port diagnostics.`, "err");
        } else {
          onStatus("Scan complete: 0 ESP32 devices detected. Plug in a board or add a Virtual ESP32.", "warn");
        }
        return data;
      } catch (err) {
        onStatus(`Scan error: ${err.message}`, "err");
        return null;
      }
    }

    return {
      scanDevices,
      loadVirtualStatus,
      renderDeviceList,
      setFilter(mode) {
        filterMode = mode || "all";
        if (lastProbeData) renderDeviceList(lastProbeData);
      },
      setSearch(q) {
        searchQuery = String(q || "").trim().toLowerCase();
        if (lastProbeData) renderDeviceList(lastProbeData);
      },
      getLatestProbe() {
        return lastProbeData;
      },
    };
  }

  function mountCachePanel({ onStatus = () => {}, onChanged = () => {} } = {}) {
    const panel = document.getElementById("system-cache-panel");
    if (!panel) return { refresh: async () => {}, syncPortsFromProbe: () => {} };

    const summaryEl = document.getElementById("cache-summary");
    const tbody = document.getElementById("cache-table-body");
    const addForm = document.getElementById("cache-add-form");
    const ownerInput = document.getElementById("cache-owner-name");
    const devNumInput = document.getElementById("cache-device-number");
    const portSelect = document.getElementById("cache-port-select");
    const credInput = document.getElementById("cache-credential-id");
    const saveBtn = document.getElementById("btn-save-state");

    function syncPortsFromProbe(probe) {
      if (!portSelect) return;
      const cur = portSelect.value;
      const scanned = (probe && probe.scanned_devices) || [];
      portSelect.replaceChildren();
      const emptyOpt = document.createElement("option");
      emptyOpt.value = "";
      emptyOpt.textContent = "Optional Hardware/Virtual Port";
      portSelect.appendChild(emptyOpt);
      for (const dev of scanned) {
        const opt = document.createElement("option");
        opt.value = dev.port || "";
        const regNote = dev.registered
          ? `[Registered & Locked: ${dev.display_name || "Registered"}]`
          : "[Unprovisioned]";
        opt.textContent = `${dev.port} (${dev.transport === "virtual" ? "Virtual" : "USB"}) — ${regNote}`;
        portSelect.appendChild(opt);
      }
      if (cur && [...portSelect.options].some((o) => o.value === cur)) {
        portSelect.value = cur;
      }
    }

    async function refresh() {
      try {
        const res = await fetch("/api/cache");
        const data = await res.json();
        const entries = data.entries || [];
        if (summaryEl) {
          const savedAt = data.last_saved_at
            ? `Saved ${new Date(data.last_saved_at * 1000).toLocaleTimeString()}`
            : "Unsaved";
          summaryEl.textContent = `${entries.length} cached · ${savedAt}`;
          summaryEl.className = "badge badge-ok";
        }
        if (!tbody) return;
        tbody.replaceChildren();
        if (entries.length === 0) {
          const tr = document.createElement("tr");
          const td = document.createElement("td");
          td.colSpan = 7;
          td.className = "muted";
          td.textContent = "Cache is empty. Pre-stage unregistered device slots above or register an ESP32.";
          tr.appendChild(td);
          tbody.appendChild(tr);
          return;
        }
        for (const item of entries) {
          const tr = document.createElement("tr");
          const isLocked = Boolean(item.registered_credential_status === "active");

          const thOwner = document.createElement("th");
          thOwner.textContent = item.owner_name || "—";
          if (isLocked) {
            const lk = document.createElement("span");
            lk.className = "badge badge-ok";
            lk.style.marginInlineStart = "0.4rem";
            lk.textContent = "Locked";
            thOwner.appendChild(lk);
          }

          const tdLabel = document.createElement("td");
          tdLabel.dataset.label = "Device Label";
          tdLabel.textContent = item.device_number || "—";

          const tdCid = document.createElement("td");
          tdCid.dataset.label = "Device ID";
          tdCid.innerHTML = `<code class="mono">${item.credential_id || "—"}</code>`;

          const tdPuf = document.createElement("td");
          tdPuf.dataset.label = "PUF Fingerprint";
          tdPuf.innerHTML = `<code class="mono">${item.puf_fingerprint || "—"}</code>`;

          const tdPort = document.createElement("td");
          tdPort.dataset.label = "Transport / Port";
          tdPort.innerHTML = `${item.transport === "virtual" ? "Virtual" : "USB"} <code class="mono">${item.port || "—"}</code>`;

          const tdSt = document.createElement("td");
          tdSt.dataset.label = "Status";
          const stVal = item.registered_credential_status || item.status || "cached";
          const stCls = stVal === "active" ? "badge-ok" : stVal === "revoked" ? "badge-err" : "badge-accent";
          tdSt.innerHTML = `<span class="badge ${stCls}">${stVal}</span>`;

          const tdAct = document.createElement("td");
          tdAct.dataset.label = "Action";
          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "btn btn-danger btn-sm";
          delBtn.textContent = "Delete";
          delBtn.addEventListener("click", async () => {
            const ok = window.BTP3UI
              ? await window.BTP3UI.confirm({
                  title: "Delete Cached Device Entry",
                  body: `Delete '${item.owner_name}' (${item.device_number}) from persistent cache and purge its credential registration?`,
                  confirmLabel: "Delete Entry",
                  dangerous: true,
                })
              : true;
            if (!ok) return;
            delBtn.disabled = true;
            try {
              const dr = await fetch(`/api/cache/${encodeURIComponent(item.cache_id)}?purge=1`, {
                method: "DELETE",
              });
              const ddata = await dr.json().catch(() => ({}));
              if (!dr.ok) throw new Error(_normalizeError(ddata, `HTTP ${dr.status}`));
              const msg = `Deleted ${item.owner_name}'s cache entry.`;
              onStatus(msg, "ok");
              toast(msg, "ok");
              await refresh();
              onChanged(ddata);
            } catch (err) {
              onStatus(`Failed to delete cache entry: ${err.message}`, "err");
              toast(err.message, "err");
              delBtn.disabled = false;
            }
          });
          tdAct.appendChild(delBtn);

          tr.append(thOwner, tdLabel, tdCid, tdPuf, tdPort, tdSt, tdAct);
          tbody.appendChild(tr);
        }
      } catch (err) {
        if (summaryEl) {
          summaryEl.textContent = "Cache error";
          summaryEl.className = "badge badge-err";
        }
      }
    }

    if (addForm) {
      addForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const owner = (ownerInput ? ownerInput.value : "").trim();
        const devNum = (devNumInput ? devNumInput.value : "").trim();
        if (!owner || !devNum) return;
        const submitBtn = document.getElementById("btn-cache-add");
        if (submitBtn) submitBtn.disabled = true;
        try {
          const res = await fetch("/api/cache", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              owner_name: owner,
              device_number: devNum,
              port: portSelect ? portSelect.value : "",
              credential_id: credInput ? credInput.value.trim() : "",
            }),
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) throw new Error(_normalizeError(data, `HTTP ${res.status}`));
          if (ownerInput) ownerInput.value = "";
          if (devNumInput) devNumInput.value = "";
          if (credInput) credInput.value = "";
          const msg = `Saved '${owner}' (${devNum}) into persistent cache.`;
          onStatus(msg, "ok");
          toast(msg, "ok");
          await refresh();
          onChanged(data);
        } catch (err) {
          onStatus(`Cache update blocked: ${err.message}`, "err");
          toast(err.message, "err");
        } finally {
          if (submitBtn) submitBtn.disabled = false;
        }
      });
    }

    if (saveBtn) {
      saveBtn.addEventListener("click", async () => {
        saveBtn.disabled = true;
        try {
          const res = await fetch("/api/state/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({}),
          });
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          onStatus("System state snapshot saved cleanly to disk.", "ok");
          toast("System state snapshot saved.", "ok");
          await refresh();
        } catch (err) {
          onStatus(`Failed saving snapshot: ${err.message}`, "err");
        } finally {
          saveBtn.disabled = false;
        }
      });
    }

    return { refresh, syncPortsFromProbe };
  }

  return { mount, mountCachePanel, bindExitButton };
})();
