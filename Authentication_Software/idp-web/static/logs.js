(() => {
  const exitBtn = document.getElementById("btn-exit-portal");
  const liveBtn = document.getElementById("btn-logs-live");
  const refreshBtn = document.getElementById("btn-logs-refresh");
  const exportBtn = document.getElementById("btn-logs-export");
  const clearBtn = document.getElementById("btn-logs-clear");
  const toggleAllBtn = document.getElementById("btn-toggle-all-payloads");
  const searchIn = document.getElementById("logs-search");

  const bannerEl = document.getElementById("live-auth-banner");
  const bannerTitle = document.getElementById("live-banner-title");
  const bannerSub = document.getElementById("live-banner-sub");
  const bannerBadges = document.getElementById("live-banner-badges");

  const kpiState = document.getElementById("log-kpi-state");
  const kpiAgents = document.getElementById("log-kpi-agents");
  const kpiTraces = document.getElementById("log-kpi-traces");
  const kpiEvents = document.getElementById("log-kpi-events");
  const kpiHw = document.getElementById("log-kpi-hw");
  const kpiHwFoot = document.getElementById("log-kpi-hw-foot");

  const tabTraces = document.getElementById("tab-view-traces");
  const tabStream = document.getElementById("tab-view-stream");
  const panelTraces = document.getElementById("panel-view-traces");
  const panelStream = document.getElementById("panel-view-stream");

  const tracesContainer = document.getElementById("traces-container");
  const streamTableBody = document.getElementById("stream-table-body");

  let livePolling = true;
  let viewMode = "traces";
  let kindFilter = "all";
  let lastData = null;
  let lastSignature = "";
  let expandAllActive = false;
  const openDetailsIds = new Set();

  if (window.BTP3UI && exitBtn) {
    window.BTP3UI.bindExitButton(exitBtn, (msg) => {
      if (bannerTitle) bannerTitle.textContent = "Portal Stopped";
      if (bannerSub) bannerSub.textContent = msg;
      if (bannerEl) bannerEl.className = "live-auth-banner";
    });
  }

  function toast(msg, kind = "ok") {
    if (window.BTP3UI) window.BTP3UI.toast(msg, kind);
  }

  // Nanosecond-safe ISO-8601 parser using Temporal.Instant when available with zero-CDN BigInt fallback
  function parseEpochNs(isoStr, numericNs) {
    if (typeof Temporal !== "undefined" && typeof isoStr === "string" && isoStr) {
      try {
        return Temporal.Instant.from(isoStr).epochNanoseconds;
      } catch {}
    }
    if (typeof numericNs === "number" && Number.isFinite(numericNs) && numericNs > 0) {
      return BigInt(Math.trunc(numericNs));
    }
    if (typeof isoStr === "string" && isoStr) {
      const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?Z$/.exec(isoStr);
      if (m) {
        const baseMs = Date.parse(`${m[1]}Z`);
        if (!Number.isNaN(baseMs)) {
          const fracNs = BigInt((m[2] || "").padEnd(9, "0"));
          return BigInt(baseMs) * 1_000_000n + fracNs;
        }
      }
    }
    return 0n;
  }

  function compareEventsChrono(a, b) {
    if (typeof Temporal !== "undefined" && a.timestamp_iso && b.timestamp_iso) {
      try {
        const cmp = Temporal.Instant.compare(
          Temporal.Instant.from(a.timestamp_iso),
          Temporal.Instant.from(b.timestamp_iso)
        );
        if (cmp !== 0) return cmp;
      } catch {}
    }
    const na = parseEpochNs(a.timestamp_iso, a.created_at_ns);
    const nb = parseEpochNs(b.timestamp_iso, b.created_at_ns);
    if (na < nb) return -1;
    if (na > nb) return 1;
    return Number(a.seq || 0) - Number(b.seq || 0);
  }

  function formatDeltaMs(startNs, currNs) {
    if (!startNs || !currNs || currNs < startNs) return "+0.0 ms";
    const diffUs = Number((currNs - startNs) / 1000n);
    if (diffUs < 1000) return `+${diffUs} us`;
    const diffMs = diffUs / 1000;
    if (diffMs < 1000) return `+${diffMs.toFixed(1)} ms`;
    return `+${(diffMs / 1000).toFixed(2)} s`;
  }

  function formatUtcShort(isoStr) {
    if (!isoStr) return "—";
    const tIdx = isoStr.indexOf("T");
    if (tIdx === -1) return isoStr;
    return isoStr.slice(tIdx + 1).replace(/(\.\d{6})\d+Z$/, "$1Z");
  }

  function shortToken(val, keep = 22) {
    const s = String(val || "");
    if (!s) return "—";
    if (s.length <= keep + 4) return s;
    return `${s.slice(0, keep)}...`;
  }

  function outcomeBadgeClass(outcome) {
    const o = String(outcome || "ok").toLowerCase();
    if (o === "ok" || o === "success" || o === "completed") return "badge-ok";
    if (o === "warn" || o === "warning" || o === "pending" || o === "discovered" || o === "authenticating") return "badge-warn";
    if (o === "error" || o === "failure" || o === "failed" || o === "expired") return "badge-err";
    return "badge-accent";
  }

  function buildPayloadDetails(stepId, payloadObj) {
    const details = document.createElement("details");
    details.className = "log-payload-details";
    details.dataset.logKey = stepId;
    if (expandAllActive || openDetailsIds.has(stepId)) {
      details.open = true;
    }

    const summary = document.createElement("summary");
    summary.textContent = "Inspect Full Cryptographic / Wire Payload";
    details.appendChild(summary);

    const body = document.createElement("div");
    body.className = "payload-body";

    const actionRow = document.createElement("div");
    actionRow.className = "row";
    actionRow.style.justifyContent = "flex-end";

    const pretty = JSON.stringify(payloadObj || {}, null, 2);
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn btn-secondary btn-sm";
    copyBtn.textContent = "Copy Payload JSON";
    copyBtn.addEventListener("click", () => {
      if (window.BTP3UI) window.BTP3UI.copyText(pretty, "Payload JSON");
    });
    actionRow.appendChild(copyBtn);

    const pre = document.createElement("pre");
    pre.className = "payload-pre mono";
    pre.textContent = pretty;

    body.append(actionRow, pre);
    details.appendChild(body);
    return details;
  }

  function addKvLine(container, label, valueText) {
    const row = document.createElement("div");
    row.className = "kv-line";
    const k = document.createElement("span");
    k.className = "muted";
    k.textContent = label;
    const v = document.createElement("code");
    v.textContent = valueText || "—";
    row.append(k, v);
    container.appendChild(row);
  }

  function buildPipelineStrip(trace) {
    const stages = [
      { key: "authorize", label: "1. RP → IDP (/authorize)" },
      { key: "discovery", label: "2. LA ↔ ESP32 Discovery" },
      { key: "challenge", label: "3. Server CBOR + HPKE" },
      { key: "hardware", label: "4. Agent Co-Sign + UART" },
      { key: "token", label: "5. IDP Verify + OIDC Token" },
    ];
    const doneSet = new Set();
    const errSet = new Set();
    for (const s of trace.steps || []) {
      const m = s.message_type || "";
      const isErr = s.outcome === "error" || s.outcome === "failure" || s.outcome === "failed";
      if (m === "OIDC_AUTH_REQUEST") (isErr ? errSet : doneSet).add("authorize");
      if (m === "DISCOVERY_PROOF" || m.includes("DISCOVER")) (isErr ? errSet : doneSet).add("discovery");
      if (m === "CHALLENGE_BUILT_AND_HPKE_SEALED" || m === "CHALLENGE_DISPATCH_FAILED") (isErr ? errSet : doneSet).add("challenge");
      if (m === "HPKE_UNSEAL_AND_COSIGN" || m === "UART_FRAME_RX:AUTH_RESPONSE" || m === "LA_CHALLENGE_ERROR") (isErr ? errSet : doneSet).add("hardware");
      if (m === "AUTH_VERIFY_AND_CODE_MINTED" || m === "OIDC_TOKEN_EXCHANGE" || m.includes("VERIFY_FAILED") || m.includes("TOKEN_FAILED")) {
        (isErr ? errSet : doneSet).add("token");
      }
    }

    const ol = document.createElement("ol");
    ol.className = "arch-pipeline";
    for (const st of stages) {
      const li = document.createElement("li");
      li.className = "arch-hop";
      if (errSet.has(st.key)) {
        li.classList.add("arch-hop--error");
        li.textContent = `✕ ${st.label}`;
      } else if (doneSet.has(st.key)) {
        li.classList.add("arch-hop--done");
        li.textContent = `✓ ${st.label}`;
      } else if (trace.status === "authenticating" && (st.key === "challenge" || st.key === "hardware")) {
        li.classList.add("arch-hop--active");
        li.textContent = `● ${st.label}`;
      } else {
        li.textContent = `○ ${st.label}`;
      }
      ol.appendChild(li);
    }
    return ol;
  }

  function buildSignInSummaryGrid(trace) {
    const steps = trace.steps || [];
    const chalStep = steps.find((s) => s.message_type === "CHALLENGE_BUILT_AND_HPKE_SEALED");
    const txUart = [...steps].reverse().find((s) => s.message_type === "UART_FRAME_TX:AUTH_REQUEST");
    const rxUart = [...steps].reverse().find((s) => s.message_type === "UART_FRAME_RX:AUTH_RESPONSE" || s.message_type === "UART_FRAME_RX:ERROR_RESP");
    const verifyStep = [...steps].reverse().find((s) => s.message_type === "AUTH_VERIFY_AND_CODE_MINTED" || s.message_type === "AUTH_VERIFY_FAILED");
    const tokStep = [...steps].reverse().find((s) => s.message_type === "OIDC_TOKEN_EXCHANGE" || s.message_type === "OIDC_TOKEN_FAILED" || s.message_type === "OIDC_PKCE_FAILED");

    if (!chalStep && !txUart && !rxUart && !verifyStep && !tokStep) return null;

    const grid = document.createElement("div");
    grid.className = "trace-summary-grid";

    // Pillar 1: Challenge Sent by Server
    const p1 = document.createElement("div");
    p1.className = "trace-pillar";
    const h1 = document.createElement("h3");
    h1.textContent = "Server Challenge Sent (IDP → LA)";
    p1.appendChild(h1);
    const cp = (chalStep && chalStep.payload) || {};
    const cf = cp.challenge_fields || {};
    addKvLine(p1, "Transaction ID", shortToken(cf.transaction_id || trace.transaction_id, 20));
    addKvLine(p1, "Signing Key (kid)", cf.idp_signing_kid || "—");
    addKvLine(p1, "CBOR Size / SHA", cp.challenge_cbor_len_bytes ? `${cp.challenge_cbor_len_bytes}B · ${shortToken(cp.challenge_cbor_sha256, 12)}` : "—");
    addKvLine(p1, "Nonce SHA-256", shortToken(cf.nonce_sha256, 16));
    addKvLine(p1, "HPKE Cipher", cp.hpke_suite ? "X25519 / AES-128-GCM" : "—");
    addKvLine(p1, "IDP Sig (S_IDP)", shortToken(cp.idp_signature_b64, 18));

    // Pillar 2: Hardware Request & Response
    const p2 = document.createElement("div");
    p2.className = "trace-pillar";
    const h2 = document.createElement("h3");
    h2.textContent = "Hardware UART (LA ↔ ESP32)";
    p2.appendChild(h2);
    const txp = (txUart && txUart.payload) || {};
    const rxp = (rxUart && rxUart.payload) || {};
    addKvLine(p2, "Port & Transport", rxp.port || txp.port ? `${rxp.port || txp.port} (${rxp.transport || txp.transport})` : "—");
    addKvLine(p2, "TX Frame (AUTH_REQ)", txp.crc32_hex ? `${txp.frame_len_bytes}B · CRC ${txp.crc32_hex}` : "—");
    addKvLine(p2, "RX Frame (AUTH_RESP)", rxp.crc32_hex ? `${rxp.frame_len_bytes}B · CRC ${rxp.crc32_hex}` : "—");
    addKvLine(p2, "Hardware Status", rxp.result_code || rxp.error_code || (rxUart ? rxUart.outcome : "pending"));
    addKvLine(p2, "Monotonic Counter", rxp.monotonic_counter !== undefined ? `#${rxp.monotonic_counter}` : "—");
    addKvLine(p2, "Device Sig (S_DEV)", shortToken(rxp.device_signature_b64, 18));

    // Pillar 3: Verification & OIDC Token Verdict
    const p3 = document.createElement("div");
    p3.className = "trace-pillar";
    const h3 = document.createElement("h3");
    h3.textContent = "IDP Verification & OIDC Token";
    p3.appendChild(h3);
    const vp = (verifyStep && verifyStep.payload) || {};
    const tp = (tokStep && tokStep.payload) || {};
    addKvLine(p3, "PUF Sig Verified", vp.puf_signature_verified ? "Yes (ECDSA P-256)" : verifyStep ? `Failed (${vp.reason || "error"})` : "Pending");
    addKvLine(p3, "Counter Transition", vp.counter_after !== undefined ? `${vp.counter_before} → ${vp.counter_after}` : "—");
    addKvLine(p3, "PKCE S256 Check", tp.pkce_verified ? "Verified (HMAC eq)" : tokStep ? "Failed" : "Awaiting /token");
    addKvLine(p3, "ID Token (kid / alg)", tp.id_token_kid ? `${tp.id_token_kid} (${tp.id_token_alg || "ES256"})` : "—");
    addKvLine(p3, "OIDC Claims (amr)", tp.id_token_claims?.amr ? JSON.stringify(tp.id_token_claims.amr) : "—");
    addKvLine(p3, "Sign-In Duration", trace.total_duration_ms !== undefined ? `${trace.total_duration_ms} ms` : "—");

    grid.append(p1, p2, p3);
    return grid;
  }

  function renderTraces(traces) {
    tracesContainer.replaceChildren();
    if (!traces.length) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No protocol traces recorded yet matching this filter. Trigger Sign in with ESP32 on the Demo Sign-in Portal, run a hardware scan, or rotate keys to see every step appear live.";
      tracesContainer.appendChild(empty);
      return;
    }

    const kindNames = {
      signin: "Sign-In Auth Flow",
      scan: "Hardware Scan",
      enroll: "USB PUF Enrollment",
      key_sync: "IDP Key Rotation & Sync",
      system: "System Event",
    };

    for (const trace of traces) {
      const card = document.createElement("article");
      card.className = "trace-card";
      if (trace.status === "authenticating") card.classList.add("trace-card--active");
      if (trace.status === "failed" || trace.status === "error") card.classList.add("trace-card--error");

      const head = document.createElement("div");
      head.className = "trace-head";

      const left = document.createElement("div");
      const badgeRow = document.createElement("div");
      badgeRow.className = "row";
      badgeRow.style.gap = "0.4rem";

      const kindBadge = document.createElement("span");
      kindBadge.className = "badge badge-accent";
      kindBadge.textContent = kindNames[trace.kind] || trace.kind;
      const stBadge = document.createElement("span");
      stBadge.className = `badge ${outcomeBadgeClass(trace.status)}`;
      stBadge.textContent = String(trace.status || "ok").toUpperCase();
      badgeRow.append(kindBadge, stBadge);

      if (trace.monotonic_counter !== null && trace.monotonic_counter !== undefined) {
        const ctrBadge = document.createElement("span");
        ctrBadge.className = "badge tabular";
        ctrBadge.textContent = `Counter #${trace.monotonic_counter}`;
        badgeRow.appendChild(ctrBadge);
      }

      const title = document.createElement("h2");
      title.className = "trace-title";
      const parts = [];
      if (trace.user_name) parts.push(trace.user_name);
      if (trace.device_label) parts.push(trace.device_label);
      if (trace.client_name) parts.push(`→ ${trace.client_name}`);
      title.textContent = parts.length ? parts.join(" · ") : `Trace ${trace.trace_id}`;

      const sub = document.createElement("div");
      sub.className = "muted mono";
      sub.style.fontSize = "0.8rem";
      sub.textContent = `trace_id=${trace.trace_id}${trace.port ? ` · port=${trace.port}` : ""}${trace.credential_id ? ` · cred=${trace.credential_id}` : ""}`;

      left.append(badgeRow, title, sub);

      const right = document.createElement("div");
      right.className = "row";
      right.style.gap = "0.45rem";
      const timeBadge = document.createElement("span");
      timeBadge.className = "badge mono tabular";
      timeBadge.textContent = `${formatUtcShort(trace.started_iso)} · Total ${trace.total_duration_ms} ms`;
      right.appendChild(timeBadge);
      if (trace.hw_duration_ms !== null && trace.hw_duration_ms !== undefined) {
        const hwBadge = document.createElement("span");
        hwBadge.className = "badge badge-ok tabular";
        hwBadge.textContent = `ESP32 UART ${trace.hw_duration_ms} ms`;
        right.appendChild(hwBadge);
      }

      head.append(left, right);
      card.appendChild(head);

      if (trace.kind === "signin") {
        card.appendChild(buildPipelineStrip(trace));
        const grid = buildSignInSummaryGrid(trace);
        if (grid) card.appendChild(grid);
      }

      const steps = [...(trace.steps || [])].sort(compareEventsChrono);
      const startNs = parseEpochNs(steps[0]?.timestamp_iso, steps[0]?.created_at_ns);
      const ul = document.createElement("ol");
      ul.className = "trace-steps";

      steps.forEach((step, idx) => {
        const li = document.createElement("li");
        li.className = "trace-step";
        if (step.layer === "uart") li.classList.add("trace-step--uart");
        if (step.outcome === "error" || step.outcome === "failure" || step.outcome === "failed") {
          li.classList.add("trace-step--error");
        }

        const meta = document.createElement("div");
        meta.className = "step-meta";

        const metaLeft = document.createElement("div");
        metaLeft.className = "row";
        metaLeft.style.gap = "0.38rem";

        const idxBadge = document.createElement("span");
        idxBadge.className = "badge mono tabular";
        idxBadge.textContent = `#${idx + 1}`;

        const flowBadge = document.createElement("span");
        flowBadge.className = "badge badge-accent";
        flowBadge.textContent = `${step.source_component} → ${step.target_component}`;

        const chanBadge = document.createElement("span");
        chanBadge.className = "badge";
        chanBadge.textContent = step.channel;

        const msgBadge = document.createElement("span");
        msgBadge.className = "badge mono";
        msgBadge.textContent = step.message_type;

        metaLeft.append(idxBadge, flowBadge, chanBadge, msgBadge);

        const metaRight = document.createElement("div");
        metaRight.className = "row";
        metaRight.style.gap = "0.38rem";

        if (step.duration_ms !== null && step.duration_ms !== undefined) {
          const dBadge = document.createElement("span");
          dBadge.className = "badge badge-ok tabular";
          dBadge.textContent = `${Number(step.duration_ms).toFixed(2)} ms`;
          metaRight.appendChild(dBadge);
        }
        const currNs = parseEpochNs(step.timestamp_iso, step.created_at_ns);
        const tsBadge = document.createElement("span");
        tsBadge.className = "muted mono tabular";
        tsBadge.style.fontSize = "0.78rem";
        tsBadge.textContent = `${formatUtcShort(step.timestamp_iso)} (${formatDeltaMs(startNs, currNs)})`;
        metaRight.appendChild(tsBadge);

        meta.append(metaLeft, metaRight);

        const sumP = document.createElement("p");
        sumP.className = "step-summary";
        sumP.textContent = step.summary || step.message_type;

        li.append(meta, sumP, buildPayloadDetails(`trace_${trace.trace_id}_${step.log_id}`, step.payload));
        ul.appendChild(li);
      });

      card.appendChild(ul);
      tracesContainer.appendChild(card);
    }
  }

  function renderStream(events) {
    streamTableBody.replaceChildren();
    if (!events.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "muted";
      td.textContent = "No protocol events captured matching this filter.";
      tr.appendChild(td);
      streamTableBody.appendChild(tr);
      return;
    }

    for (const ev of events) {
      const tr = document.createElement("tr");

      const thTime = document.createElement("th");
      thTime.scope = "row";
      thTime.className = "mono tabular";
      thTime.style.fontSize = "0.78rem";
      thTime.textContent = `${formatUtcShort(ev.timestamp_iso)} (#${ev.seq})`;

      const tdHop = document.createElement("td");
      tdHop.dataset.label = "Architectural Hop";
      const hopSpan = document.createElement("span");
      hopSpan.className = "badge badge-accent";
      hopSpan.textContent = `${ev.source_component} → ${ev.target_component}`;
      tdHop.appendChild(hopSpan);
      if (ev.trace_id) {
        const tidDiv = document.createElement("div");
        tidDiv.className = "muted mono";
        tidDiv.style.fontSize = "0.74rem";
        tidDiv.style.marginTop = "0.2rem";
        tidDiv.textContent = shortToken(ev.trace_id, 20);
        tdHop.appendChild(tidDiv);
      }

      const tdChan = document.createElement("td");
      tdChan.dataset.label = "Channel / Layer";
      const chDiv = document.createElement("div");
      chDiv.style.fontWeight = "650";
      chDiv.textContent = ev.channel;
      const lyDiv = document.createElement("div");
      lyDiv.className = "muted";
      lyDiv.style.fontSize = "0.75rem";
      lyDiv.textContent = `layer: ${ev.layer} · stage: ${ev.stage}`;
      tdChan.append(chDiv, lyDiv);

      const tdType = document.createElement("td");
      tdType.dataset.label = "Message Type";
      const typeCode = document.createElement("code");
      typeCode.style.fontSize = "0.8rem";
      typeCode.textContent = ev.message_type;
      tdType.appendChild(typeCode);

      const tdSum = document.createElement("td");
      tdSum.dataset.label = "Summary & Payload";
      const sumDiv = document.createElement("div");
      sumDiv.style.fontWeight = "600";
      sumDiv.style.marginBottom = "0.35rem";
      sumDiv.textContent = ev.summary || "";
      tdSum.append(sumDiv, buildPayloadDetails(`stream_${ev.log_id}`, ev.payload));

      const tdStatus = document.createElement("td");
      tdStatus.dataset.label = "Status";
      const stBadge = document.createElement("span");
      stBadge.className = `badge ${outcomeBadgeClass(ev.outcome)}`;
      stBadge.textContent = ev.outcome;
      tdStatus.appendChild(stBadge);
      if (ev.duration_ms !== null && ev.duration_ms !== undefined) {
        const msDiv = document.createElement("div");
        msDiv.className = "muted mono tabular";
        msDiv.style.fontSize = "0.74rem";
        msDiv.style.marginTop = "0.2rem";
        msDiv.textContent = `${Number(ev.duration_ms).toFixed(2)} ms`;
        tdStatus.appendChild(msDiv);
      }

      tr.append(thTime, tdHop, tdChan, tdType, tdSum, tdStatus);
      streamTableBody.appendChild(tr);
    }
  }

  function updateLiveBannerAndKpis(data) {
    const ls = data.live_state || {};
    const activeTx = (ls.pending_transactions || [])[0];
    const activeDs = (ls.active_sessions || [])[0];

    bannerBadges.replaceChildren();
    const agentBadge = document.createElement("span");
    agentBadge.className = ls.connected_agents > 0 ? "badge badge-ok" : "badge badge-warn";
    agentBadge.textContent = `${ls.connected_agents || 0} Agent(s) Online`;
    bannerBadges.appendChild(agentBadge);

    if (ls.authenticating_now && (activeTx || activeDs)) {
      bannerEl.className = "live-auth-banner live-auth-banner--active";
      bannerTitle.textContent = "AUTHENTICATION IN PROGRESS RIGHT NOW";
      bannerSub.textContent = activeTx
        ? `Waiting for ${activeTx.device_label || activeTx.credential_id} (${activeTx.user_name || "user"}) to verify IDP+Host signatures, reconstruct SRAM-PUF key, and return S_DEV (tx=${activeTx.transaction_id}, expires in ${activeTx.expires_in_s}s).`
        : `Processing hardware selection for ${activeDs.client_name} (${activeDs.discovery_session_id}).`;
      const livePill = document.createElement("span");
      livePill.className = "badge badge-warn";
      livePill.textContent = "Authenticating…";
      bannerBadges.appendChild(livePill);
      if (kpiState) kpiState.textContent = "Authenticating";
    } else if (ls.discovery_open_now && activeDs) {
      bannerEl.className = "live-auth-banner";
      bannerTitle.textContent = "Sign-In Discovery Active";
      bannerSub.textContent = `Awaiting user hardware selection for ${activeDs.client_name} (session=${activeDs.discovery_session_id}, status=${activeDs.status}, expires in ${activeDs.expires_in_s}s).`;
      if (kpiState) kpiState.textContent = "Discovering";
    } else {
      const latestSignin = (data.traces || []).find((t) => t.kind === "signin");
      if (latestSignin && latestSignin.status === "completed") {
        bannerEl.className = "live-auth-banner live-auth-banner--ok";
        bannerTitle.textContent = "Monitoring Live Authentication Pipeline";
        bannerSub.textContent = `Latest sign-in: ${latestSignin.user_name || latestSignin.credential_id || latestSignin.trace_id} completed in ${latestSignin.total_duration_ms} ms (${latestSignin.step_count} steps recorded).`;
      } else {
        bannerEl.className = "live-auth-banner";
        bannerTitle.textContent = "Monitoring Live Authentication Pipeline";
        bannerSub.textContent = "Ready — every /authorize request, CBOR/HPKE server challenge, UART frame, PUF hardware response, and OIDC token exchange appears here live.";
      }
      if (kpiState) kpiState.textContent = "Monitoring";
    }

    if (kpiAgents) kpiAgents.textContent = `Connected LA agents: ${ls.connected_agents || 0}`;
    if (kpiTraces) kpiTraces.textContent = String(ls.signin_traces ?? 0);
    if (kpiEvents) kpiEvents.textContent = String(ls.total_events ?? 0);
    if (ls.latest_hardware && ls.latest_hardware.duration_ms !== undefined) {
      if (kpiHw) kpiHw.textContent = `${Number(ls.latest_hardware.duration_ms).toFixed(1)} ms`;
      if (kpiHwFoot) {
        kpiHwFoot.textContent = `${ls.latest_hardware.result_code || "OK"} · Counter #${ls.latest_hardware.monotonic_counter ?? "—"}`;
      }
    } else {
      if (kpiHw) kpiHw.textContent = "—";
      if (kpiHwFoot) kpiHwFoot.textContent = "No UART AUTH_RESPONSE recorded yet";
    }
  }

  function syncExpandAllButton() {
    if (!toggleAllBtn) return;
    const scope = viewMode === "traces" ? tracesContainer : streamTableBody;
    const all = scope ? Array.from(scope.querySelectorAll("details.log-payload-details")) : [];
    const allOpen = all.length > 0 && all.every((d) => d.open);
    expandAllActive = allOpen;
    toggleAllBtn.setAttribute("aria-expanded", allOpen ? "true" : "false");
    toggleAllBtn.textContent = allOpen ? "Collapse All Payloads" : "Expand All Payloads";
  }

  async function loadLogs({ forceRender = false } = {}) {
    const q = (searchIn ? searchIn.value : "").trim();
    const params = new URLSearchParams({
      kind: kindFilter,
      limit: "200",
      trace_limit: "30",
    });
    if (q) params.set("q", q);
    if (kindFilter === "errors") params.set("outcome", "error");

    try {
      const res = await fetch(`/api/logs?${params.toString()}`, { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      lastData = data;
      updateLiveBannerAndKpis(data);

      const sig = JSON.stringify([
        data.latest_seq,
        data.live_state?.authenticating_now,
        data.live_state?.discovery_open_now,
        (data.traces || []).length,
        (data.events || []).length,
        viewMode,
        kindFilter,
        q,
      ]);
      if (!forceRender && sig === lastSignature) return;
      lastSignature = sig;

      if (viewMode === "traces") {
        renderTraces(data.traces || []);
      } else {
        renderStream(data.events || []);
      }
      syncExpandAllButton();
    } catch {}
  }

  function switchView(nextMode) {
    viewMode = nextMode;
    const isTraces = nextMode === "traces";
    if (tabTraces) tabTraces.setAttribute("aria-selected", isTraces ? "true" : "false");
    if (tabStream) tabStream.setAttribute("aria-selected", isTraces ? "false" : "true");
    if (panelTraces) panelTraces.hidden = !isTraces;
    if (panelStream) panelStream.hidden = isTraces;
    loadLogs({ forceRender: true });
  }

  document.addEventListener(
    "toggle",
    (ev) => {
      const target = ev.target;
      if (!(target instanceof HTMLDetailsElement) || !target.matches("details.log-payload-details")) return;
      const key = target.dataset.logKey;
      if (key) {
        if (target.open) openDetailsIds.add(key);
        else openDetailsIds.delete(key);
      }
      syncExpandAllButton();
    },
    { capture: true }
  );

  if (tabTraces) tabTraces.addEventListener("click", () => switchView("traces"));
  if (tabStream) tabStream.addEventListener("click", () => switchView("stream"));

  document.querySelectorAll("[data-log-kind]").forEach((btn) => {
    btn.addEventListener("click", () => {
      kindFilter = btn.dataset.logKind || "all";
      document.querySelectorAll("[data-log-kind]").forEach((b) => {
        b.setAttribute("aria-pressed", b === btn ? "true" : "false");
      });
      loadLogs({ forceRender: true });
    });
  });

  if (searchIn) {
    let timer = null;
    searchIn.addEventListener("input", () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => loadLogs({ forceRender: true }), 140);
    });
  }

  if (liveBtn) {
    liveBtn.addEventListener("click", () => {
      livePolling = !livePolling;
      liveBtn.setAttribute("aria-pressed", livePolling ? "true" : "false");
      liveBtn.textContent = livePolling ? "Live Polling: On" : "Live Polling: Paused";
      if (livePolling) loadLogs();
    });
  }

  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => loadLogs({ forceRender: true }));
  }

  if (toggleAllBtn) {
    toggleAllBtn.addEventListener("click", () => {
      const expand = toggleAllBtn.getAttribute("aria-expanded") !== "true";
      expandAllActive = expand;
      const scope = viewMode === "traces" ? tracesContainer : streamTableBody;
      if (scope) {
        for (const d of scope.querySelectorAll("details.log-payload-details")) {
          d.open = expand;
          if (d.dataset.logKey) {
            if (expand) openDetailsIds.add(d.dataset.logKey);
            else openDetailsIds.delete(d.dataset.logKey);
          }
        }
      }
      syncExpandAllButton();
    });
  }

  if (exportBtn) {
    exportBtn.addEventListener("click", () => {
      if (!lastData) {
        toast("No log data loaded yet.", "warn");
        return;
      }
      const blob = new Blob([JSON.stringify(lastData, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `btp3-protocol-logs-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast("Exported systematic protocol logs JSON.", "ok");
    });
  }

  if (clearBtn) {
    clearBtn.addEventListener("click", async () => {
      const ok = window.BTP3UI
        ? await window.BTP3UI.confirm({
            title: "Clear Protocol Logs",
            body: "Clear all recorded protocol traces and UART logs? Registered credentials and devices are not affected.",
            confirmLabel: "Clear Logs",
            dangerous: true,
          })
        : true;
      if (!ok) return;
      const res = await fetch("/api/logs/clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      if (res.ok) {
        openDetailsIds.clear();
        expandAllActive = false;
        toast("Protocol log history cleared.", "ok");
        await loadLogs({ forceRender: true });
      }
    });
  }

  loadLogs({ forceRender: true });
  window.setInterval(() => {
    if (livePolling) loadLogs();
  }, 900);
})();
