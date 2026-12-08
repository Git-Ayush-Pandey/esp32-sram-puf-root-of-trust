(() => {
  const statusEl = document.getElementById("register-status");
  const listEl = document.getElementById("detected-devices");
  const summaryEl = document.getElementById("register-device-summary");
  const virtualBarEl = document.getElementById("virtual-controls");
  const scanBtn = document.getElementById("btn-scan-devices");
  const exitBtn = document.getElementById("btn-exit-portal");

  function setStatus(msg, kind = "ok") {
    statusEl.className = `status-box status-${kind}`;
    statusEl.textContent = msg;
  }

  window.BTP3DevicePortal.bindExitButton(exitBtn, setStatus);

  const cachePanel = window.BTP3DevicePortal.mountCachePanel({
    onStatus: setStatus,
    onChanged: async () => {
      const p = await portal.scanDevices();
      cachePanel.syncPortsFromProbe(p);
    },
  });

  const portal = window.BTP3DevicePortal.mount({
    listEl,
    summaryEl,
    virtualControlsEl: virtualBarEl,
    inlineEnrollForm: true,
    onStatus: setStatus,
    onDeviceChange: async () => {
      await cachePanel.refresh();
    },
  });

  scanBtn.addEventListener("click", async () => {
    scanBtn.disabled = true;
    try {
      const p = await portal.scanDevices();
      cachePanel.syncPortsFromProbe(p);
      await cachePanel.refresh();
    } finally {
      scanBtn.disabled = false;
    }
  });

  (async () => {
    const p = await portal.scanDevices();
    cachePanel.syncPortsFromProbe(p);
    await cachePanel.refresh();
  })();
})();
