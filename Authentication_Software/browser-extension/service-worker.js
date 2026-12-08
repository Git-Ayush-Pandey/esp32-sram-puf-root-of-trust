const NATIVE_HOST_NAME = "org.btp3.puf_authenticator";
const ALLOWED_ORIGINS = new Set([
  "https://127.0.0.1:8443",
  "https://localhost:8443"
]);

async function setLastStatus(statusObj) {
  await chrome.storage.session.set({
    lastDiscovery: {
      ...statusObj,
      updatedAt: Date.now()
    }
  });
}

let nativePort = null;
let pendingRequest = null;

function ensureNativePort() {
  if (nativePort) {
    return nativePort;
  }
  const port = chrome.runtime.connectNative(NATIVE_HOST_NAME);
  port.onMessage.addListener((msg) => {
    if (pendingRequest) {
      const req = pendingRequest;
      pendingRequest = null;
      clearTimeout(req.timer);
      req.resolve(msg);
    }
  });
  port.onDisconnect.addListener(() => {
    const errMsg = chrome.runtime.lastError
      ? chrome.runtime.lastError.message
      : "Native host disconnected unexpectedly";
    nativePort = null;
    if (pendingRequest) {
      const req = pendingRequest;
      pendingRequest = null;
      clearTimeout(req.timer);
      req.reject(new Error(errMsg));
    }
  });
  nativePort = port;
  return port;
}

function sendToNativeHost(payload) {
  return new Promise((resolve, reject) => {
    if (pendingRequest) {
      reject(new Error("A Native Messaging request is already in progress"));
      return;
    }
    let port;
    try {
      port = ensureNativePort();
    } catch (err) {
      reject(new Error(`Failed to connect to native host: ${err.message}`));
      return;
    }

    const timer = setTimeout(() => {
      if (pendingRequest) {
        pendingRequest = null;
        try {
          port.disconnect();
        } catch {
          // ignore
        }
        nativePort = null;
        reject(new Error("Native Messaging host timed out"));
      }
    }, 10000);

    pendingRequest = { resolve, reject, timer };
    try {
      port.postMessage(payload);
    } catch (err) {
      clearTimeout(timer);
      pendingRequest = null;
      nativePort = null;
      reject(new Error(`Failed to post message to native host: ${err.message}`));
    }
  });
}

// External messages from the authorized IDP web origin ONLY
chrome.runtime.onMessageExternal.addListener((message, sender, sendResponse) => {
  (async () => {
    if (!sender.origin || !ALLOWED_ORIGINS.has(sender.origin)) {
      sendResponse({ status: "error", message: "Unauthorized sender origin" });
      return;
    }

    if (!message || message.protocol_version !== 1) {
      sendResponse({ status: "error", message: "Unsupported protocol version" });
      return;
    }

    if (message.type === "START_DISCOVERY") {
      const dsid = String(message.discovery_session_id || "");
      if (!dsid || dsid.length > 128) {
        sendResponse({ status: "error", message: "Invalid discovery_session_id" });
        return;
      }
      await setLastStatus({ status: "discovering", discovery_session_id: dsid });
      try {
        const nativeResp = await sendToNativeHost({
          type: "START_DISCOVERY",
          protocol_version: 1,
          discovery_session_id: dsid
        });
        // Never forward private keys, public keys, or raw SRAM to the webpage
        const sanitized = {
          type: "DISCOVERY_STATUS",
          protocol_version: 1,
          status: nativeResp.status || "ok",
          count: Number(nativeResp.count || 0),
          ...(nativeResp.message ? { message: String(nativeResp.message) } : {})
        };
        await setLastStatus(sanitized);
        sendResponse(sanitized);
      } catch (err) {
        const errObj = { status: "error", message: err.message };
        await setLastStatus(errObj);
        sendResponse(errObj);
      }
      return;
    }

    if (message.type === "PING") {
      sendResponse({ status: "ok", extension_id: chrome.runtime.id });
      return;
    }

    sendResponse({ status: "error", message: "Unsupported message type" });
  })();
  return true;
});

// Internal popup status queries
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    if (message && message.type === "GET_EXTENSION_STATUS") {
      const { lastDiscovery = null } = await chrome.storage.session.get("lastDiscovery");
      sendResponse({
        extensionId: chrome.runtime.id,
        nativeHost: NATIVE_HOST_NAME,
        allowedOrigins: Array.from(ALLOWED_ORIGINS),
        lastDiscovery
      });
      return;
    }
    if (message && message.type === "TEST_NATIVE_HOST") {
      try {
        const resp = await sendToNativeHost({ type: "GET_AGENT_STATUS", protocol_version: 1 });
        sendResponse({ status: "ok", native: resp });
      } catch (err) {
        sendResponse({ status: "error", message: err.message });
      }
      return;
    }
  })();
  return true;
});
