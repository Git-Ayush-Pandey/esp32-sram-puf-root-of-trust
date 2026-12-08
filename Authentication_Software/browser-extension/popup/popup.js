document.addEventListener("DOMContentLoaded", async () => {
  const extIdEl = document.getElementById("ext-id");
  const nativeHostEl = document.getElementById("native-host");
  const statusBox = document.getElementById("status-box");
  const btnTest = document.getElementById("btn-test");

  try {
    const info = await chrome.runtime.sendMessage({ type: "GET_EXTENSION_STATUS" });
    extIdEl.textContent = info.extensionId;
    nativeHostEl.textContent = info.nativeHost;
    statusBox.textContent = info.lastDiscovery
      ? `Last discovery: ${info.lastDiscovery.status} (devices: ${info.lastDiscovery.count ?? 0})`
      : "Ready. Copy Extension ID into the IDP login page if unpacked.";
  } catch (err) {
    statusBox.textContent = `Error: ${err.message}`;
  }

  btnTest.addEventListener("click", async () => {
    statusBox.textContent = "Contacting Local Authenticator…";
    try {
      const res = await chrome.runtime.sendMessage({ type: "TEST_NATIVE_HOST" });
      if (res.status === "ok") {
        statusBox.textContent = `Local Authenticator connected (status: ${res.native.status})`;
      } else {
        statusBox.textContent = `Native host unreachable: ${res.message}`;
      }
    } catch (err) {
      statusBox.textContent = `Error: ${err.message}`;
    }
  });
});
