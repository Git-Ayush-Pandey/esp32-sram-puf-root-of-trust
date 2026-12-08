(() => {
  const card = document.getElementById("login-card");
  if (!card) return;

  const dsid = card.dataset.dsid;
  const extInput = document.getElementById("ext-id-input");
  const btnDiscover = document.getElementById("btn-discover");
  const banner = document.getElementById("status-banner");
  const choicesEl = document.getElementById("choices-container");
  const demoDiscoveryEnabled = card.dataset.demoDiscovery === "1";

  // Default fixed extension ID derived from manifest "key" (overrideable in input)
  const DEFAULT_EXT_ID = "btp3pufauthlocalextensionid00000";
  const savedExtId = localStorage.getItem("btp3_extension_id") || "";
  if (savedExtId) {
    extInput.value = savedExtId;
  }

  let pollTimer = null;
  let lastChoicesJson = "";

  function setStatus(text, kind) {
    banner.textContent = text;
    banner.className = `status-box status-${kind}`;
  }

  async function triggerDemoDiscovery(prefixMsg) {
    setStatus(
      prefixMsg || "Scanning connected USB serial ports for ESP32 devices over TLS 1.3 WSS…",
      "warn"
    );
    try {
      const res = await fetch(`/api/discovery/${encodeURIComponent(dsid)}/demo-discover`, {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok || data.triggered === 0) {
        stopPolling();
        setStatus("No connected Local Authenticator agent reported. Ensure scripts/run_demo.py is running.", "err");
        return false;
      }
      return true;
    } catch (err) {
      stopPolling();
      setStatus(`Discovery trigger error: ${err.message}`, "err");
      return false;
    }
  }

  function startPolling() {
    if (!pollTimer) {
      pollTimer = setInterval(pollStatus, 500);
    }
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  async function triggerExtensionDiscovery() {
    lastChoicesJson = "";
    renderChoices([]);
    const extId = extInput.value.trim() || DEFAULT_EXT_ID;
    if (extInput.value.trim()) {
      localStorage.setItem("btp3_extension_id", extId);
    }

    if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage && extId !== DEFAULT_EXT_ID) {
      setStatus("Requesting device discovery from Chrome extension…", "warn");
      startPolling();
      try {
        chrome.runtime.sendMessage(
          extId,
          {
            type: "START_DISCOVERY",
            protocol_version: 1,
            discovery_session_id: dsid,
          },
          (resp) => {
            if (chrome.runtime.lastError) {
              if (demoDiscoveryEnabled) {
                triggerDemoDiscovery(
                  `Extension notice (${chrome.runtime.lastError.message}); falling back to local agent USB scan…`
                );
              } else {
                setStatus(
                  `Extension message notice: ${chrome.runtime.lastError.message}. ` +
                  "If running the Local Authenticator daemon directly, waiting for agent discovery report…",
                  "warn"
                );
              }
              return;
            }
            if (resp && resp.status === "error") {
              if (demoDiscoveryEnabled) {
                triggerDemoDiscovery(`Extension error (${resp.message || "unknown"}); falling back to local agent USB scan…`);
              } else {
                setStatus(`Extension reported error: ${resp.message || "unknown"}`, "err");
              }
            } else if (resp && resp.status === "no_paired_devices") {
              if (demoDiscoveryEnabled) {
                triggerDemoDiscovery("No local USB device via extension; scanning local authenticator ports…");
              } else {
                stopPolling();
                setStatus(
                  "No device found. Connect a paired ESP32 via USB and click Discover Hardware Keys.",
                  "err"
                );
              }
            } else {
              setStatus("Discovery triggered via Native Messaging. Waiting for verified device report…", "warn");
            }
          }
        );
      } catch (err) {
        if (demoDiscoveryEnabled) {
          await triggerDemoDiscovery(`Could not message extension (${err.message}); scanning local authenticator ports…`);
          startPolling();
        } else {
          setStatus(`Could not message extension (${err.message}). Polling server for agent report…`, "warn");
        }
      }
    } else if (demoDiscoveryEnabled) {
      const ok = await triggerDemoDiscovery();
      if (ok) {
        startPolling();
        setTimeout(pollStatus, 150);
      }
    } else {
      startPolling();
      setStatus(
        "Polling IDP for Local Authenticator discovery report (enter your unpacked Chrome Extension ID above to trigger via browser extension).",
        "warn"
      );
    }
  }

  function renderChoices(choices) {
    const serialized = JSON.stringify(choices || []);
    if (serialized === lastChoicesJson && (!choices || choices.length === 0 || !choicesEl.hidden)) {
      return;
    }
    lastChoicesJson = serialized;
    choicesEl.replaceChildren();
    if (!choices || choices.length === 0) {
      choicesEl.hidden = true;
      return;
    }
    choicesEl.hidden = false;
    const multiple = choices.length > 1;
    choices.forEach((ch, idx) => {
      const row = document.createElement("div");
      row.className = "choice-item";

      const info = document.createElement("div");
      const titleRow = document.createElement("div");
      titleRow.className = "row";
      const title = document.createElement("strong");
      title.textContent = ch.display_name;
      const transportBadge = document.createElement("span");
      transportBadge.className = "badge";
      transportBadge.textContent = ch.transport === "virtual" ? "Virtual C Simulator" : "Physical USB";
      titleRow.append(title, transportBadge);
      if (multiple) {
        const numBadge = document.createElement("span");
        numBadge.className = "badge";
        numBadge.textContent = `ESP32 #${idx + 1} of ${choices.length}`;
        titleRow.append(numBadge);
      }
      if (ch.port) {
        const portBadge = document.createElement("code");
        portBadge.textContent = ch.port;
        titleRow.append(portBadge);
      }

      const meta = document.createElement("div");
      meta.className = "muted";
      const parts = [ch.device_label];
      if (ch.usb_serial) parts.push(`USB S/N: ${ch.usb_serial}`);
      parts.push(`Host: ${ch.host_label}`);
      parts.push(`Firmware ${ch.firmware_version}`);
      meta.textContent = parts.join(" · ");
      info.append(titleRow, meta);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = multiple ? `Use ESP32 #${idx + 1} & Sign In` : "Confirm & Sign In";
      btn.setAttribute(
        "aria-label",
        `Sign in using ${ch.display_name} (${ch.device_label}${ch.port ? " on " + ch.port : ""})`
      );
      btn.addEventListener("click", () => selectChoice(ch.choice_id, btn));

      row.append(info, btn);
      choicesEl.append(row);
    });
  }

  async function selectChoice(choiceId, btn) {
    btn.disabled = true;
    setStatus("Sending HPKE-encrypted IDP challenge to Local Authenticator & ESP32…", "warn");
    try {
      const res = await fetch(`/api/discovery/${encodeURIComponent(dsid)}/select`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ choice_id: choiceId }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStatus(`Challenge initiation failed: ${data.message || data.error}`, "err");
        btn.disabled = false;
        return;
      }
      setStatus("Challenge dispatched. Waiting for ESP32 PUF signature verification…", "warn");
      startPolling();
    } catch (err) {
      setStatus(`Network error selecting credential: ${err.message}`, "err");
      btn.disabled = false;
    }
  }

  async function pollStatus() {
    try {
      const res = await fetch(`/api/discovery/${encodeURIComponent(dsid)}/status`);
      const data = await res.json();
      if (!res.ok) {
        setStatus(`Session error: ${data.error}`, "err");
        stopPolling();
        return;
      }
      if (data.status === "discovered") {
        if (!data.choices || data.choices.length === 0) {
          stopPolling();
          renderChoices([]);
          setStatus(
            data.error_message || "No device found. Connect an ESP32 via USB and click Discover Hardware Keys.",
            "err"
          );
        } else if (data.choices.length === 1) {
          setStatus("Found 1 verified ESP32 device. Click Confirm & Sign In to continue.", "ok");
          renderChoices(data.choices);
        } else {
          setStatus(
            `Found ${data.choices.length} ESP32 devices. Choose which ESP32 you want to sign in with.`,
            "ok"
          );
          renderChoices(data.choices);
        }
      } else if (data.status === "authenticating") {
        setStatus("Awaiting ESP32 PUF signature response…", "warn");
      } else if (data.status === "completed" && data.redirect_url) {
        stopPolling();
        setStatus("Hardware PUF authentication succeeded! Redirecting back to website…", "ok");
        window.location.assign(data.redirect_url);
      } else if (data.status === "failed" || data.status === "expired") {
        stopPolling();
        setStatus(`Authentication ${data.status}: ${data.error_message || "rejected"}`, "err");
      }
    } catch {
      // Transient polling error; retry on next tick
    }
  }

  btnDiscover.addEventListener("click", triggerExtensionDiscovery);
  const exitBtn = document.getElementById("btn-exit-portal");
  if (window.BTP3DevicePortal && exitBtn) {
    window.BTP3DevicePortal.bindExitButton(exitBtn, (msg, kind) => {
      stopPolling();
      setStatus(msg, kind);
    });
  }
  triggerExtensionDiscovery();
})();
