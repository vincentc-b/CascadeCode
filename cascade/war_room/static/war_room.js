(function () {
  const app = document.getElementById("war-room-app");
  if (!app) return;

  let defaultEpicId = app.dataset.defaultEpicGraphId || "epic_001";
  let focusGraphId = defaultEpicId;
  let attachedGraphId = null;
  let toastOffset = 0;
  let dispatchBanner = "";

  let amendments = [];
  let selectedAmdId = null;
  let pendingToastFocus = null;
  let amendmentEpicId = defaultEpicId;

  const BoardFocusApi = globalThis.BoardFocus;
  const BacklogPriorityUiApi = globalThis.BacklogPriorityUi;
  const BranchSyncUiApi = globalThis.BranchSyncUi;
  const EpicPlanReadinessUi = globalThis.EpicPlanReadinessUi;
  const FeatureReadinessUi = globalThis.FeatureReadinessUi;
  const DependencyReviewUi = globalThis.DependencyReviewUi;
  const DependencyStatusUi = globalThis.DependencyStatusUi;
  const BriefDefaultsUi = globalThis.BriefDefaultsUi;
  const ProviderRecoveryDialogUi = globalThis.ProviderRecoveryDialogUi;
  const ActivationDialogUi = globalThis.ActivationDialogUi;
  const AuditStatusUi = globalThis.AuditStatusUi;
  let boardFocus = BoardFocusApi ? BoardFocusApi.defaultBoardFocus() : null;
  let lastBoardView = null;
  let boardReadSequence = 0;
  const boardReads = new WeakMap();
  let readyFeaturePlans = new Set();
  let attentionHighWaterRevision = null;
  let featureAttentionProjection = null;
  let branchSyncRowHelpers = null;
  let backlogPriorityUi = null;
  let backlogEpicPriorityUi = null;
  const featureApprovalActions = Object.create(null);
  let focusedFeatureApprovalId = null;
  const RECOVERY_TOASTS_STORAGE_KEY = "cascade-war-room-recovery-transitions";
  let recoveryIncidentTransitions = readRecoveryIncidentTransitions();

  const el = {
    board: document.getElementById("war-room-board"),
    bossSummary: document.getElementById("boss-view-summary"),
    bossPane: document.getElementById("boss-view-pane"),
    openReviewsPane: document.getElementById("open-reviews-pane"),
    chatGraphId: document.getElementById("chat-graph-id"),
    chatMessages: document.getElementById("chat-messages"),
    transcriptLoadOlder: document.getElementById("transcript-load-older"),
    transcriptState: document.getElementById("transcript-state"),
    dependencyCurrentSummary: document.getElementById("dependency-current-summary"),
    recoveryCurrentSummary: document.getElementById("recovery-current-summary"),
    chatCompose: document.getElementById("chat-compose"),
    chatBody: document.getElementById("chat-body"),
    chatSend: document.getElementById("chat-send"),
    chatStatus: document.getElementById("chat-status"),
    epicCloseStatus: document.getElementById("epic-close-status"),
    chatPollDebug: document.getElementById("chat-poll-debug"),
    chatPollDebugBody: document.getElementById("chat-poll-debug-body"),
    toastList: document.getElementById("toast-list"),
    attachmentLabel: document.getElementById("attachment-label"),
    btnDetach: document.getElementById("btn-detach"),
    epicChat: document.getElementById("epic-war-room-chat"),
    roomSettingsPanel: document.getElementById("room-settings-panel"),
    roomStackedPrEnabled: document.getElementById("room-stacked-pr-enabled"),
    roomSettingsStatus: document.getElementById("room-settings-status"),
    flightPanel: document.getElementById("flight-report-panel"),
    flightBody: document.getElementById("flight-report-body"),
    featurePlaceholder: document.getElementById("feature-room-placeholder"),
    epicRoomReviewState: document.getElementById("epic-room-review-state"),
    featureRoomReviewState: document.getElementById("feature-room-review-state"),
    amendmentPane: document.getElementById("amendment-pane"),
    amendmentPaneStatus: document.getElementById("amendment-pane-status"),
    amendmentList: document.getElementById("amendment-list"),
    amendmentDetail: document.getElementById("amendment-detail"),
    amendmentMeta: document.getElementById("amendment-meta"),
    amendmentReviseNotice: document.getElementById("amendment-revise-notice"),
    diffBefore: document.getElementById("diff-before"),
    diffAfter: document.getElementById("diff-after"),
    amendmentActions: document.getElementById("amendment-actions"),
    rejectForm: document.getElementById("amendment-reject-form"),
    reviseForm: document.getElementById("amendment-revise-form"),
    rejectNote: document.getElementById("reject-note"),
    reviseText: document.getElementById("revise-text"),
    reviseNote: document.getElementById("revise-note"),
    btnAccept: document.getElementById("btn-amd-accept"),
    btnReject: document.getElementById("btn-amd-reject"),
    btnRevise: document.getElementById("btn-amd-revise"),
    providersPane: document.getElementById("providers-pane"),
    providersPaneStatus: document.getElementById("providers-pane-status"),
    providersList: document.getElementById("providers-list"),
    openReviewsPane: document.getElementById("open-reviews-pane"),
    openReviewsStatus: document.getElementById("open-reviews-status"),
    openReviewsList: document.getElementById("open-reviews-list"),
    btnRefreshOpenReviews: document.getElementById("btn-refresh-open-reviews"),
    btnCreateBrief: document.getElementById("btn-create-brief"),
    btnPullMain: document.getElementById("btn-pull-main"),
    syncStatus: document.getElementById("sync-status"),
    briefDialog: document.getElementById("brief-dialog"),
    briefDialogTitle: document.getElementById("brief-dialog-title"),
    briefDialogHelp: document.getElementById("brief-dialog-help"),
    briefForm: document.getElementById("brief-form"),
    briefStatus: document.getElementById("brief-status"),
    briefResult: document.getElementById("brief-result"),
    briefProvider: document.getElementById("brief-provider"),
    briefProviderWrap: document.getElementById("brief-provider-wrap"),
    briefFlexMode: document.getElementById("brief-flex-mode"),
    briefFlexModeWrap: document.getElementById("brief-flex-mode-wrap"),
    briefFlexModeHelp: document.getElementById("brief-flex-mode-help"),
    briefRoleSelectors: document.getElementById("brief-role-selectors"),
    btnBriefInventoryRetry: document.getElementById("btn-brief-inventory-retry"),
    btnBriefReload: document.getElementById("btn-brief-reload"),
    btnCloseBrief: document.getElementById("btn-close-brief"),
    btnCancelBrief: document.getElementById("btn-cancel-brief"),
    btnSubmitBrief: document.getElementById("btn-submit-brief"),
    providerRecoveryDialog: document.getElementById("provider-recovery-dialog"),
    providerRecoveryForm: document.getElementById("provider-recovery-form"),
    providerRecoveryTitle: document.getElementById("provider-recovery-title"),
    providerRecoverySummary: document.getElementById("provider-recovery-summary"),
    providerRecoveryPartial: document.getElementById("provider-recovery-partial"),
    providerRecoveryFailure: document.getElementById("provider-recovery-failure"),
    providerRecoveryFailureSummary: document.getElementById("provider-recovery-failure-summary"),
    providerRecoveryFailureMeta: document.getElementById("provider-recovery-failure-meta"),
    providerRecoveryFailureChecks: document.getElementById("provider-recovery-failure-checks"),
    providerRecoveryReadinessSummary: document.getElementById("provider-recovery-readiness-summary"),
    providerRecoveryReadinessFreshness: document.getElementById("provider-recovery-readiness-freshness"),
    providerRecoverySelection: document.getElementById("provider-recovery-selection"),
    providerRecoveryRemedies: document.getElementById("provider-recovery-remedies"),
    providerRecoveryStatus: document.getElementById("provider-recovery-status"),
    providerRecoveryProvider: document.getElementById("provider-recovery-provider"),
    providerRecoveryFlexMode: document.getElementById("provider-recovery-flex-mode"),
    providerRecoveryFlexModeWrap: document.getElementById("provider-recovery-flex-mode-wrap"),
    providerRecoveryFlexModeNote: document.getElementById("provider-recovery-flex-mode-note"),
    providerRecoveryRoleSelectors: document.getElementById("provider-recovery-role-selectors"),
    btnProviderRecoveryInventoryRetry: document.getElementById("btn-provider-recovery-inventory-retry"),
    btnCloseProviderRecovery: document.getElementById("btn-close-provider-recovery"),
    btnCancelProviderRecovery: document.getElementById("btn-cancel-provider-recovery"),
    btnSubmitProviderRecovery: document.getElementById("btn-submit-provider-recovery"),
    supervisorDetail: document.getElementById("supervisor-detail"),
    supervisorBanner: document.getElementById("supervisor-status-banner"),
    auditPane: document.getElementById("audit-status-pane"),
    auditStatus: document.getElementById("audit-status"),
    btnRunHealthAudit: document.getElementById("btn-run-health-audit"),
    auditRunStatus: document.getElementById("audit-run-status"),
  };
  let activationDialog = null;
  if (ActivationDialogUi && document.getElementById("activation-dialog")) {
    const dialog = document.getElementById("activation-dialog");
    activationDialog = ActivationDialogUi.mount({
      dialog: dialog,
      form: document.getElementById("activation-form"),
      status: document.getElementById("activation-status"),
      provider: document.getElementById("activation-provider"),
      roles: document.getElementById("activation-role-selectors"),
      flex: document.getElementById("activation-flex-mode"),
      flexNote: document.getElementById("activation-flex-note"),
      submit: document.getElementById("activation-confirm"),
      apiGet: apiGet,
      apiPost: apiPost,
      onConfirmed: function () {
        dialog.close();
        setStatus("Team activated.");
        refreshBoard().catch(function (err) { setStatus(err.message || String(err), true); });
      },
    });
    document.getElementById("activation-cancel").addEventListener("click", function () { dialog.close(); });
  }

  const AGENT_CHAT_AUTHORS = {
    epic_manager: true,
    epic_architect: true,
    feature_lead: true,
    feature_architect: true,
    boss: true,
  };

  /** Statuses the dispatch law accepts for Activate / Dispatch (cascade/watchdog/dispatch.py _OPEN). */
  const OPEN_STATUSES = { backlog: true, ready_to_plan: true };

  function isRoomGraphId(graphId) {
    return graphId.indexOf("epic_") === 0 || graphId.indexOf("feat_") === 0;
  }

  let roomSettingsLoadToken = 0;

  function setRoomSettingsStatus(msg, isError) {
    if (!el.roomSettingsStatus) return;
    el.roomSettingsStatus.textContent = msg || "";
    el.roomSettingsStatus.classList.toggle("error", !!isError);
  }

  async function loadRoomSettings(graphId) {
    if (!el.roomSettingsPanel || !el.roomStackedPrEnabled) return;
    if (!isRoomGraphId(graphId)) {
      el.roomSettingsPanel.hidden = true;
      setRoomSettingsStatus("");
      return;
    }
    el.roomSettingsPanel.hidden = false;
    const token = ++roomSettingsLoadToken;
    el.roomStackedPrEnabled.disabled = true;
    setRoomSettingsStatus("Loading room settings…");
    try {
      const data = await apiGet(
        "/api/room-settings/" + encodeURIComponent(graphId)
      );
      if (token !== roomSettingsLoadToken || graphId !== focusGraphId) return;
      el.roomStackedPrEnabled.checked = !!data.stacked_pr_enabled;
      setRoomSettingsStatus("");
    } catch (err) {
      if (token !== roomSettingsLoadToken) return;
      setRoomSettingsStatus(err.message || "Failed to load room settings", true);
    } finally {
      if (token === roomSettingsLoadToken) {
        el.roomStackedPrEnabled.disabled = false;
      }
    }
  }

  async function saveRoomSettings(enabled) {
    const graphId = focusGraphId;
    if (!isRoomGraphId(graphId) || !el.roomStackedPrEnabled) return;
    el.roomStackedPrEnabled.disabled = true;
    setRoomSettingsStatus("Saving…");
    try {
      const { body: data } = await apiPost("/api/room-settings/" + encodeURIComponent(graphId), {
        stacked_pr_enabled: enabled,
      });
      if (graphId !== focusGraphId) return;
      el.roomStackedPrEnabled.checked = !!data.stacked_pr_enabled;
      setRoomSettingsStatus("");
    } catch (err) {
      setRoomSettingsStatus(err.message || "Failed to save room settings", true);
      await loadRoomSettings(graphId);
    } finally {
      if (graphId === focusGraphId) {
        el.roomStackedPrEnabled.disabled = false;
      }
    }
  }

  function setStatus(msg, isError) {
    el.chatStatus.textContent = typeof msg === "object" && msg ?
      msg.message || msg.detail || "The request could not be completed." : msg || dispatchBanner;
    el.chatStatus.classList.toggle("error", !!isError);
  }

  const LOAD_DEADLINE_MS = 10000;
  const BOARD_LOAD_DEADLINE_MS = 50000;
  const EPIC_CLOSE_DEADLINE_MS = 60000;
  // Lifecycle writes include worktree setup, provider checks and dispatch reconciliation.
  const LIFECYCLE_ACTION_DEADLINE_MS = 120000;

  function deadlineSignal(timeoutMs) {
    timeoutMs = timeoutMs || LOAD_DEADLINE_MS;
    if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
      return AbortSignal.timeout(timeoutMs);
    }
    const controller = new AbortController();
    setTimeout(function () {
      controller.abort();
    }, timeoutMs);
    return controller.signal;
  }

  function reportBoardLoadFailure(err) {
    const seconds = err?.retrySeconds;
    boardRetryAt = seconds ? Date.now() + seconds * 1000 : 0;
    if (seconds && !document.hidden) scheduleBoardPoll(seconds * 1000);
    const timedOut = err && (err.name === "TimeoutError" || err.name === "AbortError");
    const msg = timedOut ? "Board timed out after 50s" : (err && err.message) || "Load failed";
    const status = document.getElementById("board-load-status");
    const retry = document.getElementById("btn-retry-board");
    if (status) {
      status.classList.add("load-deadline");
      if (seconds) {
        const reason = msg === "Board refresh already in progress"
          ? "A board refresh is already running."
          : msg === "updating" ? "The War Room is restarting." : msg;
        status.textContent = reason + (lastBoardView ? " Showing the last loaded board." : "")
          + " Retrying in " + seconds + (seconds === 1 ? " second." : " seconds.");
      } else {
        status.textContent = (lastBoardView ? "Board refresh failed. Showing the last loaded board. " : "Board unavailable. ") + msg;
      }
      retry.hidden = false;
      retry.disabled = false;
    }
  }

  function reportChatLoadFailure(err, options) {
    const userInitiated = !options || options.userInitiated !== false;
    const timedOut = err && (err.name === "TimeoutError" || err.name === "AbortError");
    const msg = timedOut ? "Timed out after 10s" : (err && err.message) || "Load failed";
    if (userInitiated) {
      setStatus(msg, true);
    }
    noteChatPollDiagnostic(msg, err);
  }

  let lastChatPollDiagnostic = "";
  let lastChatPollDiagnosticAt = 0;

  function noteChatPollDiagnostic(msg, err) {
    const detail = msg + (err && err.status ? " (HTTP " + err.status + ")" : "");
    if (detail === lastChatPollDiagnostic && Date.now() - lastChatPollDiagnosticAt < 30000) {
      return;
    }
    lastChatPollDiagnostic = detail;
    lastChatPollDiagnosticAt = Date.now();
    if (typeof console !== "undefined" && console.warn) {
      console.warn("[war-room chat poll]", detail, err || "");
    }
    if (!el.chatPollDebug || !el.chatPollDebugBody) return;
    el.chatPollDebug.hidden = false;
    el.chatPollDebugBody.textContent =
      new Date().toISOString() +
      " " +
      detail +
      (err && err.body ? "\n" + JSON.stringify(err.body, null, 2) : "");
  }

  function clearChatPollDiagnostic() {
    lastChatPollDiagnostic = "";
    if (el.chatPollDebug) el.chatPollDebug.hidden = true;
    if (el.chatPollDebugBody) el.chatPollDebugBody.textContent = "";
  }

  function reportLoadFailure(err) {
    reportBoardLoadFailure(err);
    reportChatLoadFailure(err);
  }

  let supervisorHealthPollToken = 0;
  let supervisorHealthFreshnessTimer = null;

  function unavailableSupervisorHealth(reason) {
    return {
      state: "unavailable",
      admission: {
        transport_ready: false,
        host_observed: false,
        deployment_verified: false,
        work_admitted: false
      },
      operator_upgrade: {
        version: 1,
        state: "unavailable",
        reason: reason,
        stage: "unavailable",
        expected_outage: "unknown",
        safe_next_step: "refresh_health"
      }
    };
  }

  function supervisorBannerText(health) {
    if (!health || typeof health !== "object") return "";
    const state = health.state;
    const trunkLock = health.trunk_lock_warning;
    const upgrade = health.operator_upgrade && typeof health.operator_upgrade === "object" ? health.operator_upgrade : {};
    const admission = health.admission && typeof health.admission === "object" ? health.admission : {};
    const transitionKnown = upgrade.stage && upgrade.stage !== "unavailable";
    const transitionActive = transitionKnown && upgrade.stage !== "admission_acknowledged";
    const evidenceUnavailable = upgrade.state === "unavailable";
    const deploymentUnverified = admission.deployment_verified !== true;
    const noUpgrade = evidenceUnavailable && upgrade.reason === "no_transition" && !transitionKnown;
    const automation = health.automation || {};
    if (noUpgrade && state === "serving" && automation.ready === true &&
        admission.transport_ready === true && admission.host_observed === true && admission.work_admitted === true &&
        !admission.prerequisite_code && !health.last_error && !health.next_action && !trunkLock &&
        !(automation.degraded_reasons || []).length && !(health.recovery?.failures || []).length) return "";
    const show =
      admission.work_admitted === false ||
      (typeof trunkLock === "string" && trunkLock.length > 0) ||
      (typeof state === "string" && state.length > 0 && state !== "serving") ||
      transitionActive || evidenceUnavailable || deploymentUnverified;
    if (!show) return "";
    const parts = [];
    if (state) parts.push("Supervisor: " + state);
    const lastError = health.last_error;
    if (lastError && typeof lastError === "object") {
      const message = lastError.message || lastError.stderr_tail;
      if (message) parts.push(String(message));
    }
    if (transitionKnown && (transitionActive || evidenceUnavailable)) {
      parts.push("Upgrade: " + String(upgrade.stage));
      if (upgrade.expected_outage) parts.push("Outage: " + String(upgrade.expected_outage));
      if (Number.isInteger(upgrade.remaining_activation_starts)) {
        parts.push("Starts remaining: " + String(upgrade.remaining_activation_starts));
      }
    }
    if (evidenceUnavailable && !noUpgrade) {
      const reason = upgrade.reason;
      if (reason === "browser_observation_stale") return "Supervisor status is out of date. Waiting for a fresh response.";
      if (reason === "health_poll_failed") return "Cannot reach the supervisor. Retrying automatically.";
      if (reason === "awaiting_health_refresh" || reason === "tab_hidden") return "Checking supervisor status…";
      parts.push("Upgrade evidence unavailable: " + String(reason || "unknown").replaceAll("_", " "));
    }
    if (noUpgrade) {
      if (automation.ready === false) parts.push("Automation is " + String(automation.phase || "not ready").replaceAll("_", " "));
      if (automation.degraded_reasons?.length) parts.push(automation.degraded_reasons.join(", ").replaceAll("_", " "));
      if (admission.work_admitted !== true) parts.push("The supervisor has not confirmed that new work can start.");
      if (admission.transport_ready !== true) parts.push("The worker connection is not ready.");
      if (admission.host_observed !== true) parts.push("The running worker could not be confirmed.");
      if (admission.prerequisite_code) parts.push(String(admission.prerequisite_code).replaceAll("_", " "));
      if (health.recovery?.failures?.length) parts.push("Recovery failures · " + health.recovery.failures.length);
    }
    if (upgrade.compatibility) {
      parts.push("Compatibility: " + String(upgrade.compatibility));
    }
    if (!noUpgrade) parts.push(
      "Readiness: transport " + (admission.transport_ready === true ? "ready" : "not ready") +
      ", host " + (admission.host_observed === true ? "observed" : "unobserved") +
      ", deployment " + (admission.deployment_verified === true ? "verified" : "unverified") +
      ", work " + (admission.work_admitted === true ? "admitted" : "not admitted")
    );
    if (!noUpgrade && upgrade.safe_next_step && upgrade.safe_next_step !== "none") {
      const steps = {
        prepare_candidate: "Prepare the next version to start an upgrade.",
        refresh_health: "Waiting for a fresh supervisor status.",
      };
      parts.push("Next: " + (steps[upgrade.safe_next_step] || String(upgrade.safe_next_step).replaceAll("_", " ")));
    } else if (health.next_action) {
      parts.push("Next: " + String(health.next_action));
    }
    if (trunkLock) parts.push("Trunk lock: " + trunkLock);
    return parts.join(" — ");
  }

  function updateSupervisorBanner(health) {
    if (!el.supervisorBanner) return;
    const text = supervisorBannerText(health);
    if (el.supervisorDetail) {
      const local = health?.operator_upgrade?.reason === "no_transition" && !text;
      el.supervisorDetail.hidden = !local;
      el.supervisorDetail.textContent = local
        ? "Automation is ready and accepting work. No upgrade is in progress. " +
          (health.admission.deployment_verified ? "Deployment verified." : "This running version has no verified deployment record.")
        : "";
    }
    if (!text) {
      el.supervisorBanner.hidden = true;
      el.supervisorBanner.textContent = "";
      return;
    }
    el.supervisorBanner.textContent = text;
    el.supervisorBanner.hidden = false;
  }

  async function pollSupervisorHealth() {
    const pollToken = ++supervisorHealthPollToken;
    try {
      const health = await apiGet("/api/health", 10000);
      if (pollToken !== supervisorHealthPollToken || document.hidden) return;
      updateSupervisorBanner(health);
      if (supervisorHealthFreshnessTimer !== null) clearTimeout(supervisorHealthFreshnessTimer);
      supervisorHealthFreshnessTimer = setTimeout(function () {
        if (document.hidden) return;
        updateSupervisorBanner(unavailableSupervisorHealth("browser_observation_stale"));
      }, 10000);
    } catch (_err) {
      if (pollToken !== supervisorHealthPollToken || document.hidden) return;
      updateSupervisorBanner(unavailableSupervisorHealth("health_poll_failed"));
    }
  }

  const auditUiState = {};
  let auditStatusInFlight = null;

  function auditPagePath(section, cursor, filters) {
    const params = new URLSearchParams();
    params.set("limit", "50");
    if (cursor) params.set("cursor", cursor);
    Object.keys(filters || {}).forEach(function (name) {
      let value = filters[name];
      if (!value) return;
      if ((name === "from" || name === "to") && !/[zZ]|[+-]\d\d:\d\d$/.test(value)) {
        value += "Z";
      }
      params.set(name, value);
    });
    return "/api/health/audit/" + section + "?" + params.toString();
  }

  function pollAuditStatus(options) {
    if (!el.auditStatus || !AuditStatusUi) return Promise.resolve();
    if ((document.hidden || el.auditPane?.open === false) && !options?.force) return Promise.resolve();
    if (auditStatusInFlight) return auditStatusInFlight;
    auditStatusInFlight = apiGet("/api/health/audit")
      .then(function (payload) {
        AuditStatusUi.render(el.auditStatus, payload, {
          state: auditUiState,
          loadCoverage: function (cursor) {
            return apiGet(auditPagePath("coverage", cursor));
          },
          loadHistory: function (cursor, filters) {
            return apiGet(auditPagePath("history", cursor, filters));
          }
        });
      })
      .catch(function (err) {
        AuditStatusUi.render(el.auditStatus, {
          unavailable_evidence: [{ source: "audit_status", reason: err.message || "Unavailable" }],
          incidents: []
        }, { state: auditUiState });
      })
      .finally(function () {
        auditStatusInFlight = null;
      });
    return auditStatusInFlight;
  }

  async function apiGet(path, timeoutMs) {
    const resp = await fetch(path, { signal: deadlineSignal(timeoutMs), cache: "no-store" });
    const text = await resp.text();
    let body;
    try {
      body = JSON.parse(text);
    } catch (_e) {
      body = text;
    }
    if (!resp.ok) {
      const err = new Error(body?.error?.message || body?.error || resp.statusText);
      err.status = resp.status;
      err.body = body;
      if (resp.status === 503 && path.startsWith("/api/board?")) {
        const seconds = Number(resp.headers?.get?.("Retry-After"));
        if (Number.isInteger(seconds) && seconds > 0 && seconds <= 60) err.retrySeconds = seconds;
      }
      throw err;
    }
    return body;
  }

  async function apiPost(path, payload, timeoutMs) {
    const options = {
      method: "POST",
      signal: deadlineSignal(timeoutMs),
    };
    if (payload !== undefined) {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(payload);
    }
    const resp = await fetch(path, options);
    const text = await resp.text();
    let body;
    try {
      body = JSON.parse(text);
    } catch (_e) {
      body = { error: text || resp.statusText };
    }
    if (!resp.ok) {
      const err = new Error(body?.error?.message || body?.error || resp.statusText);
      err.status = resp.status;
      err.body = body;
      throw err;
    }
    return { status: resp.status, body };
  }

  let briefInventory = null;
  let briefTemplate = null;
  let briefSelection = null;
  let briefMode = "create";
  let briefEditTarget = null;
  let briefSubmitInFlight = false;
  let providerRecoveryTarget = null;
  let providerRecoveryInventory = null;
  let providerRecoverySelection = null;
  let providerRecoverySubmitInFlight = false;
  let providerRecoveryError = "";
  let providerRecoveryLoadToken = 0;
  let providerRecoveryFailureContext = null;
  let providerRecoveryReturnFocus = null;
  let lastInvokedBoardAction = null;
  let pendingBriefCancels = Object.create(null);
  let pendingBriefCancelLookupOk = false;
  let pendingBriefCancelRefreshAt = 0;
  let pendingBriefCancelRefreshInFlight = null;
  let pendingBriefCancelVersion = 0;
  const submittingBriefCancels = new Set();

  function refreshPendingBriefCancels(force) {
    if (pendingBriefCancelRefreshInFlight) return pendingBriefCancelRefreshInFlight;
    if (!force && Date.now() < pendingBriefCancelRefreshAt) return Promise.resolve();
    const version = pendingBriefCancelVersion;
    pendingBriefCancelLookupOk = false;
    pendingBriefCancelRefreshInFlight = apiGet("/api/brief/cancellations")
      .then(function (body) {
        if (version === pendingBriefCancelVersion) {
          pendingBriefCancels = body.reviews || Object.create(null);
        }
        pendingBriefCancelLookupOk = true;
        pendingBriefCancelRefreshAt = version === pendingBriefCancelVersion ? Date.now() + 15000 : 0;
      })
      .catch(function () {
        pendingBriefCancelLookupOk = false;
        pendingBriefCancelRefreshAt = Date.now() + 15000;
      })
      .finally(function () { pendingBriefCancelRefreshInFlight = null; });
    return pendingBriefCancelRefreshInFlight;
  }

  function setBriefInventoryRetryVisible(visible) {
    if (el.btnBriefInventoryRetry) el.btnBriefInventoryRetry.hidden = !visible;
  }

  function setBriefReloadVisible(visible) {
    if (el.btnBriefReload) el.btnBriefReload.hidden = !visible;
  }

  function updateBriefDialogState() {
    if (!BriefDefaultsUi) {
      if (el.btnSubmitBrief) el.btnSubmitBrief.disabled = true;
      return;
    }
    const trackingReady = briefTemplate ? briefTemplate.tracking_ready : true;
    if (briefTemplate && !briefTemplate.legacy && !(briefMode === "edit" && briefEditTarget && briefEditTarget.legacy)) {
      el.briefStatus.textContent = trackingReady === false ? "Install and authenticate gh or glab for this origin before creating a brief." : "";
      el.briefStatus.classList.remove("error");
      setBriefInventoryRetryVisible(false);
      el.btnSubmitBrief.disabled = briefSubmitInFlight || trackingReady === false || !BriefDefaultsUi.validPreferences(briefSelection);
      return;
    }
    const status = BriefDefaultsUi.briefStatusMessage(briefInventory, trackingReady);
    el.briefStatus.textContent = status.text;
    el.briefStatus.classList.toggle("error", !!status.error);
    setBriefInventoryRetryVisible(!!status.recoverable);
    if (!briefSelection) {
      el.btnSubmitBrief.disabled = true;
      return;
    }
    el.btnSubmitBrief.disabled = briefSubmitInFlight || !BriefDefaultsUi.canSubmitBrief(briefInventory, briefSelection, trackingReady, briefMode === "edit" ? { allowSavedUnavailable: true, savedSelection: briefEditTarget } : undefined);
  }

  function renderBriefSelectors() {
    if (!BriefDefaultsUi || !briefSelection) return;
    const neutral = briefTemplate && !briefTemplate.legacy && !(briefMode === "edit" && briefEditTarget && briefEditTarget.legacy);
    if (neutral) {
      if (el.briefProviderWrap) el.briefProviderWrap.hidden = true;
      el.briefFlexModeWrap.hidden = false;
      el.briefFlexMode.checked = !!briefSelection.flex_preference;
      el.briefFlexMode.disabled = false;
      el.briefFlexMode.onchange = function () { briefSelection.flex_preference = el.briefFlexMode.checked; updateBriefDialogState(); };
      el.briefFlexModeHelp.hidden = false;
      el.briefFlexModeHelp.textContent = "A team-wide preference applied when models are selected at activation.";
      BriefDefaultsUi.renderPreferenceSelectors(el.briefRoleSelectors, briefSelection, updateBriefDialogState);
      return;
    }
    if (el.briefProviderWrap) el.briefProviderWrap.hidden = false;
    BriefDefaultsUi.renderFlexModeControl(
      el.briefFlexModeWrap,
      el.briefFlexMode,
      briefInventory,
      briefSelection,
      {
        preserveSaved: briefMode === "edit",
        help: el.briefFlexModeHelp,
        onChange: updateBriefDialogState,
      }
    );
    BriefDefaultsUi.renderRoleSelectors(
      el.briefRoleSelectors,
      briefInventory,
      briefTemplate,
      briefSelection,
      {
        onChange: function (role, kind, value) {
          if (kind === "model") {
            briefSelection = BriefDefaultsUi.applyRoleModelChange(
              briefInventory,
              briefSelection,
              role,
              value
            );
          } else {
            briefSelection.reasoning[role] = value;
          }
          renderBriefSelectors();
          updateBriefDialogState();
        },
      },
      { preserveUnavailable: briefMode === "edit" }
    );
  }

  function populateBriefProviders() {
    if (!el.briefProvider || !briefInventory) return;
    el.briefProvider.replaceChildren();
    const providers = (briefInventory.providers || []).slice();
    if (briefMode === "edit" && briefSelection && briefSelection.provider && !providers.some(function (p) { return p.id === briefSelection.provider; })) providers.unshift({ id: briefSelection.provider, display_name: briefSelection.provider + " (saved; unavailable)", models: [] });
    providers.forEach(function (provider) {
      const option = document.createElement("option");
      option.value = provider.id;
      option.textContent = provider.display_name || provider.id;
      option.selected = provider.id === briefSelection.provider;
      el.briefProvider.appendChild(option);
    });
    el.briefProvider.disabled = !(briefInventory.providers || []).length;
  }

  function applyBriefLoadedState() {
    if (!BriefDefaultsUi || !briefTemplate) return;
    const neutral = !briefTemplate.legacy && !(briefMode === "edit" && briefEditTarget && briefEditTarget.legacy);
    if (neutral) {
      briefSelection = BriefDefaultsUi.initialPreferences(briefTemplate);
      if (briefMode === "edit" && briefEditTarget) {
        briefSelection = BriefDefaultsUi.initialPreferences({ saved: briefEditTarget });
      }
      renderBriefSelectors();
      updateBriefDialogState();
      return;
    }
    briefSelection = BriefDefaultsUi.initialSelection(briefInventory, briefTemplate, { preserveSaved: briefMode === "edit" });
    if (briefMode === "edit" && briefEditTarget) {
      briefSelection.provider = briefEditTarget.provider;
      briefSelection.models = Object.assign({}, briefEditTarget.models);
      briefSelection.reasoning = Object.assign({}, briefEditTarget.reasoning || {});
      briefSelection.flex_mode = briefEditTarget.flex_mode === true;
    }
    populateBriefProviders();
    el.briefProvider.onchange = function () {
      briefSelection = BriefDefaultsUi.applyProviderChange(
        briefInventory,
        briefTemplate,
        briefSelection,
        el.briefProvider.value
      );
      renderBriefSelectors();
      updateBriefDialogState();
    };
    renderBriefSelectors();
    updateBriefDialogState();
  }

  async function loadBriefDialogData(forceRefresh) {
    if (!BriefDefaultsUi) {
      throw new Error("Brief defaults UI is unavailable");
    }
    briefInventory = null;
    briefTemplate = null;
    briefSelection = null;
    populateBriefProviders();
    if (el.briefRoleSelectors) el.briefRoleSelectors.replaceChildren();
    updateBriefDialogState();

    briefTemplate = await apiGet("/api/brief/template");
    const legacy = briefMode === "edit" && briefEditTarget && briefEditTarget.legacy;
    if (legacy) {
      const inventoryUrl = forceRefresh ? "/api/brief/inventory/refresh" : "/api/brief/inventory";
      briefInventory = forceRefresh ? (await apiPost(inventoryUrl, {})).body : await apiGet(inventoryUrl);
      briefTemplate.legacy = true;
    }
    applyBriefLoadedState();
  }

  function resetBriefForm() {
    el.briefForm.reset();
    setBriefReloadVisible(false);
    if (el.briefDialogTitle) el.briefDialogTitle.textContent = briefMode === "edit" ? "Edit backlog brief" : "Create a feature brief";
    if (el.briefDialogHelp) el.briefDialogHelp.textContent = briefMode === "edit" ? "Submit a review request; the approved backlog brief is unchanged until merge and refresh." : "Submitting opens a merge request. Merge it to add the epic to the backlog.";
    if (el.btnSubmitBrief) el.btnSubmitBrief.textContent = briefMode === "edit" ? "Create edit merge request" : "Create merge request";
  }

  function fillBriefForm(data) {
    ["title", "intent", "success_criteria", "constraints", "additional_markdown"].forEach(function (name) { const field = el.briefForm.elements[name]; if (field) field.value = data[name] || ""; });
  }

  async function openBriefEdit(item) {
    briefMode = "edit"; briefEditTarget = null; resetBriefForm(); el.briefResult.hidden = true; el.briefDialog.showModal();
    el.briefStatus.textContent = "Loading saved brief…";
    try {
      const data = await apiGet("/api/brief/edit?epic_id=" + encodeURIComponent(item.id));
      briefEditTarget = { epic_id: data.epic_id, provider: data.provider, models: Object.assign({}, data.models), reasoning: Object.assign({}, data.reasoning || {}), flex_mode: data.flex_mode, model_preferences: data.model_preferences, flex_preference: data.flex_preference, legacy: !!data.legacy, source_path: data.source_path, source_revision: data.source_revision };
      fillBriefForm(data); await loadBriefDialogData(false); briefSelection.reasoning = Object.assign({}, data.reasoning || {}); renderBriefSelectors(); updateBriefDialogState();
    } catch (err) { el.briefStatus.textContent = (err.body && err.body.error) || err.message || "Could not load brief"; el.briefStatus.classList.add("error"); }
  }

  async function cancelBacklogEpic(item) {
    if (pendingBriefCancels[item.id] || submittingBriefCancels.has(item.id) || !pendingBriefCancelLookupOk) return;
    const answer = window.prompt("Reason for cancelling " + item.id + "? A review request will be created.");
    if (answer === null) return;
    const reason = answer.trim();
    if (!reason) {
      setStatus("Enter a cancellation reason for " + item.id + ".", true);
      return;
    }
    submittingBriefCancels.add(item.id);
    if (lastBoardView) renderBoard(lastBoardView);
    setStatus("Preparing cancellation review for " + item.id + "…", false);
    try {
      const current = await apiGet("/api/brief/edit?epic_id=" + encodeURIComponent(item.id));
      const response = await apiPost("/api/brief/cancel", {
        epic_id: item.id,
        source_path: current.source_path,
        source_revision: current.source_revision,
        reason: reason,
      });
      pendingBriefCancelVersion += 1;
      pendingBriefCancelRefreshAt = 0;
      pendingBriefCancels[item.id] = { url: response.body.merge_request_url };
      if (lastBoardView) renderBoard(lastBoardView);
      setStatus("Cancellation review created for " + item.id + ". Merge it to cancel the epic.", false);
    } catch (err) {
      if (err.body && err.body.code === "pending_cancel" && err.body.review_url) {
        pendingBriefCancelVersion += 1;
        pendingBriefCancelRefreshAt = 0;
        pendingBriefCancels[item.id] = { url: err.body.review_url };
        if (lastBoardView) renderBoard(lastBoardView);
        setStatus("Cancellation review already awaits approval for " + item.id + ".", false);
        return;
      }
      setStatus((err.body && err.body.error) || err.message || "Could not prepare cancellation review", true);
      if (err.body && err.body.reload) await refreshBoard();
    } finally {
      submittingBriefCancels.delete(item.id);
      if (lastBoardView) renderBoard(lastBoardView);
    }
  }

  async function openBriefDialog() {
    briefMode = "create"; briefEditTarget = null; resetBriefForm();
    el.briefStatus.classList.remove("error");
    el.briefResult.hidden = true;
    setBriefInventoryRetryVisible(false);
    el.briefDialog.showModal();
    el.briefStatus.textContent = "Loading brief preferences…";
    try {
      await loadBriefDialogData(false);
    } catch (err) {
      briefTemplate = briefTemplate || { tracking_ready: true };
      briefSelection = null;
      el.briefStatus.textContent = err.message || "Could not load brief defaults";
      el.briefStatus.classList.add("error");
      setBriefInventoryRetryVisible(true);
      el.btnSubmitBrief.disabled = true;
    }
  }

  async function retryBriefInventory() {
    el.briefStatus.classList.remove("error");
    el.briefStatus.textContent = "Refreshing model inventory…";
    setBriefInventoryRetryVisible(false);
    el.btnSubmitBrief.disabled = true;
    try {
      await loadBriefDialogData(true);
    } catch (err) {
      el.briefStatus.textContent = err.message || "Could not refresh model inventory";
      el.briefStatus.classList.add("error");
      setBriefInventoryRetryVisible(true);
      el.btnSubmitBrief.disabled = true;
    }
  }

  async function submitBrief(ev) {
    ev.preventDefault();
    if (!BriefDefaultsUi || !briefSelection) return;
    const form = new FormData(el.briefForm);
    const fields = Object.fromEntries(form.entries());
    delete fields.provider;
    const neutral = briefTemplate && !briefTemplate.legacy && !(briefMode === "edit" && briefEditTarget && briefEditTarget.legacy);
    const payload = neutral
      ? BriefDefaultsUi.buildPreferencePayload(fields, briefSelection, briefMode === "edit" ? briefEditTarget : null)
      : (briefMode === "edit" ? BriefDefaultsUi.buildEditSubmitPayload(fields, briefSelection, briefEditTarget) : BriefDefaultsUi.buildSubmitPayload(fields, briefSelection));
    briefSubmitInFlight = true;
    el.btnSubmitBrief.disabled = true;
    el.briefStatus.classList.remove("error");
    el.briefStatus.textContent = "Creating branch and merge request…";
    try {
      const response = await apiPost(briefMode === "edit" ? "/api/brief/edit" : "/api/briefs", payload);
      el.briefStatus.textContent = "Brief created. Review and merge it to add it to the backlog.";
      el.briefResult.replaceChildren();
      const link = document.createElement("a");
      link.href = response.body.merge_request_url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = "Open " + response.body.epic_id + " merge request";
      el.briefResult.appendChild(link);
      el.briefResult.hidden = false;
    } catch (err) {
      el.briefStatus.textContent = (err.body && err.body.error) || err.message || "Brief creation failed";
      el.briefStatus.classList.add("error");
      if (err.body && err.body.reload) {
        el.briefStatus.textContent += " Reload the brief to compare, then reapply your edits.";
        setBriefReloadVisible(true);
      }
    } finally {
      briefSubmitInFlight = false;
      updateBriefDialogState();
    }
  }

  async function pullMain() {
    el.btnPullMain.disabled = true;
    el.syncStatus.textContent = "Refreshing briefs…";
    try {
      const response = await apiPost("/api/sync/pull", {});
      const added = response.body.new_briefs || [];
      el.syncStatus.textContent = added.length ? "Imported briefs: " + added.join(", ") : "No new briefs";
      await refreshBoard();
    } catch (err) {
      el.syncStatus.textContent = (err.body && err.body.error) || err.message || "Brief refresh failed";
      el.syncStatus.classList.add("error");
    } finally {
      el.btnPullMain.disabled = false;
    }
  }

  function visibleBoardView(view) {
    if (!view || !BoardFocusApi || !boardFocus) return view;
    return BoardFocusApi.applyBoardLens(view, boardFocus);
  }

  function reconcileFeatureAttention(view) {
    if (!view || !view.feature_attention) return view;
    const incoming = view.feature_attention;
    const revision = incoming.state === "available" && Number.isInteger(incoming.revision)
      ? incoming.revision : null;
    if (
      revision !== null &&
      attentionHighWaterRevision !== null &&
      revision < attentionHighWaterRevision &&
      featureAttentionProjection
    ) {
      view.feature_attention = featureAttentionProjection;
      return view;
    }
    if (revision !== null) {
      attentionHighWaterRevision = revision;
      featureAttentionProjection = incoming;
    } else {
      featureAttentionProjection = incoming;
    }
    return view;
  }

  function featureAttention(featureId) {
    const projection = featureAttentionProjection;
    return projection && projection.state === "available" && projection.features
      ? projection.features[featureId] : null;
  }

  function updateAttentionStatus() {
    const status = document.getElementById("feature-attention-status");
    if (!status) return;
    const projection = featureAttentionProjection;
    const unavailable = projection && projection.state !== "available";
    status.hidden = !unavailable;
    status.textContent = unavailable
      ? "New feature attention is unavailable. Mark seen is disabled until storage recovers."
      : "";
    status.title = unavailable && projection.reason ? projection.reason : "";
  }

  function applyMarkSeenResponse(featureId, body) {
    if (!body || !Number.isInteger(body.revision) || !body.attention) return;
    if (attentionHighWaterRevision !== null && body.revision < attentionHighWaterRevision) return;
    const current = featureAttentionProjection;
    if (!current || current.state !== "available") return;
    const next = Object.assign({}, current, {
      revision: body.revision,
      features: Object.assign({}, current.features),
      epic_new_counts: Object.assign({}, current.epic_new_counts),
    });
    next.features[featureId] = body.attention;
    const epicId = body.attention.epic_id;
    if (epicId && next.epic_new_counts[epicId]) {
      const remaining = next.epic_new_counts[epicId] - 1;
      if (remaining > 0) next.epic_new_counts[epicId] = remaining;
      else delete next.epic_new_counts[epicId];
    }
    attentionHighWaterRevision = body.revision;
    featureAttentionProjection = next;
    if (lastBoardView) lastBoardView.feature_attention = next;
  }

  function focusFeatureAction(featureId) {
    if (!el.board) return;
    const row = Array.from(el.board.querySelectorAll('.board-row[data-tier="feature"]')).find(
      function (candidate) { return candidate.dataset.id === featureId; }
    );
    if (!row) return;
    const target = Array.from(row.querySelectorAll("button, a")).find(function (candidate) {
      return !candidate.disabled && ["View plan", "Review scope"].includes(candidate.textContent);
    }) || row.querySelector(".board-lens-toggle");
    if (target && typeof target.focus === "function") target.focus();
  }

  function appendFeatureAttention(row, actions, item) {
    const attention = featureAttention(item.id);
    if (!attention || attention.new !== true) return;
    const marker = document.createElement("span");
    marker.className = "feature-new-marker";
    marker.textContent = "New";
    marker.setAttribute("aria-label", "New feature: " + item.id);
    row.querySelector(".board-row-title").prepend(marker);
    if (!featureAttentionProjection.can_acknowledge) return;

    const feedback = document.createElement("span");
    feedback.className = "feature-attention-feedback";
    feedback.setAttribute("role", "status");
    feedback.setAttribute("aria-live", "polite");
    row.appendChild(feedback);

    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Dismiss New badge";
    button.setAttribute(
      "aria-label",
      "Mark " + item.id + " seen for everyone using this workspace"
    );
    button.addEventListener("click", async function (ev) {
      ev.stopPropagation();
      if (button.disabled) return;
      button.disabled = true;
      button.textContent = "Marking…";
      feedback.textContent = "Saving workspace acknowledgement…";
      feedback.classList.remove("error");
      try {
        const response = await apiPost("/api/feature_attention/mark_seen", {
          feature_id: item.id,
        });
        applyMarkSeenResponse(item.id, response.body);
        renderBoard(lastBoardView);
        focusFeatureAction(item.id);
      } catch (err) {
        feedback.textContent = "Mark seen failed: " + (err.message || String(err));
        feedback.classList.add("error");
        button.disabled = false;
        button.textContent = "Dismiss New badge";
        button.focus();
      }
    });
    actions.appendChild(button);
  }

  function appendEpicAttention(row, actions, item) {
    const projection = featureAttentionProjection;
    const count = projection && projection.state === "available" && projection.epic_new_counts
      ? projection.epic_new_counts[item.id] : 0;
    if (!count) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "epic-new-count";
    button.textContent = count + (count === 1 ? " New feature" : " New features");
    button.setAttribute("aria-expanded", boardFocus && boardFocus.selected_epic_id === item.id ? "true" : "false");
    button.setAttribute("aria-label", "Reveal " + count + " New " + (count === 1 ? "feature" : "features") + " in " + item.id);
    button.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (!boardFocus || !BoardFocusApi || !lastBoardView) return;
      if (boardFocus.selected_epic_id !== item.id) {
        boardFocus = BoardFocusApi.toggleEpicSelection(boardFocus, item.id, lastBoardView);
      }
      renderBoard(lastBoardView);
      function focusFirstNewFeature() {
        const first = el.board.querySelector('.board-row[data-tier="feature"] .feature-new-marker');
        const firstRow = first && first.closest(".board-row");
        if (!firstRow) return false;
        focusFeatureAction(firstRow.dataset.id);
        return true;
      }
      if (!focusFirstNewFeature()) {
        refreshBoard({ refreshRelated: false, forceFresh: false }).then(focusFirstNewFeature);
      }
    });
    actions.appendChild(button);
  }

  function renderFeaturesLensEmpty(tierEl, empty) {
    if (!tierEl) return;
    const msg = tierEl.querySelector("[data-board-features-lens-empty]");
    if (msg) {
      msg.hidden = !empty;
    }
  }

  function renderTasksLensEmpty(tierEl, empty) {
    if (!tierEl) return;
    const msg = tierEl.querySelector("[data-board-tasks-lens-empty]");
    if (msg) {
      msg.hidden = !empty;
    }
  }

  function completedColumnElements(tierEl) {
    return tierEl.querySelector('[data-column="3_completed"]');
  }

  function unavailableActionLink(label, title) {
    const link = document.createElement("span");
    link.className = "board-action-link board-action-link-unavailable";
    link.setAttribute("role", "link");
    link.setAttribute("aria-disabled", "true");
    link.title = title;
    link.textContent = label;
    return link;
  }

  function renderCompletedEpicsHistory(tierEl, view) {
    if (!tierEl) return;
    const slot = tierEl.querySelector('[data-board-completed-history][data-board-tier="epics"]');
    if (!slot) return;
    slot.innerHTML = "";
    if (!view || !view.board) return;
    const history = view.board.completed_epics_history;
    if (!history) return;
    const label = history.path || "Completed epics history";
    if (history.available && history.url) {
      slot.appendChild(actionLink(label, history.url));
    } else {
      slot.appendChild(
        unavailableActionLink(label, "Repository history link unavailable.")
      );
    }
  }

  function renderCompletedColumn(tierEl, tier, visibleView) {
    const columnWrap = completedColumnElements(tierEl);
    if (!columnWrap || !boardFocus || !BoardFocusApi) return;
    const col = "3_completed";
    const colEl = columnWrap.querySelector('[data-column-body="3_completed"]');
    const countEl = columnWrap.querySelector("[data-board-completed-count]");
    const collapseBtn = columnWrap.querySelector("[data-board-completed-collapse]");
    const collapsed = !!boardFocus.completed_collapsed[tier];
    const count = BoardFocusApi.countVisibleInColumn(visibleView, tier, col);

    columnWrap.classList.toggle("board-column-completed-collapsed", collapsed);
    if (countEl) {
      countEl.textContent = count === 1 ? "1 card" : count + " cards";
      if (tier === "features") {
        const pending = (visibleView[tier][col] || []).filter(item => item.merged_attention).length;
        const closed = (visibleView[tier][col] || []).filter(item => item.team_close_state === "closed").length;
        if (closed) countEl.textContent += " · " + closed + (closed === 1 ? " team closed" : " teams closed");
        if (pending) countEl.textContent += " · " + pending + " in closeout";
        countEl.classList.toggle("error", pending > 0);
      }
      countEl.hidden = !collapsed;
    }
    if (collapseBtn) {
      collapseBtn.setAttribute("aria-expanded", collapsed ? "false" : "true");
      collapseBtn.textContent = collapsed ? "Expand" : "Collapse";
    }
    if (!colEl) return;
    colEl.innerHTML = "";
    if (!collapsed) {
      (visibleView[tier][col] || []).forEach(function (item) {
        colEl.appendChild(buildRow(item, tier, col));
      });
    }
  }

  function renderBoard(view) {
    const renderStartedAt = performance.now();
    const active = document.activeElement;
    const requestFocus = active?.dataset?.operatorRequest;
    const requestWork = requestFocus && active.closest(".board-row")?.dataset.id;
    const focusedRow = active?.closest(".board-row");
    const focusedWork = focusedRow?.dataset.id;
    const focusedLens = active?.classList.contains("board-lens-toggle");
    const focusedLensVisible = focusedLens && active.matches(":focus-visible");
    const focusedAttemptEvidence = focusedWork && active?.dataset?.taskAttemptEvidenceKey;
    const focusedLabel = focusedWork && active.textContent;
    const focusedHref = focusedWork && active.getAttribute("href");
    reconcileFeatureAttention(view);
    lastBoardView = view;
    for (const [id, state] of reviewActions) {
      const identity = cardReview(findBoardItem(id))?.merge_identity;
      if (!identity) reviewActions.delete(id);
      else if (JSON.stringify(identity) !== state.key) {
        reviewActions.set(id, { key: JSON.stringify(identity), pending: false,
          message: "Review changed. Inspect the new revision and destination." });
      }
    }
    readyFeaturePlans = new Set(Object.values(view.features).flat().filter(featurePlanReady).map(item => item.id));
    reconcileLifecycleActions();
    updateAttentionStatus();
    renderCurrentDependencySummary(view);
    renderFeatureRoomReview(view);
    if ((backlogPriorityUi && backlogPriorityUi.isDragging()) ||
        (backlogEpicPriorityUi && backlogEpicPriorityUi.isDragging())) return;
    if (!backlogPriorityUi && BacklogPriorityUiApi) {
      backlogPriorityUi = BacklogPriorityUiApi.createController({
        document: document,
        board: el.board,
        apiPost: apiPost,
        setStatus: setStatus,
        rerender: function () {
          if (lastBoardView) renderBoard(lastBoardView);
        },
      });
    }
    if (!backlogEpicPriorityUi && BacklogPriorityUiApi) {
      backlogEpicPriorityUi = BacklogPriorityUiApi.createController({
        scope: "epic",
        document: document,
        board: el.board,
        apiPost: apiPost,
        setStatus: setStatus,
        rerender: function () {
          if (lastBoardView) renderBoard(lastBoardView);
        },
      });
    }
    if (backlogPriorityUi) backlogPriorityUi.syncBoard(view);
    if (backlogEpicPriorityUi) backlogEpicPriorityUi.syncBoard(view);
    reconcileRecoveryIncidentToasts(view);
    if (BoardFocusApi && boardFocus) {
      boardFocus = BoardFocusApi.reconcileFocusWithLens(view, boardFocus);
    }
    const openCards = new Set(Array.from(
      el.board.querySelectorAll(".board-card-details[open]"),
      details => details.closest(".board-row").dataset.id
    ));
    const openReadiness = new Set(Array.from(
      el.board.querySelectorAll(".feature-readiness-details[open]"),
      details => details.closest(".board-row")?.dataset.id
    ));
    const visibleView = visibleBoardView(view);
    const featuresLensEmpty =
      BoardFocusApi && boardFocus
        ? BoardFocusApi.isFeaturesLensEmpty(view, boardFocus)
        : false;
    const tasksLensEmpty =
      BoardFocusApi && boardFocus ? BoardFocusApi.isTasksLensEmpty(boardFocus) : true;
    ["epics", "features", "tasks"].forEach(function (tier) {
      const tierEl = el.board.querySelector('[data-tier="' + tier + '"]');
      if (!tierEl) return;
      if (tier === "features") {
        renderFeaturesLensEmpty(tierEl, featuresLensEmpty);
      }
      if (tier === "tasks") {
        renderTasksLensEmpty(tierEl, tasksLensEmpty);
        const selectedFeature = boardFocus && boardFocus.selected_feature_id;
        renderTaskCohort(
          tierEl,
          selectedFeature,
          selectedFeature && view.task_cohorts ? view.task_cohorts[selectedFeature] : null
        );
      }
      ["1_backlog", "2_active"].forEach(function (col) {
        const colEl = tierEl.querySelector('[data-column="' + col + '"]');
        if (!colEl) return;
        colEl.innerHTML = "";
        let rows = visibleView[tier][col] || [];
        if (tier === "tasks" && col === "2_active") {
          const review = tierEl.querySelector('[data-column="task_review"]');
          const pending = rows.filter(item => item.execution?.phase === "reviewing");
          review.hidden = !pending.length;
          review.querySelector("[data-review-rows]").replaceChildren(
            ...pending.map(item => buildRow(item, tier, "task_review"))
          );
          rows = rows.filter(item => item.execution?.phase !== "reviewing");
          colEl.hidden = pending.length > 0 && !rows.length;
        }
        if (tier === "features" && col === "1_backlog" && backlogPriorityUi) {
          rows = backlogPriorityUi.orderRows(rows);
        }
        if (tier === "epics" && col === "1_backlog" && backlogEpicPriorityUi) {
          rows = backlogEpicPriorityUi.orderRows(rows);
        }
        rows.forEach(function (item) {
          colEl.appendChild(buildRow(item, tier, col));
        });
      });
      renderCompletedColumn(tierEl, tier, visibleView);
      if (tier === "epics") {
        renderCompletedEpicsHistory(tierEl, view);
      }
    });
    if (openCards.size) {
      for (const details of el.board.querySelectorAll(".board-card-details")) {
        if (openCards.has(details.closest(".board-row").dataset.id)) details.open = true;
      }
    }
    if (openReadiness.size) {
      for (const details of el.board.querySelectorAll(".feature-readiness-details")) {
        if (openReadiness.has(details.closest(".board-row")?.dataset.id)) details.open = true;
      }
    }
    if (requestWork && !active.isConnected) {
      const replacement = el.board.querySelector(
        '.board-row[data-id="' + CSS.escape(requestWork) + '"] [data-operator-request="' +
        CSS.escape(requestFocus) + '"]'
      );
      replacement?.focus();
    }
    if (backlogPriorityUi) backlogPriorityUi.restoreFocus();
    if (backlogEpicPriorityUi) backlogEpicPriorityUi.restoreFocus();
    if (focusedWork && !active.isConnected && document.activeElement === document.body) {
      const replacementRow = el.board.querySelector('.board-row[data-id="' + CSS.escape(focusedWork) + '"]');
      if (focusedLens) {
        replacementRow?.querySelector(".board-lens-toggle")?.focus({ preventScroll: !focusedLensVisible });
      } else if (focusedAttemptEvidence && replacementRow) {
        const replacement = Array.from(
          replacementRow.querySelectorAll(".task-attempt-evidence-button")
        ).find(button => button.dataset.taskAttemptEvidenceKey === focusedAttemptEvidence);
        replacement?.focus({ preventScroll: true });
      } else if (replacementRow) {
        const matches = Array.from(replacementRow.querySelectorAll("button, a, select, input, summary")).filter(function (candidate) {
          return candidate.tagName === active.tagName && candidate.textContent === focusedLabel &&
            candidate.getAttribute("href") === focusedHref && !candidate.disabled &&
            candidate.getClientRects().length;
        });
        if (matches.length === 1) matches[0].focus({ preventScroll: true });
        else if (active.dataset.reviewAction) {
          replacementRow.querySelector('[data-review-action="recheck"]')?.focus({ preventScroll: true });
        }
      }
      // A fresh projection may remove the focused action or work row.
      if (document.activeElement === document.body) {
        document.getElementById("board-heading")?.focus();
      }
    }
    // The transient loading button is disabled. Restore the new action by
    // identity once it is available, unless focus has moved to another control.
    if (focusedFeatureApprovalId) {
      const button = el.board.querySelector('[data-feature-approval-action="' + CSS.escape(focusedFeatureApprovalId) + '"]');
      if (!button || !button.disabled) {
        focusedFeatureApprovalId = null;
        if (document.activeElement === document.body || document.activeElement === document.getElementById("board-heading")) {
          button?.focus({ preventScroll: true });
        }
      }
    }
    performance.measure("cascade.board.render", {
      start: renderStartedAt,
      end: performance.now(),
    });
  }

  function wireCompletedCollapseControls() {
    if (!el.board || !BoardFocusApi) return;
    el.board.querySelectorAll("[data-board-completed-collapse]").forEach(function (btn) {
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        const tier = btn.getAttribute("data-board-tier");
        if (!tier || !boardFocus) return;
        boardFocus = BoardFocusApi.toggleCompletedCollapsed(boardFocus, tier);
        if (lastBoardView) {
          renderBoard(lastBoardView);
        }
      });
    });
  }

  function humanizeFeatureReadinessBlocker(raw) {
    if (raw === "not_approved") return null;
    const colon = raw.indexOf(":");
    const prefix = colon >= 0 ? raw.slice(0, colon) : raw;
    const payload = colon >= 0 ? raw.slice(colon + 1) : "";
    switch (prefix) {
      case "unmet_deps":
        return "Unmet dependencies: " + payload;
      case "dispatch_base_unavailable":
        return "Stacked base unavailable: " + payload;
      case "feature_awaiting_merge":
        return "Feature awaiting merge";
      case "sibling_blocked":
        return "Sibling feature blocked";
      case "review_threads_blocking":
        return "Blocking review threads";
      case "epic_inactive":
        return "Epic inactive";
      case "not_in_backlog":
        return "Not in backlog";
      default:
        return raw;
    }
  }

  function appendFeatureReadinessUi(row, actions, item, planReason) {
    const readiness = item.readiness;
    if (!readiness) return;

    if (FeatureReadinessUi && readiness.explanation) {
      const readinessUi = FeatureReadinessUi.render(document, readiness, item.id, function (href) {
        if (!href.startsWith("/plan/")) return true;
        const id = href.slice(6).split("#")[0];
        return readyFeaturePlans.has(id);
      });
      if (readinessUi) row.appendChild(readinessUi);
      if (!readiness.approved || featureApprovalActions[item.id]) {
        actions.appendChild(featureApproveActionButton(item, planReason));
      }
      return;
    }

    if (readiness.approval?.read_only) {
      const current = document.createElement("span");
      current.className = "feature-review-status";
      current.textContent = readiness.approval.explanation;
      row.appendChild(current);
      return;
    }
    if (!readiness.approved) {
      const approvalStatus = document.createElement("span");
      approvalStatus.className = "feature-review-status";
      approvalStatus.textContent = "Awaiting feature approval";
      approvalStatus.setAttribute(
        "aria-label",
        "Feature approval status: " + approvalStatus.textContent
      );
      row.appendChild(approvalStatus);
      actions.appendChild(featureApproveActionButton(item, planReason));
      return;
    }

    const lines = (readiness.blockers || [])
      .map(humanizeFeatureReadinessBlocker)
      .filter(function (line) { return line; });
    if (!lines.length) return;

    const blockersEl = document.createElement("div");
    blockersEl.className = "feature-readiness-blockers";
    blockersEl.textContent = lines.join(" · ");
    blockersEl.setAttribute("aria-label", "Feature dispatch blockers: " + lines.join("; "));
    row.appendChild(blockersEl);
  }

  function featureApprovalActionState(item) {
    let state = featureApprovalActions[item.id];
    if (!state) {
      state = featureApprovalActions[item.id] = {
        phase: "idle",
        sequence: 0,
        reviewContext: null,
        result: null,
        retryAllowed: false,
      };
    }
    const approval = item.readiness && item.readiness.approval;
    if (approval && approval.revision && state.approvedRevision &&
        approval.revision !== state.approvedRevision && approval.state !== "approved" &&
        state.phase.indexOf("saved") === 0) {
      state.phase = "idle";
      state.result = null;
      state.reviewContext = null;
      state.withoutContext = false;
    }
    if (approval && approval.state === "approved" && state.phase.indexOf("saved") !== 0) {
      state.approvedRevision = approval.revision;
      state.phase = (item.readiness.blockers || []).length ? "saved_waiting" : "saved";
      state.retryAllowed = false;
      state.result = {
        approval_result: approval.result || "approved",
        approval_state: "approved",
        approval_explanation: {
          code: "canonical_approval_current",
          message: approval.explanation || "Canonical approval evidence is current.",
        },
        affected_work_ids: approval.affected_work_ids || [item.id],
        execution_state: (item.readiness.blockers || []).length ? "waiting" : "ready",
      };
    }
    return state;
  }

  function featureApproveActionButton(item, planReason) {
    const state = featureApprovalActionState(item);
    const wrap = document.createElement("section");
    wrap.className = "feature-approval-action feature-approval-" + state.phase;
    wrap.setAttribute("aria-label", "Feature approval action for " + item.id);

    const scope = document.createElement("p");
    scope.className = "feature-approval-scope";
    if (state.reviewContext) {
      scope.textContent = "Reviewed scope: plan " + state.reviewContext.plan_revision +
        " · review " + state.reviewContext.review_unit_id +
        " · tuple " + state.reviewContext.reviewed_tuple_digest +
        " · repository " + state.reviewContext.target_repository_key + ".";
      wrap.appendChild(scope);
    }

    const feedback = document.createElement("p");
    feedback.className = "feature-approval-feedback";
    feedback.setAttribute("role", "status");
    feedback.setAttribute("aria-live", "polite");
    if (state.phase === "loading_context") {
      feedback.textContent = "Loading the current reviewed scope…";
    } else if (state.phase === "pending") {
      feedback.textContent = "Approval pending for the displayed review tuple.";
    } else if (state.phase === "scope_wait") {
      feedback.textContent = state.waitReason;
    } else if (state.result) {
      const explanation = state.result.approval_explanation || {};
      const affected = Array.isArray(state.result.affected_work_ids) && state.result.affected_work_ids.length
        ? " Affected: " + state.result.affected_work_ids.join(", ") + "."
        : "";
      feedback.textContent = "Approval " + (state.result.approval_result || "unknown") +
        " · state " + (state.result.approval_state || "unknown") +
        " · execution " + (state.result.execution_state || "unknown") + ". " +
        (explanation.message || "No explanation was returned.") + affected;
      if (state.phase === "refused" || state.phase === "unconfirmed") {
        feedback.classList.add("error");
      }
    } else if (state.withoutContext) {
      feedback.textContent = "This feature can be approved from its written plan.";
    } else if (state.reviewContext) {
      feedback.textContent = "Review the tuple above before approving this Feature.";
    }
    if (feedback.textContent) wrap.appendChild(feedback);

    if (state.phase.indexOf("saved") === 0) return wrap;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.featureApprovalAction = item.id;
    const approval = item.readiness.approval;
    const unavailable = approval?.eligible === false
      ? approval.explanation || "Approval is unavailable for the current scope."
      : state.withoutContext && planReason;
    if (unavailable) btn.title = unavailable;
    btn.disabled = !!unavailable || state.phase === "loading_context" || state.phase === "pending" ||
      (state.phase === "unconfirmed" && !state.retryAllowed);
    btn.setAttribute("aria-busy", state.phase === "loading_context" || state.phase === "pending" ? "true" : "false");
    btn.textContent = state.phase === "loading_context" ? "Loading scope…" :
      state.phase === "pending" ? "Approving…" :
      state.phase === "scope_wait" ? "Check again" :
      !state.reviewContext && !state.withoutContext ? "Check approval readiness" :
      state.phase === "unconfirmed" && !state.retryAllowed ? "Checking approval state…" :
      state.phase === "refused" || state.phase === "unconfirmed" ? "Retry approval" :
      "Approve feature";
    btn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (btn.disabled || state.phase === "pending" || state.phase === "loading_context") return;
      if (document.activeElement === btn) focusedFeatureApprovalId = item.id;
      const sequence = ++state.sequence;
      if (!state.reviewContext && !state.withoutContext) {
        state.phase = "loading_context";
        renderBoard(lastBoardView);
        apiGet("/api/architecture/reviews/" + encodeURIComponent(item.id) + "?limit=1")
          .then(function (envelope) {
            if (state.sequence !== sequence) return;
            state.withoutContext = envelope && envelope.approval_without_context === true;
            if (!state.withoutContext && (!envelope || !envelope.approval_context)) {
              const reason = envelope && (envelope.approval_wait_reason || envelope.message || envelope.reason);
              throw new Error(reason || "No current reviewed scope is available. Open the Feature plan and complete review first.");
            }
            state.reviewContext = envelope.approval_context;
            state.phase = "idle";
            state.result = null;
          })
          .catch(function (err) {
            if (state.sequence !== sequence) return;
            state.phase = "scope_wait";
            state.waitReason = err.message || String(err);
            state.result = null;
          })
          .finally(function () {
            if (state.sequence === sequence && lastBoardView) renderBoard(lastBoardView);
          });
        return;
      }

      state.phase = "pending";
      state.approvedRevision = item.readiness.approval.revision;
      state.retryAllowed = false;
      state.result = null;
      renderBoard(lastBoardView);
      apiPost("/api/approve_feature", {
        id: item.id,
        ...(state.reviewContext ? {review_context: state.reviewContext} : {}),
      }, LIFECYCLE_ACTION_DEADLINE_MS)
        .then(function (response) {
          if (state.sequence !== sequence) return;
          state.result = response.body;
          state.phase = response.body && response.body.approval_result === "approved"
            ? (response.body.execution_state === "waiting" ? "saved_waiting" : "saved")
            : "refused";
          setStatus(
            state.phase.indexOf("saved") === 0
              ? "Feature " + item.id + " approval saved."
              : ((response.body && response.body.error) || "Feature approval refused."),
            state.phase.indexOf("saved") !== 0
          );
        })
        .catch(function (err) {
          if (state.sequence !== sequence) return;
          if (err.status && err.body) {
            state.phase = "refused";
            state.result = err.body;
            state.retryAllowed = true;
            const explanation = err.body.approval_explanation || {};
            if (explanation.code === "review_context_refused") {
              state.reviewContext = null;
            }
            return;
          }
          state.phase = "unconfirmed";
          state.result = {
            approval_result: "unknown",
            approval_state: "unknown",
            approval_explanation: {
              code: "transport_unconfirmed",
              message: "Approval outcome was not confirmed; reconciling canonical board evidence before retry.",
            },
            affected_work_ids: [item.id],
            execution_state: "unknown",
          };
        })
        .finally(function () {
          if (state.sequence !== sequence) return;
          refreshBoard({ refreshRelated: false })
            .then(function (refreshed) {
              if (state.sequence !== sequence || state.phase !== "unconfirmed") return;
              const current = refreshed && findBoardItem(item.id);
              const approval = current && current.readiness && current.readiness.approval;
              if (approval && approval.state === "approved") {
                featureApprovalActionState(current);
              } else if (current && !current.readiness && current.status !== "backlog") {
                state.phase = "saved";
                state.retryAllowed = false;
                state.result = {
                  approval_result: "approved",
                  approval_state: "approved",
                  approval_explanation: {
                    code: "canonical_lifecycle_advanced",
                    message: "Canonical board state advanced beyond the approval wait.",
                  },
                  affected_work_ids: [item.id],
                  execution_state: "started",
                };
              } else {
                state.retryAllowed = !!refreshed;
                if (state.result && state.result.approval_explanation) {
                  state.result.approval_explanation.message = refreshed
                    ? "Canonical board evidence remains unapproved; retry is now available."
                    : "Canonical approval evidence could not be refreshed; retry remains disabled.";
                }
              }
            })
            .finally(function () {
              if (state.sequence === sequence && lastBoardView) renderBoard(lastBoardView);
              refreshRelatedPanels().catch(function () {});
            });
        });
    });
    wrap.appendChild(btn);
    return wrap;
  }

  function returnRefusalMessages(eligibility) {
    if (!eligibility || eligibility.eligible || !Array.isArray(eligibility.refusals)) return [];
    return eligibility.refusals
      .map(function (refusal) { return refusal && refusal.message; })
      .filter(function (message) { return typeof message === "string" && message; });
  }

  function appendEpicReturnFeedback(row, eligibility) {
    const messages = returnRefusalMessages(eligibility);
    if (!messages.length) return;
    const feedback = document.createElement("div");
    feedback.className = "epic-return-refusals";
    feedback.textContent = messages.join(" · ");
    feedback.setAttribute("aria-label", "Return to backlog unavailable: " + messages.join("; "));
    row.appendChild(feedback);
  }

  function returnRequestId() {
    if (globalThis.crypto && typeof globalThis.crypto.randomUUID === "function") {
      return globalThis.crypto.randomUUID();
    }
    return "return-" + Date.now() + "-" + Math.random().toString(36).slice(2);
  }

  async function returnEpicToBacklog(item) {
    const response = await apiPost("/api/return_epic_to_backlog", {
      epic_id: item.id,
      request_id: returnRequestId(),
    });
    const body = response.body;
    if (body.eligibility) item.return_to_backlog = body.eligibility;
    if (!body.ok) {
      const messages = returnRefusalMessages(body.eligibility);
      setStatus(messages.length ? messages.join(" · ") : (body.message || "Return to backlog was refused."), true);
    } else {
      setStatus("Return to backlog accepted for " + item.id + ".", false);
    }
    await refreshBoard();
    return body;
  }

  function providerRecoveryAction(recovery, name) {
    const actions = recovery && recovery.actions;
    return actions && actions[name] && actions[name].eligible === true;
  }

  function readinessAction(readiness, name) {
    const actions = readiness && readiness.actions;
    return actions && actions[name] && actions[name].eligible === true;
  }

  function appendProviderReadinessUi(row, item) {
    if (!ProviderRecoveryDialogUi || !item.provider_readiness) return;
    const summary = ProviderRecoveryDialogUi.readinessSummary(item.provider_readiness);
    const status = document.createElement("span");
    status.className = "provider-readiness-status provider-readiness-" + summary.kind;
    status.textContent = summary.label;
    status.title = summary.detail + " " + summary.freshness;
    status.setAttribute("aria-label", summary.label + ". " + summary.detail + " " + summary.freshness);
    row.appendChild(status);
  }

  function appendProviderRecoveryFeedback(row, recovery) {
    if (!recovery) return;
    const feedback = document.createElement("div");
    feedback.className = "provider-recovery-feedback";
    feedback.textContent = recovery.diagnostics?.supported
      ? "Provider settings now pass. The next launch will recheck the previous failure."
      : "Provider recovery: " + (recovery.reason || "Provider recovery is required.");
    feedback.setAttribute("aria-label", feedback.textContent);
    row.appendChild(feedback);
  }

  function openProviderSetup() {
    if (el.providerRecoveryDialog && el.providerRecoveryDialog.open) {
      closeProviderRecoveryDialog();
    }
    if (el.providersPane) {
      el.providersPane.open = true;
      el.providersPane.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    setProvidersStatus("Update provider credentials or setup, then retry the affected work item.", false);
    return Promise.resolve();
  }

  async function retryProviderRecovery(item) {
    let succeeded = false;
    try {
      const { body } = await apiPost("/api/provider-recovery/" + encodeURIComponent(item.id) + "/retry", {});
      succeeded = body.ok === true;
      setStatus(body.ok ? "Provider recovery resumed for " + item.id + "." : (body.reason || "Provider recovery was refused."), !body.ok);
      return body;
    } catch (err) {
      setStatus((err.body && (err.body.reason || err.body.error)) || err.message || "Provider recovery was refused.", true);
      throw err;
    } finally {
      await refreshBoard();
      if (succeeded && el.providerRecoveryDialog.open && providerRecoveryTarget && providerRecoveryTarget.id === item.id) {
        closeProviderRecoveryDialog();
      }
    }
  }

  async function continueProviderRecoveryWithoutFlex(item) {
    const action = item.provider_recovery &&
      item.provider_recovery.actions &&
      item.provider_recovery.actions.continue_without_flex;
    if (!action || action.eligible !== true) return null;
    let succeeded = false;
    try {
      const { body } = await apiPost(
        "/api/provider-recovery/" + encodeURIComponent(item.id) + "/continue-without-flex",
        {
          failed_action_id: action.action_id,
          expected_document_revision: action.document_revision,
          expected_selection_fingerprint: action.selection_fingerprint,
        }
      );
      succeeded = body.ok === true;
      setStatus(
        body.ok
          ? "Continuation without Flex accepted for " + item.id + "."
          : (body.reason || "Continuation without Flex was refused."),
        !body.ok
      );
      return body;
    } catch (err) {
      setStatus(
        (err.body && (err.body.reason || err.body.error)) ||
          err.message ||
          "Continuation without Flex was refused.",
        true
      );
      throw err;
    } finally {
      await refreshBoard();
      if (succeeded && el.providerRecoveryDialog.open && providerRecoveryTarget && providerRecoveryTarget.id === item.id) {
        closeProviderRecoveryDialog();
      }
    }
  }

  function findBoardItem(workId) {
    if (!lastBoardView) return null;
    for (const tier of ["epics", "features", "tasks"]) {
      const columns = lastBoardView[tier] || {};
      for (const rows of Object.values(columns)) {
        const match = (rows || []).find(function (item) { return item.id === workId; });
        if (match) return match;
      }
    }
    return null;
  }

  function diagnosticElement(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = text;
    return node;
  }

  function renderProviderRecoveryDiagnostics() {
    if (!ProviderRecoveryDialogUi || !providerRecoveryTarget) return;
    const recovery = providerRecoveryTarget.provider_recovery || {};
    const batch = ProviderRecoveryDialogUi.failureBatch(providerRecoveryFailureContext, recovery);
    const diagnostic = ProviderRecoveryDialogUi.diagnosticView(batch);
    el.providerRecoveryFailure.hidden = !diagnostic;
    el.providerRecoveryFailureChecks.replaceChildren();
    if (diagnostic) {
      el.providerRecoveryFailureSummary.textContent = diagnostic.summary;
      el.providerRecoveryFailureMeta.textContent =
        "Action: " + diagnostic.action + " · " + diagnostic.freshness +
        " · Selection fingerprint: " + diagnostic.fingerprint;
      diagnostic.checks.forEach(function (check) {
        const li = document.createElement("li");
        li.appendChild(diagnosticElement("span", "provider-diagnostic-role", check.role + (check.supported ? " — supported" : " — blocked")));
        li.appendChild(diagnosticElement("span", "provider-diagnostic-selection", check.selection));
        li.appendChild(diagnosticElement("span", "provider-diagnostic-reason", check.reason));
        li.appendChild(diagnosticElement("span", "provider-diagnostic-provenance", "Source: " + check.provenance));
        el.providerRecoveryFailureChecks.appendChild(li);
      });
    }
    const partial = ProviderRecoveryDialogUi.partialOutcome(providerRecoveryFailureContext);
    el.providerRecoveryPartial.hidden = !partial;
    el.providerRecoveryPartial.textContent = partial;

    const readiness = ProviderRecoveryDialogUi.readinessSummary(providerRecoveryTarget.provider_readiness);
    el.providerRecoveryReadinessSummary.textContent = readiness.label + ". " + readiness.detail;
    el.providerRecoveryReadinessFreshness.textContent = readiness.freshness;
  }

  function remedyButton(label, handler) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn-secondary";
    button.textContent = label;
    button.addEventListener("click", function () {
      button.disabled = true;
      Promise.resolve(handler()).catch(function (err) {
        providerRecoveryError = (err.body && (err.body.reason || err.body.error)) || err.message || String(err);
        updateProviderRecoveryDialogState();
      }).finally(function () {
        if (button.isConnected) button.disabled = false;
      });
    });
    return button;
  }

  function renderProviderRecoveryRemedies() {
    if (!providerRecoveryTarget || !el.providerRecoveryRemedies) return;
    const recovery = providerRecoveryTarget.provider_recovery;
    const readiness = providerRecoveryTarget.provider_readiness;
    const active = document.activeElement;
    const focusedRemedy = active?.closest?.("#provider-recovery-remedies") ? active.textContent : null;
    el.providerRecoveryRemedies.replaceChildren();
    const epicSelection = providerRecoveryTarget.provider_configuration?.epic_selection;
    if (epicSelection && !providerRecoverySubmitInFlight) {
      el.providerRecoveryRemedies.appendChild(remedyButton("Use Epic settings", function () {
        providerRecoverySelection = ProviderRecoveryDialogUi.initialSelection(
          providerRecoveryInventory, epicSelection, "feature"
        );
        providerRecoveryError = "";
        renderProviderRecoverySelectors();
        updateProviderRecoveryDialogState();
      }));
    }
    if (readinessAction(readiness, "refresh")) {
      el.providerRecoveryRemedies.appendChild(remedyButton("Refresh provider inventory", retryProviderRecoveryInventory));
    }
    if (providerRecoveryAction(recovery, "retry")) {
      el.providerRecoveryRemedies.appendChild(remedyButton("Retry provider", function () {
        return retryProviderRecovery(providerRecoveryTarget);
      }));
    }
    if (readinessAction(readiness, "provider_setup") || providerRecoveryAction(recovery, "provider_setup")) {
      el.providerRecoveryRemedies.appendChild(remedyButton("Provider setup", openProviderSetup));
    }
    if (providerRecoveryAction(recovery, "continue_without_flex")) {
      el.providerRecoveryRemedies.appendChild(remedyButton("Continue without Flex", function () {
        return continueProviderRecoveryWithoutFlex(providerRecoveryTarget);
      }));
    }
    if (!providerRecoveryAction(recovery, "change_provider") &&
        readinessAction(readiness, "change_provider") && providerRecoveryTarget.tier === "epic" &&
        providerRecoveryTarget.status !== "active") {
      el.providerRecoveryRemedies.appendChild(remedyButton("Change configuration", function () {
        closeProviderRecoveryDialog();
        return openBriefEdit(providerRecoveryTarget);
      }));
    }
    if (focusedRemedy && el.providerRecoveryDialog.open) {
      const replacement = Array.from(el.providerRecoveryRemedies.querySelectorAll("button")).find(
        button => button.textContent === focusedRemedy
      );
      (replacement || el.btnCloseProviderRecovery).focus({ preventScroll: true });
    }
  }

  function populateProviderRecoveryProviders() {
    if (!el.providerRecoveryProvider || !providerRecoveryInventory || !providerRecoverySelection) return;
    el.providerRecoveryProvider.replaceChildren();
    const providers = (providerRecoveryInventory.providers || []).slice();
    if (providerRecoverySelection.provider && !providers.some(function (provider) {
      return provider.id === providerRecoverySelection.provider;
    })) {
      providers.unshift({
        id: providerRecoverySelection.provider,
        display_name: providerRecoverySelection.provider + " (saved; unavailable)",
        models: [],
      });
    }
    providers.forEach(function (provider) {
      const option = document.createElement("option");
      option.value = provider.id;
      option.textContent = provider.display_name || provider.id;
      option.selected = provider.id === providerRecoverySelection.provider;
      el.providerRecoveryProvider.appendChild(option);
    });
    el.providerRecoveryProvider.disabled = !(providerRecoveryInventory.providers || []).length;
  }

  function renderProviderRecoveryFlexMode() {
    if (!BriefDefaultsUi || !providerRecoverySelection) return;
    const supported = BriefDefaultsUi.providerSupportsFlexMode(
      providerRecoveryInventory,
      providerRecoverySelection.provider
    );
    const unavailableSavedValue = providerRecoverySelection.flex_mode && !supported;
    el.providerRecoveryFlexModeWrap.hidden = !supported && !unavailableSavedValue;
    el.providerRecoveryFlexMode.disabled = !supported && !unavailableSavedValue;
    el.providerRecoveryFlexMode.checked = !!providerRecoverySelection.flex_mode;
    el.providerRecoveryFlexModeNote.textContent = unavailableSavedValue
      ? "Saved setting is unavailable; choose a supported provider or turn it off."
      : "";
    el.providerRecoveryFlexMode.onchange = supported || unavailableSavedValue
      ? function () {
          providerRecoverySelection.flex_mode = supported && el.providerRecoveryFlexMode.checked;
          renderProviderRecoverySelectors();
          updateProviderRecoveryDialogState();
        }
      : null;
  }

  function updateProviderRecoveryDialogState() {
    if (!ProviderRecoveryDialogUi || !providerRecoveryInventory || !providerRecoverySelection) {
      if (el.btnSubmitProviderRecovery) el.btnSubmitProviderRecovery.disabled = true;
      return;
    }
    const status = ProviderRecoveryDialogUi.statusMessage(providerRecoveryInventory);
    const canChange = !!providerRecoveryTarget?.provider_configuration ||
      providerRecoveryAction(providerRecoveryTarget?.provider_recovery, "change_provider");
    let statusText = providerRecoveryError || (canChange ? status.text : "");
    const valid = ProviderRecoveryDialogUi.canSubmit(
      providerRecoveryInventory,
      providerRecoverySelection,
      providerRecoveryTarget && providerRecoveryTarget.tier
    );
    if (canChange && !statusText && !valid) {
      statusText = "The saved selection is shown, but it is not a currently supported replacement.";
    }
    el.providerRecoveryStatus.textContent = statusText;
    el.providerRecoveryStatus.classList.toggle("error", !!providerRecoveryError || (canChange && (!!status.error || (!status.text && !valid))));
    el.btnProviderRecoveryInventoryRetry.hidden = true;
    el.btnProviderRecoveryInventoryRetry.disabled = providerRecoverySubmitInFlight;
    el.providerRecoverySelection.hidden = !canChange;
    el.btnSubmitProviderRecovery.hidden = !canChange;
    el.btnSubmitProviderRecovery.disabled = providerRecoverySubmitInFlight || !canChange || !valid;
    el.btnSubmitProviderRecovery.textContent = providerRecoverySubmitInFlight
      ? "Changing provider…"
      : "Change provider";
    el.btnCloseProviderRecovery.disabled = providerRecoverySubmitInFlight;
    el.btnCancelProviderRecovery.disabled = providerRecoverySubmitInFlight;
    el.providerRecoveryProvider.disabled = providerRecoverySubmitInFlight || !(providerRecoveryInventory.providers || []).length;
    el.providerRecoveryFlexMode.disabled = providerRecoverySubmitInFlight || el.providerRecoveryFlexMode.disabled;
    el.providerRecoveryRoleSelectors.querySelectorAll("select").forEach(function (select) {
      select.disabled = providerRecoverySubmitInFlight || select.disabled;
    });
    renderProviderRecoveryDiagnostics();
    renderProviderRecoveryRemedies();
  }

  function renderProviderRecoverySelectors() {
    if (!ProviderRecoveryDialogUi || !BriefDefaultsUi || !providerRecoveryTarget || !providerRecoverySelection) return;
    const active = document.activeElement;
    const focusedRole = active?.closest?.("#provider-recovery-role-selectors") ? active.dataset.role : null;
    const focusedKind = focusedRole && active.dataset.kind;
    populateProviderRecoveryProviders();
    renderProviderRecoveryFlexMode();
    BriefDefaultsUi.renderRoleSelectors(
      el.providerRecoveryRoleSelectors,
      providerRecoveryInventory,
      { suggestions: {} },
      providerRecoverySelection,
      {
        onChange: function (role, kind, value) {
          providerRecoveryError = "";
          if (kind === "model") {
            providerRecoverySelection = ProviderRecoveryDialogUi.applyModelChange(
              providerRecoveryInventory,
              providerRecoverySelection,
              role,
              value
            );
          } else {
            providerRecoverySelection.reasoning[role] = value;
          }
          renderProviderRecoverySelectors();
          updateProviderRecoveryDialogState();
        },
      },
      {
        preserveUnavailable: true,
        roles: ProviderRecoveryDialogUi.rolesForTier(providerRecoveryTarget.tier),
      }
    );
    if (focusedRole) {
      const replacement = Array.from(el.providerRecoveryRoleSelectors.querySelectorAll("select")).find(
        select => select.dataset.role === focusedRole && select.dataset.kind === focusedKind && !select.disabled
      );
      (replacement || el.btnCloseProviderRecovery).focus({ preventScroll: true });
    }
    el.providerRecoveryProvider.onchange = function () {
      providerRecoveryError = "";
      providerRecoverySelection = ProviderRecoveryDialogUi.applyProviderChange(
        providerRecoveryInventory,
        providerRecoverySelection,
        providerRecoveryTarget.tier,
        el.providerRecoveryProvider.value
      );
      renderProviderRecoverySelectors();
      updateProviderRecoveryDialogState();
    };
  }

  async function loadProviderRecoveryInventory(forceRefresh, loadToken) {
    const path = forceRefresh ? "/api/brief/inventory/refresh" : "/api/brief/inventory";
    const inventory = forceRefresh ? (await apiPost(path, {})).body : await apiGet(path);
    if (loadToken !== providerRecoveryLoadToken) return false;
    providerRecoveryInventory = inventory;
    renderProviderRecoverySelectors();
    updateProviderRecoveryDialogState();
    return true;
  }

  async function changeProviderRecovery(item, failureContext) {
    if (!ProviderRecoveryDialogUi || !BriefDefaultsUi || !el.providerRecoveryDialog) {
      throw new Error("Provider selection controls are unavailable in this browser.");
    }
    const loadToken = ++providerRecoveryLoadToken;
    providerRecoveryTarget = item;
    providerRecoveryFailureContext = failureContext || null;
    if (!el.providerRecoveryDialog.open) {
      providerRecoveryReturnFocus = lastInvokedBoardAction || { element: document.activeElement };
    }
    providerRecoveryInventory = { loading: true, providers: [] };
    providerRecoverySelection = ProviderRecoveryDialogUi.initialSelection(
      providerRecoveryInventory,
      item.provider_configuration?.selection || item.provider_recovery?.selection || {},
      item.tier,
      item.provider_readiness
    );
    providerRecoverySubmitInFlight = false;
    providerRecoveryError = "";
    el.providerRecoveryTitle.textContent = "Provider diagnostics for " + item.id;
    el.providerRecoverySummary.textContent = item.tier === "task"
      ? "This selection applies to this Task only."
      : item.tier === "feature"
        ? "Changing the SWE selection updates every unfinished Task, including Task overrides. Completed and cancelled Tasks keep their history."
        : "This selection applies to this Epic and future Features. Existing Features keep their own models.";
    if (item.provider_configuration) {
      el.providerRecoverySummary.textContent += " Review and approve the new selection before dispatch.";
    }
    renderProviderRecoverySelectors();
    updateProviderRecoveryDialogState();
    if (!el.providerRecoveryDialog.open) el.providerRecoveryDialog.showModal();
    if (el.btnCloseProviderRecovery && typeof el.btnCloseProviderRecovery.focus === "function") {
      el.btnCloseProviderRecovery.focus();
    }
    try {
      await loadProviderRecoveryInventory(false, loadToken);
    } catch (_err) {
      if (loadToken !== providerRecoveryLoadToken) return;
      providerRecoveryInventory = { loading: false, providers: [], refresh: { failed: true } };
      renderProviderRecoverySelectors();
      updateProviderRecoveryDialogState();
    }
  }

  async function retryProviderRecoveryInventory() {
    if (!providerRecoveryTarget || providerRecoverySubmitInFlight) return;
    const loadToken = ++providerRecoveryLoadToken;
    el.providerRecoveryStatus.textContent = "Refreshing model inventory…";
    el.providerRecoveryStatus.focus({ preventScroll: true });
    providerRecoveryError = "";
    el.providerRecoveryStatus.classList.remove("error");
    el.btnProviderRecoveryInventoryRetry.hidden = true;
    el.btnSubmitProviderRecovery.disabled = true;
    try {
      await loadProviderRecoveryInventory(true, loadToken);
      await refreshBoard();
      const refreshed = findBoardItem(providerRecoveryTarget.id);
      // Refresh diagnostics without rebasing an open edit onto another selection.
      if (refreshed && (!providerRecoveryTarget.provider_configuration ||
          (refreshed.provider_configuration && refreshed.provider_readiness.selection_fingerprint ===
            providerRecoveryTarget.provider_readiness.selection_fingerprint))) {
        providerRecoveryTarget = refreshed;
      }
      renderProviderRecoveryDiagnostics();
      renderProviderRecoveryRemedies();
    } catch (_err) {
      if (loadToken !== providerRecoveryLoadToken) return;
      providerRecoveryInventory = { loading: false, providers: [], refresh: { failed: true } };
      renderProviderRecoverySelectors();
      updateProviderRecoveryDialogState();
    } finally {
      if (loadToken === providerRecoveryLoadToken && el.providerRecoveryDialog.open &&
          document.activeElement === el.providerRecoveryStatus) {
        const refresh = Array.from(el.providerRecoveryRemedies.querySelectorAll("button")).find(
          button => button.textContent === "Refresh provider inventory"
        );
        (refresh || el.btnCloseProviderRecovery).focus({ preventScroll: true });
      }
    }
  }

  async function submitProviderRecovery(ev) {
    ev.preventDefault();
    if (providerRecoverySubmitInFlight || !providerRecoveryTarget || !ProviderRecoveryDialogUi.canSubmit(
      providerRecoveryInventory,
      providerRecoverySelection,
      providerRecoveryTarget.tier
    )) return;
    const item = providerRecoveryTarget;
    if (!item.provider_configuration && !providerRecoveryAction(item.provider_recovery, "change_provider")) return;
    const payload = ProviderRecoveryDialogUi.buildPayload(providerRecoverySelection, item.tier);
    if (item.provider_configuration) {
      payload.expected_selection_fingerprint = item.provider_readiness.selection_fingerprint;
    }
    providerRecoverySubmitInFlight = true;
    el.providerRecoveryStatus.focus({ preventScroll: true });
    updateProviderRecoveryDialogState();
    el.providerRecoveryStatus.classList.remove("error");
    el.providerRecoveryStatus.textContent = "Applying provider selection…";
    try {
      const { body } = await apiPost(
        "/api/provider-recovery/" + encodeURIComponent(item.id) +
          (item.provider_configuration ? "/configure" : "/change"),
        payload, LIFECYCLE_ACTION_DEADLINE_MS
      );
      if (item.provider_configuration) {
        delete featureApprovalActions[item.id];
        setStatus("Provider selection saved for " + item.id + ". Check approval readiness on the Feature card.", false);
      } else {
        setStatus("Provider selection saved for " + item.id + ". Check the board for approval or execution status.", false);
      }
      await refreshBoard();
      el.providerRecoveryDialog.close();
      return body;
    } catch (err) {
      providerRecoveryError =
        (err.body && (err.body.reason || err.body.error)) || "Provider change was refused. Review the selection and try again.";
      return null;
    } finally {
      providerRecoverySubmitInFlight = false;
      renderProviderRecoverySelectors();
      updateProviderRecoveryDialogState();
      if (el.providerRecoveryDialog.open && document.activeElement === el.providerRecoveryStatus) {
        const next = el.btnSubmitProviderRecovery.disabled ? el.btnCloseProviderRecovery : el.btnSubmitProviderRecovery;
        next.focus({ preventScroll: true });
      }
    }
  }

  function closeProviderRecoveryDialog() {
    if (providerRecoverySubmitInFlight) return;
    providerRecoveryLoadToken += 1;
    el.providerRecoveryDialog.close();
  }

  function restoreProviderRecoveryFocus() {
    const target = providerRecoveryReturnFocus;
    providerRecoveryReturnFocus = null;
    if (!target) return;
    if (target.element && target.element.isConnected !== false && typeof target.element.focus === "function") {
      target.element.focus();
      if (document.activeElement === target.element) return;
    }
    if (target.workId && el.board) {
      const row = Array.from(el.board.querySelectorAll(".board-row")).find(function (candidate) {
        return candidate.dataset.id === target.workId;
      });
      const replacement = row && Array.from(row.querySelectorAll("button")).find(function (button) {
        return button.textContent === target.label && !button.disabled;
      });
      if (replacement) {
        replacement.focus();
        if (document.activeElement === replacement) return;
      }
    }
    // Successful recovery can remove its initiating action from the board.
    document.getElementById("board-heading")?.focus();
  }

  function taskSpanSeconds(start, end) {
    const span = Date.parse(end) - Date.parse(start);
    return Number.isFinite(span) && span >= 0 ? span / 1000 : null;
  }

  function taskDuration(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) return "unknown";
    if (seconds < 1) return Math.round(seconds * 1000) + "ms";
    if (seconds < 60) return Math.floor(seconds) + "s";
    return Math.floor(seconds / 60) + "m " + Math.floor(seconds % 60) + "s";
  }

  function updateReviewClock(clock) {
    const seconds = taskSpanSeconds(clock.dateTime, new Date().toISOString());
    if (seconds !== null) {
      const elapsed = seconds < 1 ? "0s" : taskDuration(seconds);
      clock.textContent = " · " + elapsed + " elapsed";
    }
  }

  function appendReviewActivity(parent, activity) {
    if (activity.tests_started_at) parent.appendChild(document.createTextNode(" · Running tests"));
    const clock = document.createElement("time");
    clock.className = "review-clock";
    clock.dateTime = activity.tests_started_at || activity.started_at;
    updateReviewClock(clock);
    parent.appendChild(clock);
  }

  function taskEvidenceLabel(value) {
    if (!value) return "Unknown";
    return String(value).replaceAll("_", " ").replace(/\b\w/g, character => character.toUpperCase())
      .replace(/\b(Swe|Api|Ci)\b/g, abbreviation => abbreviation.toUpperCase());
  }

  function appendTaskMetric(host, label, value) {
    const metric = document.createElement("span");
    metric.className = "task-timing-metric";
    const term = document.createElement("strong");
    term.textContent = label + " ";
    metric.append(term, value);
    host.appendChild(metric);
  }

  function renderTaskCohort(tier, featureId, cohort) {
    const summary = tier.querySelector("[data-task-cohort]");
    if (!summary) return;
    summary.replaceChildren();
    summary.hidden = !featureId;
    if (summary.hidden) return;

    const heading = document.createElement("h4");
    heading.textContent = "Comparable delivery cohort";
    const context = document.createElement("p");
    context.className = "task-cohort-context";
    context.textContent = "Selected Feature " + featureId + ". Complete attempts are compared only when their persisted scenario, input and environment match.";
    summary.append(heading, context);
    if (!cohort) {
      const unavailable = document.createElement("p");
      unavailable.textContent = "Cohort evidence is unavailable in the current board response.";
      summary.appendChild(unavailable);
      return;
    }

    const facts = document.createElement("div");
    facts.className = "task-cohort-facts";
    appendTaskMetric(facts, "Included", String(cohort.sample_size || 0));
    appendTaskMetric(facts, "Candidates", String(cohort.candidate_count || 0));
    appendTaskMetric(facts, "Missing time", String(cohort.missing_data_count || 0));
    appendTaskMetric(facts, "Incomplete", String(cohort.incomplete_count || 0));
    appendTaskMetric(facts, "Unmatched", String((cohort.incomparable_count || 0) + (cohort.unknown_configuration_count || 0)));
    summary.appendChild(facts);

    const stats = document.createElement("p");
    stats.className = "task-cohort-stats";
    if (cohort.sample_size) {
      stats.textContent = "Elapsed queue to finish · Median " + taskDuration(cohort.median_seconds) +
        " · Nearest-rank p95 " + taskDuration(cohort.p95_seconds) +
        " · Variance " + (Number.isFinite(cohort.variance_seconds_squared)
          ? Math.round(cohort.variance_seconds_squared * 100) / 100 + "s²" : "unknown");
    } else {
      stats.textContent = cohort.candidate_count
        ? "No complete matched attempts. Partial and unmatched attempts remain available below."
        : "No attempts are available for this Feature.";
    }
    summary.appendChild(stats);

    const stages = Object.entries(cohort.stages || {}).sort((left, right) =>
      (right[1].median_seconds ?? -1) - (left[1].median_seconds ?? -1)
    );
    if (stages.length) {
      const stageHeading = document.createElement("h5");
      stageHeading.textContent = "Observed stages";
      const stageList = document.createElement("ul");
      stageList.className = "task-cohort-stages";
      for (const [name, stage] of stages) {
        const item = document.createElement("li");
        const quality = (stage.qualities || ["unknown"]).map(taskEvidenceLabel).join(", ");
        const overlap = stage.overlap_warning
          ? " · Overlaps another stage; do not add to elapsed"
          : (stage.overlap_groups || []).some(group => group && group !== "unknown")
            ? " · Within elapsed; do not add"
            : "";
        item.textContent = taskEvidenceLabel(name) + " · Median " + taskDuration(stage.median_seconds) +
          " · p95 " + taskDuration(stage.p95_seconds) +
          " · " + (stage.attempt_sample_size || 0) + " timed of " + (cohort.sample_size || 0) +
          " · " + quality + overlap;
        stageList.appendChild(item);
      }
      summary.append(stageHeading, stageList);
    }
    if (cohort.truncated) {
      const bounded = document.createElement("p");
      bounded.className = "task-cohort-note";
      bounded.textContent = "Showing the 20 most recent attempts; older evidence is retained outside this board projection.";
      summary.appendChild(bounded);
    }
  }

  const expandedTimings = new Set();
  const attemptEvidence = new Map();

  function renderAttemptEvidence(host, result) {
    host.replaceChildren();
    host.dataset.state = result.state;
    if (result.state !== "available") {
      host.textContent = result.state === "loading" ? "Loading evidence…" :
        taskEvidenceLabel(result.state) + " evidence · " + taskEvidenceLabel(result.reason || result.error || "No detail returned");
      return;
    }
    const observations = [
      ...((result.evidence && result.evidence.dispatch_observations) || []),
      ...((result.evidence && result.evidence.stage_observations) || []),
    ];
    if (!observations.length) {
      host.textContent = "No reason, owner or next action was recorded for this attempt.";
      return;
    }
    const list = document.createElement("ul");
    list.className = "task-attempt-evidence-list";
    for (const observation of observations) {
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = taskEvidenceLabel(observation.stage) + " · " + taskEvidenceLabel(observation.quality || "unknown");
      const detail = document.createElement("span");
      detail.textContent = "Reason: " + taskEvidenceLabel(observation.reason) +
        " · Owner: " + taskEvidenceLabel(observation.owner) +
        " · Next action: " + taskEvidenceLabel(observation.next_action) +
        (observation.overlap_group ? " · Overlap group: " + taskEvidenceLabel(observation.overlap_group) : "");
      item.append(title, detail);
      list.appendChild(item);
    }
    host.appendChild(list);
  }

  function loadAttemptEvidence(button, host, taskId, run) {
    const key = taskId + ":" + run.attempt + ":" + run.attempt_id;
    const settle = result => {
      attemptEvidence.set(key, result);
      if (!el.board) return;
      Array.from(el.board.querySelectorAll(".task-attempt-evidence"))
        .filter(current => current.dataset.taskAttemptEvidenceKey === key)
        .forEach(current => renderAttemptEvidence(current, result));
      Array.from(el.board.querySelectorAll(".task-attempt-evidence-button"))
        .filter(current => current.dataset.taskAttemptEvidenceKey === key)
        .forEach(current => current.setAttribute("aria-busy", "false"));
    };
    button.setAttribute("aria-expanded", "true");
    const cached = attemptEvidence.get(key);
    if (cached && cached.state === "loading") {
      renderAttemptEvidence(host, cached);
      return;
    }
    if (cached && cached.state !== "error") {
      renderAttemptEvidence(host, cached);
      return;
    }
    const loading = { state: "loading" };
    attemptEvidence.set(key, loading);
    renderAttemptEvidence(host, loading);
    button.setAttribute("aria-busy", "true");
    apiGet("/api/task-attempt-evidence?task_id=" + encodeURIComponent(taskId) +
      "&attempt=" + encodeURIComponent(run.attempt) +
      "&attempt_id=" + encodeURIComponent(run.attempt_id))
      .then(result => {
        settle(result);
      })
      .catch(error => {
        const result = { state: "error", error: error.message || "Evidence read failed" };
        settle(result);
      });
  }

  function appendTaskTiming(row, item) {
    const current = item.execution;
    if (!current || (!current.queued_at && !(current.dispatch_observations || []).length)) return;
    const details = document.createElement("details");
    details.className = "task-recovery-feedback task-timing";
    const summary = document.createElement("summary");
    summary.textContent = "Attempt timing";
    summary.setAttribute("aria-label", "Attempt timing for " + item.id);
    details.appendChild(summary);
    details.open = expandedTimings.has(item.id);
    details.addEventListener("click", event => event.stopPropagation());
    details.addEventListener("toggle", () => {
      if (!details.isConnected) return;
      if (details.open) expandedTimings.add(item.id);
      else expandedTimings.delete(item.id);
    });
    const history = Array.isArray(current.attempt_history) ? current.attempt_history : [];
    const now = new Date().toISOString();
    for (const run of [current, ...history.slice(-4).reverse()]) {
      const blocked = run.phase === "repair_blocked";
      const end = run.finished_at || (blocked ? run.heartbeat_at : run === current && run.phase !== "terminal" ? now : null);
      const attempt = document.createElement("section");
      attempt.className = "task-attempt";
      const heading = document.createElement("h5");
      heading.textContent = "Attempt " + (run.attempt || "unassigned") + " · " + taskEvidenceLabel(run.outcome || run.phase || "in progress");
      const queued = run.first_queued_at || run.queued_at;
      const metrics = document.createElement("div");
      metrics.className = "task-timing-metrics";
      appendTaskMetric(metrics, "Elapsed", taskDuration(taskSpanSeconds(queued, end)));
      appendTaskMetric(metrics, "Initial queue", taskDuration(taskSpanSeconds(queued, run.started_at || (run.phase === "queued" ? end : null))));
      appendTaskMetric(metrics, "Sessions including tools", taskDuration(run.session_seconds));
      appendTaskMetric(metrics, "Checks", taskDuration(run.validation_seconds));
      appendTaskMetric(metrics, "Check setup", taskDuration(run.validation_preflight_seconds));
      appendTaskMetric(metrics, "Merge wait", taskDuration(taskSpanSeconds(run.merge_wait_started_at, end)));
      if (blocked) appendTaskMetric(metrics, "SWE launch refused", "");
      if (run.session_count && !blocked) appendTaskMetric(metrics, "Finished sessions", run.session_count);
      if (run.session_tool_calls) appendTaskMetric(metrics, "Tools in finished sessions", run.session_tool_calls);
      if (run.validation_count) appendTaskMetric(metrics, "Supervised checks", run.validation_count);
      if (run.failed_check_count) appendTaskMetric(metrics, "Failed checks this attempt", run.failed_check_count);
      if (run.dispatch_wait_started_at) {
        appendTaskMetric(metrics, "Blocked before dispatch", taskDuration(taskSpanSeconds(run.dispatch_wait_started_at, queued)));
      }
      attempt.append(heading, metrics);

      const stages = [...(run.dispatch_observations || []), ...(run.stage_observations || [])];
      if (stages.length) {
        const stageList = document.createElement("ul");
        stageList.className = "task-attempt-stages";
        for (const stage of stages) {
          const line = document.createElement("li");
          line.textContent = taskEvidenceLabel(stage.stage) + " · " + taskDuration(stage.elapsed_seconds) +
            " · " + taskEvidenceLabel(stage.quality || "unknown") +
            (stage.overlap_group ? " · Overlap: " + taskEvidenceLabel(stage.overlap_group) : "");
          stageList.appendChild(line);
        }
        attempt.appendChild(stageList);
      }
      if (run.attempt && run.attempt_id) {
        const evidenceKey = item.id + ":" + run.attempt + ":" + run.attempt_id;
        const button = document.createElement("button");
        button.type = "button";
        button.className = "task-attempt-evidence-button";
        button.textContent = "Inspect reason, owner and next action";
        button.dataset.taskAttemptEvidenceKey = evidenceKey;
        button.setAttribute("aria-expanded", "false");
        const evidence = document.createElement("div");
        evidence.className = "task-attempt-evidence";
        evidence.dataset.taskAttemptEvidenceKey = evidenceKey;
        evidence.id = "task-attempt-evidence-" + item.id + "-" + run.attempt;
        evidence.setAttribute("role", "status");
        evidence.setAttribute("aria-live", "polite");
        button.setAttribute("aria-controls", evidence.id);
        button.addEventListener("click", event => {
          event.stopPropagation();
          loadAttemptEvidence(button, evidence, item.id, run);
        });
        const cached = attemptEvidence.get(evidenceKey);
        if (cached) {
          button.setAttribute("aria-expanded", "true");
          if (cached.state === "loading") button.setAttribute("aria-busy", "true");
          renderAttemptEvidence(evidence, cached);
        }
        attempt.append(button, evidence);
      }
      details.appendChild(attempt);
    }
    const note = document.createElement("p");
    note.className = "task-timing-note";
    note.textContent = "Elapsed is authoritative. Stage spans may overlap and are not added together.";
    details.appendChild(note);
    if (history.length > 4) details.append("Showing the latest five attempts.");
    row.appendChild(details);
  }

  const reviewActions = new Map();

  function cardReview(item) {
    return item?.implementation_review?.recovery || item?.review;
  }

  function appendReviewActions(row, actions, item) {
    const review = cardReview(item);
    const identity = review?.merge_identity;
    if (!identity || identity.work_id !== item.id || identity.url !== review.url ||
        !/^https?:\/\//i.test(identity.url) || review.draft || item.implementation_review?.draft) return;

    if (item.implementation_review && item.implementation_review.review_url !== identity.url) return;
    const key = JSON.stringify(identity);
    let state = reviewActions.get(item.id);
    if (state?.key !== key) {
      state = { key, pending: false, message: "" };
      reviewActions.set(item.id, state);
    }
    const panel = document.createElement("div");
    panel.className = "card-review";
    row.appendChild(panel);
    function line(text) {
      const node = document.createElement("div");
      node.textContent = text;
      panel.appendChild(node);
      return node;
    }
    line("Last inspected destination: " + (identity.target_branch || "unknown") + " · " + (identity.target_head || "unknown"));
    line("Source: " + (identity.source_branch || "unknown") + " · " + (identity.source_head || "unknown"));
    const attempt = review.merge_attempt;
    const merged = review.host_merged || attempt?.disposition === "confirmed" ||
      item.implementation_review?.forge_state === "merged" ||
      ["awaiting_integration", "awaiting_closeout", "merged"].includes(review.state);
    if (merged) {
      state.result = "confirmed";
      if (review.closeout_step) state.step = review.closeout_step;
    }
    if (state.token !== review.merge_token) {
      state.token = review.merge_token;
      if (["changed", "refused"].includes(state.result)) state.result = null;
    }
    const outcome = state.result || attempt?.disposition;
    const messages = {
      confirmed: "Host merge confirmed.",
      queued: "Host merge queued. Recheck now to see whether it landed.",
      uncertain: "Host result unknown. Inspect the host review and recheck before retrying.",
      changed: "Review changed. Recheck now and inspect the new head and destination.",
      refused: "Merge refused. Check permissions, required checks and host policy.",
      unsupported: "Merge on the host. Cascade cannot guarantee the inspected destination branch and commit throughout submission. Open the registered review to verify the current target.",
    };
    if (outcome) line(messages[outcome] || messages.uncertain);
    if (review.state === "closed_unmerged") {
      line("Review closed without merge. Ask the owner to restore the registered review.");
    }
    const complete = identity.source_head && identity.target_branch && identity.target_head;
    if (!complete && outcome !== "confirmed") {
      line("Revision unavailable. Inspect the host review and recheck now.");
    }
    if (outcome !== "confirmed" && !review.merge_supported && outcome !== "unsupported") {
      line(messages.unsupported);
    }
    if (outcome === "confirmed") {
      const epic = item.implementation_review;
      const step = epic?.close_stage || review.closeout_step || review.delivery_status || review.state;
      const currentStep = !merged || step === "implementation_review_pending" ?
        state.step || "closeout pending" : step;
      const owner = epic?.blocker?.owner || review.closeout_blocker?.owner || review.blocker_owner || review.post_merge_delivery?.repair?.owner ||
        review.delivery?.accountable_owner || "boss";
      const next = epic?.blocker?.prerequisite || review.closeout_blocker?.prerequisite ||
        review.post_merge_delivery?.next_prerequisite ||
        review.next_prerequisite;
      line("Cascade: " + String(currentStep || "closeout pending").replaceAll("_", " ") +
        " · Owner: " + owner + (next ? " · Next: " + String(next).replaceAll("_", " ") : ""));
    }
    const feedback = line(state.message);
    feedback.setAttribute("role", "status");
    const token = review.periodic_check?.recheck_token;
    async function request(action) {
      if (state.pending || cardReview(findBoardItem(item.id)) !== review) return;
      state.pending = true;
      state.message = action === "merge" ? "Submitting inspected review…" : "Checking host…";
      renderBoard(lastBoardView);
      try {
        const payload = action === "merge" ? { merge_token: review.merge_token } : { recheck_token: token };
        const { body } = await apiPost("/api/open-reviews/" + action, { work_id: item.id, ...payload });
        if (reviewActions.get(item.id) !== state) return;
        if (body[action === "merge" ? "work_id" : "owner_id"] !== item.id) {
          state.message = "Review unavailable. Recheck the registered review.";
          return;
        }
        if (action === "merge") {
          if (state.result === "confirmed") {
            state.message = "";
            return;
          }
          const sameRoute = Object.keys(identity)
            .every(field => body[field] === undefined || body[field] === identity[field]);
          state.result = sameRoute ? body.disposition || "uncertain" : "changed";
          state.step = "closeout pending";
          state.message = "";
        } else {
          if (body.wait_type === "closeout_pending" || body.outcome === "completed") {
            state.result = "confirmed";
            state.step = body.reason || body.outcome;
          }
          const evidence = [body.outcome, body.reason, body.next_prerequisite].filter(Boolean);
          state.message = "Recheck: " + evidence.join(" · ").replaceAll("_", " ");
          if (body.reason?.includes("unavailable")) {
            state.message = "Observation unavailable. Check host access and recheck now.";
          }
        }
      } catch (error) {
        state.message = [401, 403].includes(error.status) ?
          "Permission denied. Check access to the local War Room and recheck." :
          "Result unknown. Inspect the host review and recheck now.";
        if (action === "merge" && state.result !== "confirmed") {
          state.result = [401, 403].includes(error.status) ? "refused" : "uncertain";
        }
      } finally {
        state.pending = false;
        if (reviewActions.get(item.id) === state) {
          renderBoard(lastBoardView);
          await refreshBoard({ refreshRelated: false });
        }
      }
    }
    function control(label, action) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.dataset.reviewAction = action;
      button.setAttribute("aria-disabled", String(state.pending));
      button.addEventListener("click", event => {
        event.stopPropagation();
        request(action);
      });
      actions.appendChild(button);
    }
    if (review.merge_supported && review.merge_token && complete && !outcome &&
        review.state !== "closed_unmerged" && item.implementation_review?.forge_state !== "closed") {
      control("Merge", "merge");
    }
    if (item.implementation_review?.close_stage === "completed") return;
    if (token) control("Recheck now", "recheck");
    else if (!merged) line("Recheck unavailable. Refresh the board to get current review evidence.");
  }

  function buildRow(item, tier, column) {
    const row = document.createElement("div");
    row.className = "board-row";
    row.dataset.id = item.id;
    row.dataset.tier = item.tier;
    if (item.status === "blocked") {
      row.classList.add("board-row-blocked");
    }
    if (
      tier === "epics" &&
      boardFocus &&
      boardFocus.selected_epic_id === item.id
    ) {
      row.classList.add("board-row-selected");
      row.dataset.boardEpicSelected = "true";
    }
    if (
      tier === "features" &&
      boardFocus &&
      boardFocus.selected_feature_id === item.id
    ) {
      row.classList.add("board-row-selected");
      row.dataset.boardFeatureSelected = "true";
    }

    const title = document.createElement("div");
    title.className = "board-row-title";
    title.textContent = item.id + " — " + item.title;
    row.appendChild(title);

    const cancellationReview = tier === "epics" && column === "1_backlog"
      ? pendingBriefCancels[item.id] : null;
    const info = tier === "tasks" ? row : appendCardStages(row, item, tier, column, cancellationReview);
    const scope = tier === "features" && column === "1_backlog" &&
      !(item.readiness?.approved ?? item.approved);
    const parent = scope && lastBoardView?.epics?.["2_active"]?.find(epic => epic.id === item.parent);
    const planReady = tier === "tasks" || (tier === "epics"
      ? column !== "1_backlog" && epicPlanReady(item)
      : scope ? epicPlanReady(parent)
      : featurePlanReady(item));
    const planReason = planReady ? null : tier === "epics" || scope
      ? "The Epic team must finish and sign off the plan before review."
      : "The Feature team must finish planning its tasks first.";
    if (planReason) {
      const reason = document.createElement("p");
      reason.textContent = planReason;
      info.appendChild(reason);
    }

    if (typeof appendProviderReadinessUi === "function") {
      appendProviderReadinessUi(info, item);
    }

    if (typeof appendProviderRecoveryFeedback === "function") {
      appendProviderRecoveryFeedback(info, item.provider_recovery);
    }

    if (
      tier === "features" &&
      item.review &&
      (item.review.state === "awaiting_review" || item.review.state === "closed_unmerged" || item.review.state === "preparing_review" || item.review.state === "awaiting_integration" || item.review.state === "awaiting_closeout")
    ) {
      row.classList.add("board-row-awaiting-review");
      const reviewStatus = document.createElement("span");
      reviewStatus.className = "feature-review-status";
      reviewStatus.textContent =
        item.review.state === "awaiting_integration" ? "Merged · awaiting upstream integration" :
        item.review.state === "awaiting_closeout" ?
          (item.review.delivery_status === "merge_verification_pending" ? "Merged · verification pending" : "Merged · awaiting closeout") :
        item.review.state === "closed_unmerged" ? "Review closed without merge" :
        item.review.state === "awaiting_review" ? "Awaiting review" : "Preparing review";
      reviewStatus.setAttribute("aria-label", "Feature review status: " + reviewStatus.textContent);
      info.appendChild(reviewStatus);
      appendAccountableReviewState(info, item.review, true);
      if (item.review.closeout_blocker && item.review.closeout_blocker.message) {
        const blocker = document.createElement("div");
        blocker.className = "feature-readiness-blockers";
        blocker.textContent = item.review.closeout_blocker.message;
        info.appendChild(blocker);
      }
    }

    if (tier === "features" && item.review && item.review.state === "merged" && item.team_close_state) {
      const teamStatus = document.createElement("span");
      teamStatus.className = "feature-review-status";
      teamStatus.textContent = item.team_close_state === "closed" ? "Team closed" : "Merged · team closing";
      info.appendChild(teamStatus);
    }

    if (cancellationReview) {
      row.classList.add("board-row-cancelling");
      const status = document.createElement("span");
      status.className = "epic-cancellation-status";
      status.textContent = "Cancelling · awaiting approval";
      status.setAttribute("aria-label", "Epic cancellation status: awaiting approval");
      row.appendChild(status);
    }

    if (tier === "tasks") {
      const execution = taskExecutionStatus(item);
      const status = document.createElement("span");
      status.className = "task-execution-status task-execution-status-" + execution.kind;
      status.textContent = execution.label;
      if (execution.activity) appendReviewActivity(status, execution.activity);
      status.title = execution.title;
      if (!execution.activity) status.setAttribute("aria-label", "Execution status: " + execution.label);
      row.appendChild(status);

      if (execution.detail || item.status === "active") {
        const detail = document.createElement("div");
        detail.className = execution.kind === "blocked" ? "task-merge-blocker" : "task-activity";
        detail.textContent = execution.detail || execution.title;
        row.appendChild(detail);
      }

      const run = item.execution || {};
      if (item.status === "active" || item.status === "blocked") {
        const observations = [];
        if (run.attempt) observations.push("Attempt " + run.attempt);
        const turn = run.phase === "running" && run.in_flight_turn;
        const now = new Date().toISOString();
        if (turn?.tool_reporting) {
          const count = turn.completed_tool_calls;
          observations.push(count + (count === 1 ? " tool result" : " tool results") + " this session");
          if (turn.last_tool_at) observations.push("Last result " + taskDuration(taskSpanSeconds(turn.last_tool_at, now)) + " ago");
        }
        if (turn?.started_at) observations.push("Session " + taskDuration(taskSpanSeconds(turn.started_at, now)));
        if (Number.isFinite(run.last_validation_seconds)) observations.push("Last check " + Math.round(run.last_validation_seconds) + "s");
        if (run.validation_failures) observations.push("Validation retries " + run.validation_failures);
        if (run.phase !== "reviewing" && Number.isFinite(run.heartbeat_age_seconds)) {
          const seconds = Math.floor(run.heartbeat_age_seconds);
          observations.push((run.phase === "queued" ? "Queue update " : "Heartbeat ") +
            (seconds < 60 ? seconds + "s" : Math.floor(seconds / 60) + "m") + " ago");
        }
        if (observations.length) {
          const timing = document.createElement("div");
          timing.className = "task-recovery-feedback";
          timing.textContent = observations.join(" · ");
          row.appendChild(timing);
        }
      }
      appendTaskTiming(row, item);
      appendRecoveryFeedback(row, item.recovery);

      const branch = document.createElement("div");
      branch.className = "task-branch";
      branch.textContent = "task/" + item.id;
      row.appendChild(branch);
    }

    const actions = document.createElement("div");
    actions.className = "board-row-actions";
    if (tier === "features" || tier === "epics") appendReviewActions(row, actions, item);

    let lens = null;
    if (tier === "epics" || tier === "features") {
      const epic = tier === "epics";
      lens = document.createElement("button");
      lens.type = "button";
      lens.className = "board-lens-toggle";
      lens.textContent = epic ? "Show features" : "Show tasks";
      lens.setAttribute("aria-label", lens.textContent + " for " + item.id);
      lens.setAttribute("aria-pressed", String(
        (epic ? boardFocus?.selected_epic_id : boardFocus?.selected_feature_id) === item.id
      ));
      actions.appendChild(lens);
    }

    if (tier === "epics" && column === "2_active") {
      appendEpicReturnFeedback(info, item.return_to_backlog);
      if (item.software_dependency_status && DependencyReviewUi) {
        const review = actionButton("Review dependencies", async function () {
          info.open = true;
          host.focus({ preventScroll: true });
          host.scrollIntoView({ block: "start" });
        });
        const { host } = DependencyReviewUi.appendPanel(document, info, item.software_dependency_status, {
          liveBoard: true,
          boardRead: boardReads.get(lastBoardView),
          latestBoardRead: () => boardReadSequence,
          onProjection: function (projection) {
            review.hidden = !DependencyReviewUi.needsInstallationApproval(projection);
            item.software_dependency_status = projection;
            if (projection.planning_readiness) {
              item.plan_readiness = projection.planning_readiness;
            }
          },
        });
        host.id = "dependency-review-" + item.id;
        host.tabIndex = -1;
        review.setAttribute("aria-controls", host.id);
        review.hidden = !DependencyReviewUi.needsInstallationApproval(item.software_dependency_status);
        actions.appendChild(review);
      }
    }

    if (tier === "features" && column === "1_backlog" && backlogPriorityUi) {
      backlogPriorityUi.appendMoveControls(actions, item);
      backlogPriorityUi.decorateRow(row, item);
    }
    if (tier === "epics" && column === "1_backlog" && backlogEpicPriorityUi) {
      backlogEpicPriorityUi.appendMoveControls(actions, item);
      backlogEpicPriorityUi.decorateRow(row, item);
    }

    if (item.delivery_review) {
      const delivery = item.delivery_review;
      const details = document.createElement("details");
      details.className = "task-delivery-review";
      const summary = document.createElement("summary");
      summary.textContent = "Local Task delivery review · " +
        (delivery.action && delivery.action.recovery_state || (delivery.queued ? "queued" : item.status));
      details.appendChild(summary);
      const description = document.createElement("p");
      description.textContent = "Owner: " + delivery.owner + " · Supervisor: " + delivery.supervisor +
        " · " + delivery.source_branch + " → " + delivery.target_branch;
      details.appendChild(description);
      const evidence = document.createElement("pre");
      evidence.textContent = JSON.stringify({ validation: delivery.validation,
        recovery: delivery.action && delivery.action.recovery,
        attempts: delivery.action && delivery.action.attempts }, null, 2);
      details.appendChild(evidence);
      row.appendChild(details);
    }

    if ((item.recovery_progress || item.recovery_incident) &&
        typeof appendRecoveryProgressSummary === "function") {
      appendRecoveryProgressSummary(
        row,
        actions,
        item.recovery_progress || {},
        item.recovery_incident,
        info
      );
    }

    const providerRecovery = item.provider_recovery;
    if (item.provider_configuration ||
        (typeof providerRecoveryAction === "function" && providerRecoveryAction(providerRecovery, "change_provider"))) {
      actions.appendChild(actionButton("Change provider", function () {
        return changeProviderRecovery(item);
      }));
    }
    if (typeof providerRecoveryAction === "function" && providerRecoveryAction(providerRecovery, "retry")) {
      actions.appendChild(actionButton("Retry provider", function () {
        return retryProviderRecovery(item);
      }));
    }
    if (typeof providerRecoveryAction === "function" && providerRecoveryAction(providerRecovery, "provider_setup")) {
      actions.appendChild(actionButton("Provider setup", openProviderSetup));
    }
    if (typeof providerRecoveryAction === "function" && providerRecoveryAction(providerRecovery, "continue_without_flex")) {
      actions.appendChild(actionButton("Continue without Flex", function () {
        return continueProviderRecoveryWithoutFlex(item);
      }));
    }

    const startable = OPEN_STATUSES[item.status] === true;
    if (tier === "epics") {
      if (startable && !cancellationReview) {
        actions.appendChild(actionButton("Activate team", function () {
          if (!activationDialog) return Promise.reject(new Error("Activation confirmation is unavailable"));
          return activationDialog.open(item.id);
        }));
      }
      if (column === "2_active") {
        if (
          !item.plan_approved &&
          item.plan_readiness &&
          EpicPlanReadinessUi &&
          EpicPlanReadinessUi.appendPlanEntryStatusToRow
        ) {
          EpicPlanReadinessUi.appendPlanEntryStatusToRow(document, info, item.plan_readiness);
        }
        if (item.plan_approved) {
          const approved = actionButton(
            "Approved",
            function () { return Promise.resolve(); },
            "Epic plan approved; eligible features launch automatically."
          );
          approved.classList.add("approval-confirmed");
          actions.appendChild(approved);
        } else if (!item.approval_requires_context) {
          var epicApproveDisabled =
            EpicPlanReadinessUi && EpicPlanReadinessUi.approvePlanDisabledReason
              ? EpicPlanReadinessUi.approvePlanDisabledReason(item.plan_readiness)
              : null;
          epicApproveDisabled = epicApproveDisabled || planReason;
          var approveBtn = lifecycleActionButton(
            item, "/api/approve_epic_plan", "Approve plan", "Approving…",
            "Approved — refreshing…", epicApproveDisabled
          );
          if (epicApproveDisabled && EpicPlanReadinessUi?.decorateSemanticallyDisabledButton) {
            EpicPlanReadinessUi.decorateSemanticallyDisabledButton(
              approveBtn,
              epicApproveDisabled,
              null
            );
          }
          actions.appendChild(approveBtn);
        }
        const closeReview = item.implementation_review;
        if (!closeReview) {
          actions.appendChild(actionButton("Close epic", function () {
            return confirmEpicComplete(item.id);
          }, !planReady || !item.child_count || item.completed_count !== item.child_count
            ? "Finish planning and integrate all Feature PRs before closing the Epic." : null));
        }
        const returnEligibility = item.return_to_backlog;
        if (returnEligibility) {
          const refusalMessages = returnRefusalMessages(returnEligibility);
          actions.appendChild(actionButton("Return to backlog", function () {
            return returnEpicToBacklog(item);
          }, returnEligibility.eligible ? null : refusalMessages.join("; ") || "Return to backlog is unavailable."));
        }
      }
    }
    if (tier === "features") {
      if (typeof appendFeatureAttention === "function") {
        appendFeatureAttention(row, actions, item);
      }
      appendFeatureReadinessUi(info, actions, item, planReason);
      if (column === "2_active" || item.merged_attention) {
        actions.appendChild(actionButton("Open team", function () {
          return attach(item.id, "feature");
        }));
      }
      if (item.review && item.review.url) {
        const merged = ["awaiting_integration", "awaiting_closeout", "merged"].includes(item.review.state);
        const label = merged ? "View merged review" :
          item.review.state === "closed_unmerged" ? "View closed review" : "Open review";
        const published = globalThis.OpenReviewsPane?.publishedReview(item.review);
        actions.appendChild(published ? actionLink(label, item.review.url) :
          actionButton(label, null, "Waiting for the Feature team to publish its review."));
        if (published && item.review.state === "awaiting_integration" && item.review.integration_review_url) {
          actions.appendChild(actionLink("Upstream review", item.review.integration_review_url));
        }
      }
    }
    if (tier === "tasks") {
      const recovery = item.recovery || {};
      const retryable = recovery.action === "retry" &&
        recovery.terminal_blocker && recovery.terminal_blocker.retryable === true;
      if (column === "2_active") {
        if (!item.automatic_delivery) {
          actions.appendChild(actionButton("Merge task", function () {
            return mergeTask(item.id, row);
          }, item.execution && !["awaiting_merge", "merge_blocked"].includes(item.execution.phase)
            ? "Wait for Task delivery and Feature review." : null));
        }
        if (retryable) {
          const retry = actionButton("Retry execution", function () {
            return retryTask(item.id);
          });
          retry.classList.add("task-retry-action");
          actions.appendChild(retry);
        }
        if (item.parent && (item.status === "blocked" || recovery.delivery_wait === "feature_checkout_dirty")) {
          actions.appendChild(actionButton("Draft request to Feature team", async function () {
            if (el.chatBody.value.trim()) {
              setStatus("Finish your current chat draft before preparing another request.", true);
              el.chatBody.focus();
              return;
            }
            await attach(item.parent, "feature");
            if (attachedGraphId !== item.parent || el.chatBody.value.trim()) return;
            el.chatBody.value = "Please investigate " + item.id + " and resolve its blocker. " +
              "Preserve existing work, check the current recovery evidence and resume through the supervised path when safe.";
            el.chatBody.focus();
            setStatus("Review the request for " + item.parent + " before sending.", false);
          }));
        }
      }
    }
    if (tier === "epics") {
      if (typeof appendEpicAttention === "function") {
        appendEpicAttention(row, actions, item);
      }
      if (globalThis.EpicCloseReviewUi && globalThis.EpicCloseReviewUi.append) {
        globalThis.EpicCloseReviewUi.append(document, info, actions, item.implementation_review, {
          actionLink: actionLink,
          actionButton: actionButton,
          finishClose: function () { return confirmEpicComplete(item.id); },
        });
      }
      if (column === "1_backlog") {
        actions.appendChild(actionButton("Edit", function () { return openBriefEdit(item); }));
        if (cancellationReview) {
          actions.appendChild(actionLink("Open cancellation review", cancellationReview.url));
        } else {
          const cancelDisabled = submittingBriefCancels.has(item.id)
            ? "Preparing cancellation review"
            : !pendingBriefCancelLookupOk ? "Checking cancellation reviews; retry shortly" : null;
          actions.appendChild(actionButton("Cancel", function () { return cancelBacklogEpic(item); }, cancelDisabled));
        }
      }
      if (column === "2_active") {
        actions.appendChild(actionButton("Attach", function () {
          return attach(item.id, "epic");
        }));
      }
    }

    const reviewToApprove = tier === "epics" && !item.plan_approved && item.approval_requires_context
      && item.plan_readiness?.can_approve_plan;
    const planLabel = reviewToApprove ? "Review and approve plan" : (scope ? "Review scope" : "View plan");
    actions.appendChild(actionButton(planLabel, function () {
      var planUrl = "/plan/" + item.id;
      if (tier === "epics" || tier === "features") {
        planUrl += "#plan-comments";
      }
      window.location.assign(planUrl);
      return Promise.resolve();
    }, planReason));

    function prepareLensSelection(ev) {
      if (ev.target !== lens && ev.target.closest(".board-card-details, .board-row-actions, button, a, input, select, textarea, summary, label, [role='button'], [role='link']")) return false;
      if (!boardFocus || !BoardFocusApi || !lastBoardView) return false;
      // A projection deferred during a pointer gesture belongs to the old lens.
      deferredBoardView = null;
      lens.focus({ preventScroll: true });
      return true;
    }

    if (tier === "epics") {
      row.addEventListener("click", function (ev) {
        if (!prepareLensSelection(ev)) return;
        boardFocus = BoardFocusApi.toggleEpicSelection(
          boardFocus,
          item.id,
          lastBoardView
        );
        renderBoard(lastBoardView);
        refreshBoard({ refreshRelated: false, forceFresh: false });
        refreshFlightReport();
      });
    }
    if (tier === "features") {
      row.addEventListener("click", function (ev) {
        if (!prepareLensSelection(ev)) return;
        boardFocus = BoardFocusApi.toggleFeatureSelection(
          boardFocus,
          item.id,
          lastBoardView
        );
        renderBoard(lastBoardView);
        refreshBoard({ refreshRelated: false, forceFresh: false });
        scheduleBoardPoll(BOARD_POLL_BASE_MS);
      });
    }

    const syncHelpers = branchSyncHelpers();
    if (syncHelpers) {
      syncHelpers.appendBranchSyncToRow(info, item, column, actions);
    }

    if (globalThis.OperatorDecisionUi && (item.periodic_check || item.operator_requests || item.cancellation)) {
      const decisions = document.createElement("div");
      decisions.className = "board-operator-decisions";
      globalThis.OperatorDecisionUi.appendDecisionSummary(decisions, item);
      info.appendChild(decisions);
    }
    row.appendChild(actions);
    if (tier === "epics") appendLifecycleActionFeedback(row, item);
    return row;
  }

  function epicPlanReady(item) {
    return item?.plan_approved === true || item?.plan_readiness?.can_approve_plan === true;
  }

  function featurePlanReady(item) {
    return ["implementing", "repair_blocked", "reviewing", "preparing_pr", "monitoring_pr", "closing", "closed"].includes(item?.team_phase);
  }

  function featureRepairLabel(item) {
    const ownerStage = item.stack_repair_stage || item.review?.repair?.owner_stage;
    return item.repair_blocker?.label || ({
      resolving: item.team_turn_live ? "Lead · Resolving PR conflicts" : "PR conflict repair pending",
      validating: item.team_turn_live ? "Lead · Validating merge" : "Merge validation pending",
      checking_merge: "Checking merge", publishing: "Updating PR",
    })[ownerStage];
  }

  function appendCardStages(row, item, tier, column, cancelling) {
    const epic = tier === "epics";
    const labels = {
      brief: "Brief", planning: "Planning", awaiting_approval: "Awaiting approval",
      coordinating: "Coordinating features", queued: "Queued", implementing: "Implementing",
      reviewing: "Reviewing tasks", preparing_pr: "Preparing PR", monitoring_pr: "Monitoring PR",
      closing: "Closing", closed: "Closed", cancelling: "Cancelling", cancelled: "Cancelled",
    };
    const stages = epic
      ? ["brief", "planning", "awaiting_approval", "coordinating", "preparing_pr", "monitoring_pr", "closing", "closed"]
      : ["awaiting_approval", "queued", "planning", "implementing", "reviewing", "preparing_pr", "monitoring_pr", "closing", "closed"];
    const phase = cancelling ? "cancelling" :
      ["cancelling", "cancelled"].includes(item.status) ? item.status :
      item.team_phase || (column === "3_completed" ? "closed" :
        column === "1_backlog" ? (epic ? "brief" : "awaiting_approval") : "unknown");
    const current = stages.indexOf(phase);
    const failure = phase === "preparing_pr" && item.publication_failure;
    const review = phase === "reviewing" && item.active_review;
    if (review && !review.task_id) labels.reviewing = "Reviewing integration";
    if (failure) labels.preparing_pr = "PR preparation failed";
    if (epic && phase === "monitoring_pr") {
      const health = item.implementation_review?.recovery?.evidence?.health_state;
      labels.monitoring_pr = ({
        pending: "PR open · CI running", failed: "PR open · CI failed",
        green: "PR open · CI passed", approval_only_wait: "PR open · awaiting approval",
        missing: "PR open · waiting for checks", transient_outage: "PR open · checks unavailable",
      })[health] || "Monitoring PR";
    }
    const repairLabel = featureRepairLabel(item);
    if (repairLabel && !cancelling && !item.repair_blocker && column === "2_active") labels[phase] = repairLabel;
    if (item.repair_blocker) labels.repair_blocked = item.repair_blocker.label;
    const name = labels[phase] || "Phase unknown";
    const activity = document.createElement("div");
    activity.className = "team-activity";
    const label = document.createElement("strong");
    label.textContent = review
      ? review.task_id ? "Architect · Reviewing " + review.task_id : "Lead · Reviewing integration"
      : phase === "reviewing" && item.reviewing_task_ids?.length
        ? "Review queued · " + item.reviewing_task_ids.join(", ") : name;
    if (review) appendReviewActivity(label, review);
    else if (phase === "reviewing" && item.review_attention_task_ids?.length) {
      label.textContent = "Review needs attention · " + item.review_attention_task_ids.join(", ");
    }
    activity.appendChild(label);
    if (column === "2_active" || item.team_turn_live) {
      const turn = item.team_turn_live ? "Team active" : item.worker_active ? "Worker active" :
        item.team_turn_live === false ? "Team idle" : "Activity unknown";
      if (!review) activity.appendChild(document.createTextNode(" · " + turn));
      if (item.child_count) {
        activity.appendChild(document.createTextNode(" · " + item.completed_count + "/" +
          item.child_count + (epic ? " features" : " tasks") + " done"));
      }
    }
    row.appendChild(activity);

    // A point on the current path, never a ledger of completed transitions.
    if (current >= 0) {
      const captions = {
        brief: "Brief", planning: "Plan", awaiting_approval: "Approval", coordinating: "Features",
        queued: "Queue", implementing: "Build", reviewing: "Review", preparing_pr: "Prep PR",
        monitoring_pr: "Monitor", closing: "Close", closed: "Done",
      };
      const rail = document.createElement("ol");
      rail.className = "card-stages";
      rail.setAttribute("aria-label", (epic ? "Epic" : "Feature") + " stages");
      stages.forEach(function (stage, index) {
        const step = document.createElement("li");
        const caption = document.createElement("span");
        caption.textContent = captions[stage];
        step.appendChild(caption);
        step.title = labels[stage];
        step.setAttribute("aria-label", labels[stage]);
        if (index === current) step.setAttribute("aria-current", "step");
        if (index < current) step.className = "past";
        rail.appendChild(step);
      });
      row.appendChild(rail);
    }
    const info = document.createElement("details");
    info.className = "board-card-details";
    const summary = document.createElement("summary");
    const attention = failure || item.repair_blocker || item.status === "blocked" || item.implementation_review?.blocker ||
      item.review?.closeout_blocker || item.review?.state === "closed_unmerged" ||
      item.readiness?.explanation?.summary === "needs_action" || item.recovery_incident ||
      ["waiting_blocked", "retryable_failed", "exhausted"].includes(item.recovery_progress?.primary?.state) ||
      item.provider_recovery ||
      item.operator_requests?.length;
    summary.textContent = attention ? "Needs attention · Details" : "Details";
    summary.setAttribute("aria-label", summary.textContent + " for " + item.id);
    if (attention) summary.className = "card-attention";
    info.appendChild(summary);
    if (current >= 0) {
      const path = document.createElement("p");
      stages.forEach(function (stage, index) {
        const node = document.createElement(stage === phase ? "strong" : "span");
        node.textContent = (index ? " → " : "") + labels[stage];
        path.appendChild(node);
      });
      info.appendChild(path);
      const description = {
        brief: "Activate the Epic team to turn this brief into a plan.",
        planning: epic ? "The Epic team is defining Feature scopes and dependencies." :
          "The Feature team is breaking its scope into Tasks.",
        awaiting_approval: epic ? "Review the signed plan and approve the Epic or individual Features." :
          "Review this scope for individual approval or approve the Epic plan.",
        queued: "Scope approved. Dispatch waits for capacity and any predecessors.",
        coordinating: "The Epic team coordinates approved Features and their dependencies.",
        implementing: "The Feature team is implementing Tasks or revising work after feedback.",
        reviewing: review && !review.task_id
          ? "The Feature Lead is checking how the accepted changes work together against the Feature criteria."
          : "Tasks awaiting an Architect decision · " + (item.reviewing_task_ids || []).join(", "),
        preparing_pr: epic ? "The Epic team is preparing the integration PR for review." :
          "The Feature team is preparing its changes for review.",
        monitoring_pr: "Cascade monitors the published PR for conflicts, checks and feedback.",
        closing: "The team is reconciling delivery and closeout evidence.",
        closed: "Work is complete.",
      };
      const detail = document.createElement("p");
      detail.textContent = failure
        ? failure.reason + " Last attempt " + new Date(failure.attempted_at).toLocaleString() +
          ". Cascade will retry automatically."
        : description[phase];
      info.appendChild(detail);
    }
    row.appendChild(info);
    return info;
  }

  function appendAccountableReviewState(container, review, compact, requests) {
    if (!container || !review) return;
    const repair = review.repair || {};
    const evidence = review.evidence || {};
    const ci = evidence.ci || {};
    const feedback = evidence.feedback || {};
    const postMerge = review.post_merge_delivery || {};
    const prospective = postMerge.prospective_validation || {};
    const accepted = postMerge.accepted_merge || {};
    const mergeCi = postMerge.merge_ci || {};
    const sync = postMerge.trunk_sync || {};
    const physicalBoard = postMerge.physical_board || {};
    const closure = postMerge.verified_closure || {};
    const details = document.createElement("div");
    details.className = compact ? "feature-review-accountability feature-review-accountability-compact" :
      "feature-review-accountability";
    const lines = [
      "Accountable Feature: " + (review.accountable_feature_id || "unknown") +
        " · Epic: " + (review.accountable_epic_id || "unknown"),
      ...(globalThis.OpenReviewsPane?.recoveryObligation(review) || []),
      globalThis.OpenReviewsPane ? globalThis.OpenReviewsPane.recoverySummary(review) : "",
      "Implementation: " + (review.implementation_complete ? "complete" : (review.implementation_status || "unknown")) +
        " · Delivery: " + (review.delivery_status || "unknown"),
      "CI: " + (evidence.health_state || "unknown") +
        " · policy: " + (ci.policy_status || "unknown") +
        " · feedback: " + (feedback.approval_state || feedback.status || "unknown") +
        " · freshness: " + (evidence.freshness || "unknown"),
      "Prospective: " + (prospective.state || "unavailable") +
        " · Accepted: " + (accepted.merge_sha || accepted.state || "pending") +
        (mergeCi.state === "not_applicable" ? " · Integration checks on the Epic PR" :
          " · Merge CI: " + (mergeCi.state || "unavailable")),
      "Trunk: " + (sync.state || "unavailable") +
        " · local: " + (sync.local_sha || "unavailable") +
        " · remote: " + (sync.remote_sha || "unavailable") +
        " · Board: " + (physicalBoard.state || "unavailable") +
        " · Closure: " + (closure.state || "pending"),
      "Repair generation: " + String(repair.generation || 0) +
        " · " + (repair.blocker?.label || (repair.verified ? "verified" : repair.executing ? "executing" :
          repair.admitted ? "admitted" : repair.refused ? "refused" :
          repair.waiting ? "waiting" : "not requested")),
    ];
    if (repair.blocker?.detail) lines.push(repair.blocker.detail);
    lines.forEach(function (text) {
      const line = document.createElement("p");
      line.textContent = text;
      details.appendChild(line);
    });
    if (globalThis.OpenReviewsPane) {
      if (compact) globalThis.OpenReviewsPane.periodicSummary(review).forEach(function (text) {
        const line = document.createElement("p");
        line.textContent = text;
        details.appendChild(line);
      });
      else globalThis.OpenReviewsPane.appendPeriodicCheck(details, review);
    }
    if (!compact) globalThis.OpenReviewsPane?.appendReviewDecision(details, review, requests);
    if (!compact && globalThis.OpenReviewsPane?.publishedReview(review)) details.appendChild(actionLink("Open original review", review.url));
    container.appendChild(details);
  }

  function renderFeatureRoomReview(view) {
    if (el.epicRoomReviewState) {
      el.epicRoomReviewState.innerHTML = "";
      const epic = Object.values((view && view.epics) || {}).flat().find(function (item) {
        return item.id === focusGraphId;
      });
      if (epic && epic.implementation_review && globalThis.EpicCloseReviewUi) {
        const links = document.createElement("div");
        globalThis.EpicCloseReviewUi.append(document, el.epicRoomReviewState, links,
          epic.implementation_review, { actionLink: actionLink,
            actionButton: function () { return document.createElement("span"); } });
        el.epicRoomReviewState.appendChild(links);
      }
    }
    if (!el.featureRoomReviewState) return;
    el.featureRoomReviewState.innerHTML = "";
    if (!focusGraphId || focusGraphId.indexOf("feat_") !== 0 || !view || !view.features) return;
    let selected = null;
    Object.keys(view.features).some(function (column) {
      selected = (view.features[column] || []).find(function (item) {
        return item.id === focusGraphId;
      }) || null;
      return !!selected;
    });
    if (!selected || !selected.review) {
      const empty = document.createElement("p");
      empty.textContent = "No accountable open-review state is published.";
      el.featureRoomReviewState.appendChild(empty);
      return;
    }
    appendAccountableReviewState(el.featureRoomReviewState, selected.review, false, selected.operator_requests);
  }

  function taskExecutionStatus(item) {
    if (item.status === "completed" || item.status === "cancelled") {
      const replacement = item.execution?.task_review?.replacement_id || item.cancellation?.replacement_id;
      if (replacement) return {kind: "idle", label: "Replaced by " + replacement, title: "The Feature team issued revised instructions."};
      return {kind: "idle", label: item.status === "completed" ? "Complete" : "Cancelled", title: "Execution ended."};
    }
    if (item.execution?.repair_blocker) {
      const {label, detail} = item.execution.repair_blocker;
      return {kind: "blocked", label, title: detail, detail};
    }
    if (item.execution?.phase === "reviewing") {
      const review = item.execution.task_review;
      const message = (item.parent || "The Feature team") + (review?.failure
        ? " must review the failed attempt." : " must review the proposed changes.");
      const revisions = review?.replacement_of ? " Replacement for " + review.replacement_of + "."
        : review?.focused_revision_used ? " Final focused correction used."
        : review ? " " + review.round + " of " + review.limit + " revisions used." : "";
      const activity = item.execution.review_activity;
      if (activity) {
        const subject = review?.failure ? "the failed attempt" : "the proposed changes";
        return {kind: "reviewing", label: "Under review", activity,
          title: "The Feature Architect is reviewing " + subject + "." + revisions};
      }
      if (review?.decision === "wait_for_correction") {
        const detail = "Verification resumes after " + review.correction_task_id + " merges into the Feature." + revisions;
        return {kind: "idle", label: "Waiting for " + review.correction_task_id, title: detail, detail};
      }
      if (review?.correction_unavailable) {
        const detail = review.correction_task_id + " is unavailable. Ask the Feature team to choose the next step.";
        return {kind: "blocked", label: "Correction unavailable", title: detail, detail};
      }
      if (review?.unchanged_after_feedback) {
        const detail = "The same Task commit and Feature base returned after feedback. Ask the Feature team to resolve the blocker.";
        return {kind: "blocked", label: "Unchanged after feedback", title: detail, detail};
      }
      if (review?.unchanged_after_replan) {
        const detail = "The Task returned the same commit on the same Feature base after replanning. Automatic review paused. Ask the Feature team to resolve the blocker and review the Task.";
        return {kind: "blocked", label: "Unchanged after replan", title: detail, detail};
      }
      if (review?.needs_attention) {
        const detail = "The Architect finished twice without recording a decision. Check the Feature conversation and ask the team to retry review_task.";
        return {kind: "blocked", label: "Review needs attention", title: detail, detail};
      }
      return { kind: "reviewing", label: "Awaiting Feature review", title: message + revisions };
    }
    const unmet = (item.dependency_status?.dependencies || []).filter(function (dep) {
      return dep.outcome !== "satisfied";
    });
    if (unmet.length) {
      const reason = unmet.map(function (dep) { return dep.work_id + " · " + dep.explanation; }).join(" ");
      return {kind: "blocked", label: "Waiting for dependencies", title: reason, detail: reason};
    }
    const dispatchBlocker = item.execution && item.execution.dispatch_blocker;
    if (dispatchBlocker && (item.status === "backlog" || item.status === "ready_to_plan")) {
      const reason = dispatchBlocker.detail || String(dispatchBlocker.reason || "Waiting for dispatch prerequisites").replaceAll("_", " ");
      const since = taskSpanSeconds(dispatchBlocker.first_observed_at, new Date().toISOString());
      const owner = dispatchBlocker.accountable_role === "operator" ? "operator" : "Feature Architect";
      const detail = reason + (since === null ? "" : " Waiting " + taskDuration(since) + " for the " + owner + ".");
      return {kind: "blocked", label: "Dispatch blocked", detail: detail, title: detail};
    }
    if (item.status === "blocked" && item.execution?.phase !== "merge_blocked") {
      const error = String((item.execution || {}).last_error || "");
      const reasons = {
        permission_refused: "The worker needs access to a required resource.",
        transient_forge_failure: "The worker lost its connection or a service timed out.",
        background_error: "The background worker stopped unexpectedly.",
        tests_red: "Validation tests failed.",
        spec_error: "The task instructions could not be applied.",
        no_task_changes: "The worker finished without delivering changes.",
        forbidden_commit_paths: "The changes included files outside the task scope.",
        execution_failure: "The worker could not validate its changes.",
      };
      const detail = error.includes("inventory fingerprint drift") ?
        "The available models changed after selection. Check the provider and model for this task." :
        reasons[error] || reasons[(item.recovery || {}).reason] || "Execution stopped without a specific cause. Check the Feature team’s latest update.";
      return { kind: "blocked", label: "Blocked", detail: detail, title: detail };
    }

    const execution = item.execution || {};
    const runtime = String(
      execution.health || execution.phase || item.execution_status ||
      item.runtime_status || item.execution_state || ""
    ).toLowerCase();
    if (runtime === "merge_blocked") {
      const blocker = execution.merge_blocker || {};
      const paths = Array.isArray(blocker.conflict_paths) ? blocker.conflict_paths : [];
      const detail = paths.length ? "Conflicting files: " + paths.join(", ") :
        "Merge refused: " + (blocker.reason || "unknown reason");
      const recovery = item.automatic_delivery
        ? "Resolve the blocker so the controller can retry."
        : "Resolve the blocker, then retry Merge task.";
      return {
        kind: "blocked", label: "Merge blocked", detail: detail,
        title: detail + ". " + recovery,
      };
    }
    if (runtime === "awaiting_merge") {
      if (item.automatic_delivery && execution.task_review?.decision !== "accept") {
        return {kind: "queued", label: "Awaiting review", title: "Validated. Waiting for the Feature Architect."};
      }
      const wait = (item.recovery || {}).delivery_wait;
      if (wait === "feature_checkout_dirty") {
        return {kind: "blocked", label: "Merge paused", detail: "Local edits in " + item.parent + " prevent integration.", title: "Feature checkout has local changes."};
      }
      if (wait === "parent_turn_boundary") {
        return {kind: "queued", label: "Awaiting merge", title: "Validated. The supervisor can merge when the Feature team finishes its current turn."};
      }
      return { kind: "queued", label: "Awaiting merge", title: "Validated task is waiting to merge into its Feature branch." };
    }
    if (
      runtime === "stale" || runtime === "stuck" || runtime === "stalled" ||
      runtime === "unhealthy"
    ) {
      return { kind: "stuck", label: "Heartbeat overdue", title: "The worker has stopped checking in. The supervisor must verify its state before retrying." };
    }
    const revision = ["request_changes", "focused_revision", "replan"].includes(execution.task_review?.decision);
    if (runtime === "queued") {
      return { kind: "queued", label: revision ? "Revision queued" : "Queued",
        title: revision ? "The Feature team requested changes." : "Waiting for an execution slot." };
    }
    if (runtime === "succeeded") {
      return {kind: "healthy", label: "Run complete", title: "The worker succeeded. Waiting for the board to confirm delivery."};
    }
    if (runtime === "idle") {
      return {kind: "idle", label: "Idle", title: "No worker is running. Waiting for dispatch."};
    }
    if (runtime === "running" || runtime === "healthy") {
      if (execution.validation_started_at) {
        const elapsed = taskSpanSeconds(execution.validation_started_at, new Date().toISOString());
        return {kind: "running", label: "Validating", title: "Running repository checks · " + taskDuration(elapsed)};
      }
      const turn = execution.in_flight_turn;
      if (turn && turn.pending_provider_await) {
        return {kind: "queued", label: "Waiting for model", title: "The worker is connected and waiting for a response."};
      }
      if (execution.last_error === "final_validation_required") {
        return {kind: "running", label: "Validation needed", title: "Tests passed. The worker still needs to validate the committed changes."};
      }
      if (turn && revision) {
        return {kind: "running", label: "Revising", title: "Working on Feature feedback."};
      }
      return { kind: "running", label: "Running", title: execution.validation_failures || execution.last_error === "tests_red" ?
        "Worker is revising the task after validation failed." : turn ? "The coding agent is working through the task instructions." : "Worker is active. Waiting for its next progress update." };
    }
    if (runtime === "failed") {
      return { kind: "stuck", label: "Failed", title: "Execution failed and needs attention." };
    }
    if (item.status === "active") {
      return { kind: "idle", label: "No signal", title: "No worker has reported activity for this task." };
    }
    if (item.status === "backlog" || item.status === "ready_to_plan") {
      return {kind: "idle", label: "Idle", detail: "Waiting for dispatch.", title: "No worker has started."};
    }
    return { kind: "idle", label: item.status || "Unknown", title: "No active execution." };
  }

  function appendRecoveryFeedback(row, recovery) {
    if (!recovery || typeof recovery !== "object") return;
    if (recovery.phase !== "terminal" && recovery.reason !== "permission_refused" &&
        recovery.delivery_wait !== "feature_checkout_dirty" && !recovery.terminal_blocker?.retryable) return;
    if (recovery.next_safe_step) {
      const next = document.createElement("div");
      next.className = "task-recovery-next-step";
      next.textContent = recovery.action === "retry" ? "Retry execution is available." :
        recovery.delivery_wait === "feature_checkout_dirty" ? "Ask the Feature team to preserve its edits and finish the turn." :
        recovery.next_safe_step;
      row.appendChild(next);
    }
  }

  function appendRecoveryIncident(row, actions, incident) {
    if (!incident || typeof incident !== "object") return;

    appendRecoveryProgressSummary(
      row,
      actions,
      incident.recovery_progress || {},
      incident
    );
  }

  const RECOVERY_STATE_LABELS = {
    requested_queued: "Queued · not executing",
    acknowledged: "Acknowledged",
    investigating: "Investigating",
    executing: "Executing",
    waiting_blocked: "Waiting / blocked",
    retryable_failed: "Retryable failure",
    exhausted: "Attempts exhausted",
    verification_pending: "Verification pending",
    verified_complete: "Authoritatively verified",
    stale_unavailable: "Stale / unavailable",
  };

  function appendRecoveryProgressSummary(row, actions, progress, incident, info = row) {
    progress = progress && typeof progress === "object" ? progress : {};
    const primary = progress.primary && typeof progress.primary === "object"
      ? progress.primary : (incident ? {
        state: incident.state,
        owner: incident.owner && incident.owner.work_id,
        safe_reason: incident.reason,
        occurred_at: incident.last_attempt && incident.last_attempt.at,
        attempt_number: incident.last_attempt && incident.last_attempt.number,
        next_step: incident.next_step,
        target: incident.target && incident.target.href,
      } : null);
    if (!primary && !incident && !progress.error) return;
    if (!primary && progress.error?.code === "evidence_missing") {
      const pending = document.createElement("div");
      pending.className = "task-recovery-feedback";
      pending.textContent = "No recovery report yet.";
      info.appendChild(pending);
      return;
    }

    const state = incident && typeof incident.state === "string"
      ? incident.state : "investigating";
    const stateLabel = primary
      ? (RECOVERY_STATE_LABELS[primary.state] || "Recovery needs attention")
      : "Recovery evidence pending";
    const warning = document.createElement("section");
    warning.className = "recovery-incident recovery-progress-summary recovery-incident-" + state;
    warning.setAttribute("aria-label", "Current recovery: " + stateLabel);
    row.classList.add("board-row-recovery", "board-row-recovery-" + state);

    const status = document.createElement("h3");
    status.className = "recovery-incident-status";
    status.textContent = "Current recovery · " + stateLabel;
    warning.appendChild(status);
    appendRecoveryProgressEnvelope(warning, progress);
    if (primary) {
      appendRecoveryProgressEntry(warning, primary, true);
    } else {
      const error = progress.error && progress.error.message;
      appendRecoveryIncidentLine(warning, "Evidence", error || "Current evidence is unavailable.");
    }
    info.appendChild(warning);

    const target = incident && incident.target;
    if (actions && target && safeLocalRecoveryHref(target.href)) {
      actions.appendChild(recoveryActionLink(
        target.kind === "review" ? "Open recovery review" : "Open recovery action",
        target.href
      ));
    }
  }

  function appendRecoveryProgressEnvelope(container, progress) {
    const lag = progress.lag && typeof progress.lag === "object" ? progress.lag : {};
    const facts = [];
    if (progress.completeness) facts.push("coverage " + progress.completeness);
    if (progress.work_id) facts.push("work " + progress.work_id);
    if (progress.revision) facts.push("projection " + progress.revision);
    if (progress.observed_at) facts.push("observed " + progress.observed_at);
    if (progress.expires_at) facts.push("expires " + progress.expires_at);
    if (typeof lag.backlog_count === "number") facts.push("delivery lag " + lag.backlog_count);
    if (lag.oldest_pending_at) facts.push("oldest pending " + lag.oldest_pending_at);
    if (!facts.length) return;
    const line = document.createElement("div");
    line.className = "recovery-progress-freshness";
    line.textContent = facts.join(" · ");
    container.appendChild(line);
  }

  function appendRecoveryProgressEntry(container, entry, primary) {
    if (!entry || typeof entry !== "object") return;
    const block = document.createElement("div");
    block.className = "recovery-progress-entry" + (primary ? " recovery-progress-primary" : "");
    const state = RECOVERY_STATE_LABELS[entry.state] || String(entry.state || "Unknown state");
    appendRecoveryIncidentLine(block, primary ? "State" : "Concurrent", state);
    appendRecoveryIncidentLine(block, "Stage", entry.stage);
    appendRecoveryIncidentLine(block, "Owner", entry.owner || "unassigned");
    appendRecoveryIncidentLine(block, "Reason", entry.safe_reason);
    appendRecoveryIncidentLine(block, "Occurred", entry.occurred_at || "time unavailable");
    appendRecoveryIncidentLine(block, "Freshness", entry.freshness || "unavailable");
    appendRecoveryIncidentLine(block, "Attempt", entry.attempt_number == null
      ? "not recorded" : "#" + String(entry.attempt_number));
    appendRecoveryIncidentLine(block, "Prerequisite", entry.prerequisite);
    appendRecoveryIncidentLine(block, "Next safe step", entry.next_step);

    const identity = document.createElement("div");
    identity.className = "recovery-progress-identity";
    identity.textContent = [
      "action " + String(entry.action_id || "unavailable"),
      "generation " + String(entry.generation || "unavailable"),
      "graph " + String(entry.graph_id || "unavailable"),
      "entry " + String(entry.entry_id || "unavailable"),
    ].join(" · ");
    block.appendChild(identity);

    const safeTarget = safeLocalRecoveryHref(entry.verification_ref) ||
      safeLocalRecoveryHref(entry.target);
    if (safeTarget) {
      block.appendChild(recoveryActionLink("Open safe recovery reference", safeTarget));
    }
    if (Array.isArray(entry.milestone_refs) && entry.milestone_refs.length) {
      const milestones = document.createElement("div");
      milestones.className = "recovery-progress-milestones";
      entry.milestone_refs.forEach(function (messageId, index) {
        if (typeof messageId !== "string" || !messageId) return;
        milestones.appendChild(recoveryActionLink(
          "Committed milestone " + String(index + 1),
          "#recovery-milestone-" + encodeURIComponent(messageId)
        ));
      });
      block.appendChild(milestones);
      if (entry.milestone_ref_count > entry.milestone_refs.length) {
        appendRecoveryIncidentLine(
          block,
          "Committed milestones",
          String(entry.milestone_ref_count - entry.milestone_refs.length) + " more in the room summary"
        );
      }
    } else if ((Array.isArray(entry.receipt_refs) && entry.receipt_refs.length) ||
        entry.receipt_ref_count > 0) {
      appendRecoveryIncidentLine(block, "Milestone delivery", "pending");
    }
    container.appendChild(block);
  }

  function safeLocalRecoveryHref(value) {
    if (typeof value !== "string" || !value) return null;
    if (value[0] === "#") return value;
    if (value[0] !== "/" || value.indexOf("//") === 0 || /[\u0000-\u001f]/.test(value)) {
      return null;
    }
    return value;
  }

  function recoveryActionLink(label, href) {
    const safeHref = safeLocalRecoveryHref(href);
    if (!safeHref) {
      const unavailable = document.createElement("span");
      unavailable.textContent = label + " unavailable";
      return unavailable;
    }
    const link = document.createElement("a");
    link.className = "recovery-progress-action";
    link.href = safeHref;
    link.textContent = label;
    if (safeHref[0] !== "#") {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    link.addEventListener("click", function (ev) { ev.stopPropagation(); });
    return link;
  }

  function appendRecoveryIncidentLine(container, label, value) {
    if ((typeof value !== "string" && typeof value !== "number") || value === "") return;
    const line = document.createElement("div");
    line.className = "recovery-incident-detail";
    line.textContent = label + ": " + value;
    container.appendChild(line);
  }

  function readRecoveryIncidentTransitions() {
    try {
      const value = globalThis.sessionStorage && globalThis.sessionStorage.getItem(
        RECOVERY_TOASTS_STORAGE_KEY
      );
      const parsed = value ? JSON.parse(value) : {};
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (_err) {
      return {};
    }
  }

  function saveRecoveryIncidentTransitions() {
    try {
      if (globalThis.sessionStorage) {
        globalThis.sessionStorage.setItem(
          RECOVERY_TOASTS_STORAGE_KEY,
          JSON.stringify(recoveryIncidentTransitions)
        );
      }
    } catch (_err) {
      /* Storage is an enhancement; the row remains canonical without it. */
    }
  }

  function recoveryIncidentKey(item, incident) {
    const target = incident && incident.target;
    const targetId = target && (target.id || target.href);
    return item.id + ":" + String(targetId || "recovery");
  }

  function reconcileRecoveryIncidentToasts(view) {
    if (!view || !el.toastList) return;
    const active = {};
    const items = view.recovery_incidents || ["epics", "features", "tasks"].flatMap(function (tier) {
      return Object.values(view[tier] || {}).flat();
    });
    items.forEach(function (item) {
      const incident = item && item.recovery_incident;
      if (!incident || typeof incident.state !== "string") return;
      const key = recoveryIncidentKey(item, incident);
      active[key] = true;
      if (recoveryIncidentTransitions[key] === incident.state) return;
      recoveryIncidentTransitions[key] = incident.state;
      appendRecoveryIncidentToast(item, incident);
    });
    Object.keys(recoveryIncidentTransitions).forEach(function (key) {
      if (!active[key]) delete recoveryIncidentTransitions[key];
    });
    saveRecoveryIncidentTransitions();
  }

  function appendRecoveryIncidentToast(item, incident) {
    const li = document.createElement("li");
    li.className = "toast-recovery";
    const state = typeof incident.state === "string" ? incident.state : "failed";
    li.textContent = "Recovery " + state + " (" + item.id + "): " +
      (incident.reason || incident.next_step || "Action required.");
    el.toastList.prepend(li);
  }

  // Track a write by logical action, not by the DOM node replaced on each poll.
  const lifecycleActions = new Map();
  const lifecycleActionFailures = new Map();

  function appendLifecycleActionFeedback(row, item) {
    ["/api/activate_epic", "/api/approve_epic_plan"].forEach(function (path) {
      const key = path + ":" + item.id;
      if (path === "/api/activate_epic" ? !OPEN_STATUSES[item.status] : item.plan_approved) {
        lifecycleActionFailures.delete(key);
        return;
      }
      const message = lifecycleActionFailures.get(key);
      if (!message) return;
      const feedback = document.createElement("p");
      feedback.className = "lifecycle-action-feedback status-line error";
      feedback.setAttribute("role", "alert");
      feedback.textContent = message;
      row.appendChild(feedback);
    });
  }

  function reconcileLifecycleActions() {
    lifecycleActions.forEach(function (pending, key) {
      if (!pending.confirmed) return;
      const item = findBoardItem(pending.id);
      if (item && (pending.path === "/api/activate_epic"
        ? !OPEN_STATUSES[item.status] : item.plan_approved)) {
        lifecycleActions.delete(key);
      }
    });
  }

  function lifecycleActionButton(item, path, label, pendingLabel, confirmedLabel, disabledReason) {
    const key = path + ":" + item.id;
    const btn = actionButton(label, async function () {
      if (lifecycleActions.has(key)) return;
      const pending = { id: item.id, path: path, label: pendingLabel, button: btn, confirmed: false };
      lifecycleActions.set(key, pending);
      if (lifecycleActionFailures.delete(key) && lastBoardView) renderBoard(lastBoardView);
      btn.textContent = pendingLabel;
      btn.setAttribute("aria-busy", "true");
      try {
        await dispatch(path, { id: item.id }, {
          timeoutMs: LIFECYCLE_ACTION_DEADLINE_MS,
          onResult: function (body) {
            if (!body.ok) {
              lifecycleActionFailures.set(key, body.message || body.error || "Action refused: " + (body.reason || "unknown reason"));
              return;
            }
            pending.confirmed = true;
            pending.label = confirmedLabel;
            pending.button.textContent = confirmedLabel;
            reconcileLifecycleActions();
          }
        });
      } catch (err) {
        if (!pending.confirmed) lifecycleActionFailures.set(key, err.message || String(err));
        throw err;
      } finally {
        if (!pending.confirmed) lifecycleActions.delete(key);
        // The canonical refresh may have failed or returned before the write was
        // visible. Keep a confirmed action disabled until a later board read.
        if (lifecycleActions.get(key) === pending && pending.confirmed) {
          pending.button.disabled = true;
        } else if (!pending.confirmed) {
          pending.button.textContent = label;
          pending.button.removeAttribute("aria-busy");
          if (lastBoardView) renderBoard(lastBoardView);
        }
      }
    }, disabledReason);
    const pending = lifecycleActions.get(key);
    if (pending) {
      pending.button = btn;
      btn.textContent = pending.label;
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
    }
    return btn;
  }

  function actionButton(label, handler, disabledReason) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = label;
    if (disabledReason) {
      btn.disabled = true;
      btn.title = disabledReason;
    }
    btn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (btn.disabled) return;
      btn.disabled = true;
      const row = typeof btn.closest === "function" ? btn.closest(".board-row") : null;
      lastInvokedBoardAction = {
        element: btn,
        workId: row && row.dataset ? row.dataset.id : null,
        label: label,
      };
      handler()
        .catch(function (err) {
          setStatus(err.message || String(err), true);
        })
        .finally(function () {
          if (btn.isConnected && !disabledReason && btn.getAttribute("aria-busy") !== "true") btn.disabled = false;
          lastInvokedBoardAction = null;
        });
    });
    return btn;
  }


  function branchSyncHelpers() {
    if (!branchSyncRowHelpers && BranchSyncUiApi && BranchSyncUiApi.createBranchSyncRowHelpers) {
      branchSyncRowHelpers = BranchSyncUiApi.createBranchSyncRowHelpers({
        document: document,
        apiPost: apiPost,
        refreshBoard: refreshBoard,
        setStatus: setStatus,
        actionButton: actionButton,
      });
    }
    return branchSyncRowHelpers;
  }

  function mergeFailureMessage(body) {
    if (BranchSyncUiApi && BranchSyncUiApi.actionableStatusMessage) {
      return BranchSyncUiApi.actionableStatusMessage(body, "Merge failed");
    }
    return "Merge failed: " + ((body && body.reason) || "unknown");
  }

  function epicCloseFailureMessage(body) {
    if (BranchSyncUiApi && BranchSyncUiApi.actionableStatusMessage && body.guidance) {
      return BranchSyncUiApi.actionableStatusMessage(body, "Epic close refused");
    }
    return null;
  }
  function actionLink(label, href) {
    const link = document.createElement("a");
    link.className = "board-action-link";
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = label;
    link.addEventListener("click", function (ev) {
      ev.stopPropagation();
    });
    return link;
  }

  async function dispatch(path, payload, options) {
    let failureContext = null;
    try {
      const { body } = await apiPost(path, payload, options && options.timeoutMs);
      if (options && options.onResult) options.onResult(body);
      if (body.dispatch_pending) {
        dispatchBanner = body.message || ("Approval saved; dispatch pending: " + (body.dispatch_error || "retrying"));
        setStatus(dispatchBanner, true);
      } else if (!body.ok) {
        dispatchBanner = body.message || body.error || (body.reason ? "Dispatch failed: " + body.reason : "Dispatch failed");
        setStatus(dispatchBanner, true);
      } else {
        dispatchBanner = "";
        setStatus(options ? (path === "/api/activate_epic" ? "Team activated." : "Plan approved.") : "");
      }
      if (body.preflight || body.dispatch_refusals) failureContext = body;
      return body;
    } catch (err) {
      if (err.body && (err.body.preflight || err.body.dispatch_refusals)) {
        failureContext = err.body;
        setStatus(err.body.message || err.body.error || err.message, true);
      }
      if (options && !err.status) {
        const message = "Action outcome not confirmed; checking the board. It may still complete on the server.";
        setStatus(message, true);
        throw new Error(message);
      }
      throw err;
    } finally {
      if (options) {
        await refreshBoard({ refreshRelated: false });
        refreshRelatedPanels().catch(function () {});
      } else {
        await refreshBoard();
      }
      if (failureContext && payload && payload.id) {
        const item = findBoardItem(payload.id);
        if (item) await changeProviderRecovery(item, failureContext);
      }
    }
  }

  /** Dispatch starts the feature team's first turn (mint tasks); open its room to watch. */
  async function dispatchFeature(id) {
    const before = await apiGet(transcriptPagePath(id)).catch(function () {
      return null;
    });
    const body = await dispatch("/api/dispatch_feature", { id: id });
    if (!body.ok) return body;
    await attach(id, "feature");
    const messages = before && before.graph_id === id && Array.isArray(before.items)
      ? before.items : [];
    if (id === focusGraphId) waitForChatReplies(id, countAgentChatMessages(messages));
    return body;
  }

  async function askBoss(kind, id) {
    const { status, body } = await apiPost("/api/ask_boss_dispatch", { kind: kind, id: id });
    if (status === 202 && body.ok) {
      setStatus("Ask Boss request queued.");
    }
  }

  async function retryTask(id) {
    setStatus("Retrying " + id + " through its original execution path…", false);
    let failureContext = null;
    try {
      const { body } = await apiPost("/api/retry_task", { id: id }, LIFECYCLE_ACTION_DEADLINE_MS);
      if (body.ok) {
        setStatus("Retry started for " + id + ".", false);
      } else {
        const step = body.recovery && body.recovery.next_safe_step;
        setStatus(body.message || body.error || ("Retry was not started: " + (step || body.reason || "not retryable")), true);
      }
      if (body.preflight || body.dispatch_refusals) failureContext = body;
      return body;
    } catch (err) {
      const step = err.body && err.body.recovery && err.body.recovery.next_safe_step;
      if (err.body && (err.body.preflight || err.body.dispatch_refusals)) failureContext = err.body;
      setStatus((err.body && (err.body.message || err.body.error)) || "Retry failed: " + (step || err.message || String(err)), true);
      throw err;
    } finally {
      await refreshBoard();
      if (failureContext) {
        const item = findBoardItem(id);
        if (item) await changeProviderRecovery(item, failureContext);
      }
    }
  }

  async function mergeTask(id, row) {
    const helpers = branchSyncHelpers();
    try {
      const { body } = await apiPost("/api/merge_task_branch", { id: id });
      if (body.ok) {
        dispatchBanner = "";
        if (helpers && row) helpers.clearRecovery(row);
        setStatus(
          "Merged " + id + " (" + (body.branch || "") + ") @ " + (body.merge_sha || ""),
          false
        );
        await refreshBoard();
      } else {
        if (helpers && row) helpers.showRecovery(row, body);
        setStatus(mergeFailureMessage(body), true);
      }
    } catch (err) {
      const failureBody = err.body || { reason: err.message || "merge failed" };
      if (helpers && row) helpers.showRecovery(row, failureBody);
      setStatus(mergeFailureMessage(failureBody), true);
    }
  }

  async function confirmEpicComplete(epicId, receipt) {
    function setCloseStatus(message, isError) {
      el.epicCloseStatus.textContent = message;
      el.epicCloseStatus.classList.toggle("error", !!isError);
    }
    setCloseStatus("Closing " + epicId + "…", false);
    try {
      let body = receipt || (await apiPost(
        "/api/confirm_epic_complete",
        { id: epicId, background: true },
        EPIC_CLOSE_DEADLINE_MS
      )).body;
      if (body.running) {
        if (watchingClose === body.job) return;
        watchingClose = body.job;
        const started = Date.now();
        try {
          while (body.running) {
            const elapsed = Math.floor((Date.now() - started) / 1000);
            setCloseStatus("Closing " + epicId + " · Checking delivery and review evidence · " + elapsed + "s elapsed", false);
            if (streamedClose === watchingClose) {
              await new Promise(function (resolve) {
                const timer = setTimeout(resolve, 1500);
                wakeClose = function () { clearTimeout(timer); resolve(); };
              });
              wakeClose = null;
              if (streamedClose === watchingClose) continue;
            } else if (!boardEvents || boardEvents.readyState !== 1) {
              await new Promise(function (resolve) { setTimeout(resolve, 1500); });
            }
            try {
              body = await apiGet("/api/local-changes?close=" + encodeURIComponent(watchingClose));
              if (body.running && !streamedClose) await new Promise(resolve => setTimeout(resolve, 1500));
            } catch (error) {
              if (error.status !== 503) throw error;
              await new Promise(resolve => setTimeout(resolve, 1500));
            }
          }
        } finally {
          watchingClose = null;
        }
      }
      if (body.ok) {
        dispatchBanner = "";
        setCloseStatus("Closed " + epicId + ".", false);
      } else {
        const blockers = (body.blocker_ids || []).join(", ");
        if (body.reason === "close_busy") {
          setCloseStatus("Already closing " + body.busy_epic + ". Try again when it finishes.", true);
        } else if (body.reason === "close_status_expired") {
          setCloseStatus("The server lost this close receipt. Check the refreshed Epic review before retrying.", true);
        } else if (body.reason === "open_human_comments") {
          setCloseStatus(
            "Epic close refused: resolve open human comments " + blockers +
              " in " + (body.plan_url || ("/plan/" + epicId + "#plan-comments")),
            true
          );
        } else if (body.reason === "child_features_incomplete") {
          setCloseStatus("Epic close refused: child features incomplete: " + blockers, true);
        } else if (body.reason === "child_repair_verification_pending") {
          setCloseStatus("Epic close refused: independent child repair verification pending: " + blockers, true);
        } else if (body.reason === "no_child_features") {
          setCloseStatus("Epic close refused: this epic has no child features.", true);
        } else if (body.reason === "pending_feature_review") {
          setCloseStatus("Epic close refused: a child feature review is still pending.", true);
        } else if (body.blocker && body.blocker.message) {
          const next = body.blocker.next_prerequisite || body.blocker.prerequisite;
          setCloseStatus(epicId + " · " + body.blocker.message + (next ? " Next step · " + String(next).replaceAll("_", " ") : ""), true);
        } else if (body.reason === "pending_epic_review") {
          setCloseStatus("Epic implementation review is pending: " + (body.review_url || "open the review and retry after merge"), false);
        } else if (body.reason === "pending_close_review") {
          setCloseStatus("Epic closeout review is ready: " + (body.review_url || "open the review and retry after merge"), false);
        } else {
          const syncMsg = epicCloseFailureMessage(body);
          setCloseStatus(
            syncMsg || ("Unable to close " + epicId + " · " + String(body.reason || "not ready").replaceAll("_", " ")),
            true
          );
        }
      }
      // The response may have persisted a pending or blocked close stage even
      // when completion was refused. Always redraw from canonical server state.
      await refreshBoard();
    } catch (err) {
      setCloseStatus("Close outcome unconfirmed for " + epicId + ". Checking the board for updates.", true);
      await refreshBoard({refreshRelated: false});
    }
  }

  function renderBossView(summary) {
    if (!el.bossSummary || !summary) return;
    const parts = [
      "slots free: " + summary.slots_free,
      "dispatchable features: " + (summary.dispatchable_features || []).length,
      "dispatchable tasks: " + (summary.dispatchable_tasks || []).length,
      "failed: " + ((summary.failed_tasks || []).join(", ") || "none"),
    ];
    el.bossSummary.textContent = parts.join(" · ");
  }

  async function refreshBossView() {
    if (el.bossPane && !el.bossPane.open) return;
    try {
      const summary = await apiGet("/api/boss_view", 90000);
      renderBossView(summary);
    } catch (_e) {
      /* optional panel */
    }
  }

  function countAgentChatMessages(messages) {
    return (messages || []).filter(function (msg) {
      return AGENT_CHAT_AUTHORS[msg.author];
    }).length;
  }

  let lastChatSnapshot = "";
  let lastChatSnapshotGraphId = null;
  let transcriptEpoch = 0;
  let transcriptState = null;

  function chatSnapshot(messages) {
    if (!Array.isArray(messages)) return "";
    return messages
      .map(function (msg) {
        return (
          String(msg.id || "") +
          "\t" +
          String(msg.author || "") +
          "\t" +
          String(msg.body || "") +
          "\t" +
          String(msg.occurred_at || "") +
          "\t" +
          String(msg.provenance || "")
        );
      })
      .join("\n");
  }

  function transcriptAuthorLabel(msg) {
    if (msg.kind === "recovery_milestone") return "System · Recovery";
    if (msg.author === "human") return "Human";
    const labels = {
      epic_manager: "Epic manager",
      epic_architect: "Epic architect",
      feature_lead: "Feature lead",
      feature_architect: "Feature architect",
      boss: "Boss",
    };
    return labels[msg.author] || String(msg.author || "Unknown author").replaceAll("_", " ");
  }

  function appendTranscriptMetadata(container, msg) {
    const metadata = document.createElement("div");
    metadata.className = "transcript-message-metadata";
    const occurred = msg.occurred_at || "Occurrence time unavailable";
    const appended = msg.appended_at || msg.ts || "append time unavailable";
    metadata.textContent = occurred + " · appended " + appended +
      (msg.provenance ? " · " + String(msg.provenance).replaceAll("_", " ") : "");
    container.appendChild(metadata);
    const safeReference = safeLocalRecoveryHref(msg.source_reference) ||
      safeLocalRecoveryHref(msg.target);
    if (safeReference) {
      container.appendChild(recoveryActionLink("Open local source", safeReference));
    }
  }

  async function loadTranscriptDetail(msg, body, button, graphId, incarnation, epoch) {
    let cursor = msg.detail_cursor;
    let completeBody = "";
    button.disabled = true;
    button.textContent = "Loading complete message…";
    try {
      while (cursor) {
        const path = "/api/transcript/v1/" + encodeURIComponent(graphId) +
          "/items/" + encodeURIComponent(msg.id) + "/detail?cursor=" +
          encodeURIComponent(cursor);
        const detail = await apiGet(path);
        if (epoch !== transcriptEpoch || graphId !== focusGraphId ||
            detail.graph_id !== graphId || detail.message_id !== msg.id ||
            detail.incarnation !== incarnation) return;
        completeBody += String(detail.chunk || "");
        cursor = detail.next_cursor;
        if (!detail.complete && !cursor) throw new Error("Incomplete detail has no continuation.");
      }
      if (epoch !== transcriptEpoch || graphId !== focusGraphId) return;
      body.textContent = completeBody;
      button.remove();
    } catch (err) {
      if (epoch !== transcriptEpoch || graphId !== focusGraphId) return;
      const code = err && err.body && err.body.error && err.body.error.code;
      if (err.status === 409 && code === "cursor_restart") {
        setTranscriptStatus("History changed while detail was loading; restarted current history.", true);
        await loadChat({ userInitiated: false });
        return;
      }
      button.disabled = false;
      button.textContent = "Retry complete message";
      setTranscriptStatus(
        code === "invalid_request" ? "Detail cursor does not belong to this message or graph."
          : "Complete message is pending; the bounded preview remains available.",
        true
      );
    }
  }

  function renderChatMessages(messages, options) {
    if (!el.chatMessages) return;
    if (!Array.isArray(messages)) return;
    const snap = chatSnapshot(messages);
    if (snap === lastChatSnapshot && focusGraphId === lastChatSnapshotGraphId) return;
    const active = document.activeElement;
    const focusedMessage = lastChatSnapshotGraphId === focusGraphId &&
      el.chatMessages.contains(active) && active.closest("[data-message-id]")?.dataset.messageId;
    const focusedDetail = focusedMessage && active.classList.contains("transcript-detail");
    const previousHeight = el.chatMessages.scrollHeight;
    const previousTop = el.chatMessages.scrollTop;
    const wasAtBottom = previousTop + el.chatMessages.clientHeight >= previousHeight - 8;
    lastChatSnapshot = snap;
    lastChatSnapshotGraphId = focusGraphId;
    const detailGraphId = transcriptState && transcriptState.graphId;
    const detailIncarnation = transcriptState && transcriptState.incarnation;
    el.chatMessages.innerHTML = "";
    messages.forEach(function (msg) {
      const div = document.createElement("div");
      div.className = "chat-message";
      div.tabIndex = 0;
      if (typeof msg.id === "string" && msg.id && msg.kind === "recovery_milestone") {
        div.id = "recovery-milestone-" + encodeURIComponent(msg.id);
      }
      if (typeof msg.id === "string") div.dataset.messageId = msg.id;
      if (msg.kind === "recovery_milestone") {
        div.classList.add("chat-message-recovery");
      } else if (msg.author && msg.author !== "human") {
        div.classList.add("chat-message-agent");
      }
      const author = document.createElement("div");
      author.className = "author";
      author.textContent = transcriptAuthorLabel(msg);
      const body = document.createElement("div");
      body.className = "chat-body";
      body.textContent = String(msg.body || "");
      div.appendChild(author);
      div.appendChild(body);
      appendTranscriptMetadata(div, msg);
      if (msg.detail_truncated && msg.detail_cursor) {
        const detail = document.createElement("button");
        detail.type = "button";
        detail.className = "transcript-detail";
        detail.textContent = "Open complete message";
        detail.addEventListener("click", function () {
          loadTranscriptDetail(
            msg, body, detail, detailGraphId,
            detailIncarnation, transcriptEpoch
          );
        });
        div.appendChild(detail);
      }
      if (DependencyStatusUi && DependencyStatusUi.appendHistoricalObservation) {
        DependencyStatusUi.appendHistoricalObservation(document, div, msg);
      }
      el.chatMessages.appendChild(div);
    });
    if (focusedMessage) {
      const replacement = Array.from(el.chatMessages.querySelectorAll("[data-message-id]")).find(
        node => node.dataset.messageId === focusedMessage
      );
      if (replacement) {
        (focusedDetail && replacement.querySelector(".transcript-detail") || replacement).focus({ preventScroll: true });
      }
    }
    if (options && options.prepended) {
      el.chatMessages.scrollTop = previousTop + (el.chatMessages.scrollHeight - previousHeight);
    } else if ((options && options.latest) || (wasAtBottom && !focusedMessage)) {
      el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
    } else {
      el.chatMessages.scrollTop = previousTop;
    }
  }

  function setTranscriptStatus(message, isError) {
    if (!el.transcriptState) return;
    el.transcriptState.textContent = message || "";
    el.transcriptState.classList.toggle("error", !!isError);
  }

  function updateTranscriptControls() {
    if (el.transcriptLoadOlder) {
      el.transcriptLoadOlder.hidden = !(transcriptState && transcriptState.olderCursor);
      el.transcriptLoadOlder.disabled = false;
    }
    if (!transcriptState) return;
    const coverage = transcriptState.completeness === "complete"
      ? "History is complete for the published projection."
      : "History import is incomplete; only published messages are shown.";
    const empty = transcriptState.messages.length ? "" : "No published messages yet. ";
    setTranscriptStatus(empty + coverage + " Incarnation " + transcriptState.incarnation + ".", false);
  }

  function transcriptPagePath(graphId, direction, cursor) {
    let path = "/api/transcript/v1/" + encodeURIComponent(graphId) + "?limit=50";
    if (cursor) path += "&direction=" + direction + "&cursor=" + encodeURIComponent(cursor);
    return path;
  }

  function acceptTranscriptPage(page, graphId, incarnation) {
    return page && page.graph_id === graphId &&
      (!incarnation || page.incarnation === incarnation) && graphId === focusGraphId;
  }

  async function loadTranscriptLatest(graphId, options) {
    const epoch = ++transcriptEpoch;
    transcriptState = null;
    lastChatSnapshot = "";
    lastChatSnapshotGraphId = graphId;
    if (el.chatMessages) el.chatMessages.innerHTML = "";
    if (el.transcriptLoadOlder) el.transcriptLoadOlder.hidden = true;
    setTranscriptStatus("Loading published history…", false);
    try {
      const page = await apiGet(transcriptPagePath(graphId));
      if (epoch !== transcriptEpoch || !acceptTranscriptPage(page, graphId)) return [];
      transcriptState = {
        graphId: graphId,
        incarnation: page.incarnation,
        highWaterMark: page.high_water_mark,
        completeness: page.completeness,
        messages: Array.isArray(page.items) ? page.items.slice() : [],
        olderCursor: page.older_cursor,
        afterCursor: page.after_cursor,
      };
      renderChatMessages(transcriptState.messages, { latest: true });
      updateTranscriptControls();
      if (!options || options.userInitiated !== false) clearChatPollDiagnostic();
      return transcriptState.messages;
    } catch (err) {
      if (epoch !== transcriptEpoch || graphId !== focusGraphId) return [];
      const code = err && err.body && err.body.error && err.body.error.code;
      setTranscriptStatus(
        code === "history_pending" ? "Historical transcript is pending publication."
          : "Historical transcript is unavailable.",
        true
      );
      reportChatLoadFailure(err, options || { userInitiated: true });
      return [];
    }
  }

  async function loadOlderTranscript() {
    const state = transcriptState;
    if (!state || !state.olderCursor) return;
    const epoch = transcriptEpoch;
    if (el.transcriptLoadOlder) el.transcriptLoadOlder.disabled = true;
    try {
      const page = await apiGet(transcriptPagePath(state.graphId, "older", state.olderCursor));
      if (epoch !== transcriptEpoch || state !== transcriptState ||
          !acceptTranscriptPage(page, state.graphId, state.incarnation)) return;
      const known = new Set(state.messages.map(function (msg) { return msg.id; }));
      const older = (page.items || []).filter(function (msg) { return !known.has(msg.id); });
      state.messages = older.concat(state.messages);
      state.olderCursor = page.older_cursor;
      state.completeness = page.completeness;
      renderChatMessages(state.messages, { prepended: true });
      updateTranscriptControls();
    } catch (err) {
      if (epoch !== transcriptEpoch || state !== transcriptState) return;
      const code = err && err.body && err.body.error && err.body.error.code;
      if (err.status === 409 && code === "cursor_restart") {
        await loadTranscriptLatest(state.graphId, { userInitiated: false });
      } else {
        setTranscriptStatus(
          code === "invalid_request" ? "Older-history cursor was refused."
            : "Older history is pending; current messages were retained.",
          true
        );
        if (el.transcriptLoadOlder) el.transcriptLoadOlder.disabled = false;
      }
    }
  }

  function renderCurrentDependencySummary(view) {
    if (!DependencyStatusUi || !el.dependencyCurrentSummary) return;
    const item = DependencyStatusUi.findRoomItem(view, focusGraphId);
    DependencyStatusUi.renderCurrentSummary(
      document,
      el.dependencyCurrentSummary,
      item && item.dependency_status
    );
  }

  let recoveryProgressEpoch = 0;
  let currentRecoveryProgress = null;

  function recoveryProgressPath(graphId, cursor) {
    let path = "/api/recovery/progress?work_id=" + encodeURIComponent(graphId) + "&limit=100";
    if (cursor) path += "&cursor=" + encodeURIComponent(cursor);
    return path;
  }

  function renderCurrentRecoveryProgress(progress) {
    if (!el.recoveryCurrentSummary) return;
    el.recoveryCurrentSummary.innerHTML = "";
    const heading = document.createElement("h3");
    heading.textContent = "Current recovery progress";
    el.recoveryCurrentSummary.appendChild(heading);
    const feature = Object.values(lastBoardView?.features || {}).flat().find(item => item.id === focusGraphId);
    if (feature && featureRepairLabel(feature)) {
      appendRecoveryIncidentLine(el.recoveryCurrentSummary, "Feature repair", featureRepairLabel(feature));
      if (feature.repair_blocker?.detail) {
        appendRecoveryIncidentLine(el.recoveryCurrentSummary, "Next step", feature.repair_blocker.detail);
      }
    }
    appendRecoveryProgressEnvelope(el.recoveryCurrentSummary, progress);
    if (progress.error) {
      appendRecoveryIncidentLine(
        el.recoveryCurrentSummary,
        "Evidence pending",
        progress.error.message || progress.error.code || "Current evidence is unavailable."
      );
      return;
    }
    (progress.items || []).forEach(function (entry, index) {
      appendRecoveryProgressEntry(el.recoveryCurrentSummary, entry, index === 0);
    });
    if (!progress.items || !progress.items.length) {
      appendRecoveryIncidentLine(el.recoveryCurrentSummary, "State", "No published recovery entries.");
    }
    const identity = document.createElement("div");
    identity.className = "recovery-progress-identity";
    identity.textContent = "work " + String(progress.work_id || "unavailable") +
      " · projection " + String(progress.revision || "pending");
    el.recoveryCurrentSummary.appendChild(identity);
    if (progress.next_cursor) {
      const continuation = document.createElement("button");
      continuation.type = "button";
      continuation.className = "recovery-progress-continuation";
      continuation.textContent = "Load more current incidents";
      continuation.addEventListener("click", function () {
        continuation.disabled = true;
        loadCurrentRecoveryProgress(progress.work_id, progress.next_cursor, progress.revision)
          .catch(function () { /* the panel reports typed failures */ });
      });
      el.recoveryCurrentSummary.appendChild(continuation);
    }
  }

  async function loadCurrentRecoveryProgress(graphId, cursor, expectedRevision, options) {
    if (!el.recoveryCurrentSummary || !graphId) return null;
    const isContinuation = !!cursor;
    const epoch = isContinuation ? recoveryProgressEpoch : ++recoveryProgressEpoch;
    if (!isContinuation && !(options && options.background)) {
      currentRecoveryProgress = null;
      el.recoveryCurrentSummary.textContent = "Loading current recovery progress…";
    }
    try {
      const progress = await apiGet(recoveryProgressPath(graphId, cursor));
      if (epoch !== recoveryProgressEpoch || graphId !== focusGraphId ||
          progress.work_id !== graphId) return null;
      if (isContinuation && (!currentRecoveryProgress ||
          currentRecoveryProgress.revision !== expectedRevision ||
          progress.revision !== expectedRevision)) {
        return loadCurrentRecoveryProgress(graphId);
      }
      if (isContinuation) {
        const known = {};
        currentRecoveryProgress.items.forEach(function (entry) { known[entry.entry_id] = true; });
        (progress.items || []).forEach(function (entry) {
          if (!known[entry.entry_id]) currentRecoveryProgress.items.push(entry);
        });
        currentRecoveryProgress.next_cursor = progress.next_cursor;
        currentRecoveryProgress.observed_at = progress.observed_at;
        currentRecoveryProgress.expires_at = progress.expires_at;
        currentRecoveryProgress.lag = progress.lag;
      } else {
        currentRecoveryProgress = progress;
      }
      renderCurrentRecoveryProgress(currentRecoveryProgress);
      return currentRecoveryProgress;
    } catch (err) {
      if (epoch !== recoveryProgressEpoch || graphId !== focusGraphId) return null;
      const code = err && err.body && err.body.error && err.body.error.code;
      if (isContinuation && err.status === 409 && code === "revision_changed") {
        return loadCurrentRecoveryProgress(graphId);
      }
      renderCurrentRecoveryProgress({
        work_id: graphId,
        error: {
          code: code || "evidence_unavailable",
          message: err && err.body && err.body.error && err.body.error.message ||
            err.message || "Current recovery progress is unavailable.",
        },
        items: [],
      });
      return null;
    }
  }

  async function loadChat(options) {
    const graphId = focusGraphId;
    return loadTranscriptLatest(graphId, options);
  }

  let chatPollInFlight = false;
  let recoveryProgressPollInFlight = null;
  let recoveryProgressPollGraphId = null;

  function pollCurrentRecoveryProgress(graphId) {
    if (!el.recoveryCurrentSummary || !graphId) return Promise.resolve(null);
    if (recoveryProgressPollInFlight && recoveryProgressPollGraphId === graphId) {
      return recoveryProgressPollInFlight;
    }
    recoveryProgressPollGraphId = graphId;
    const pending = loadCurrentRecoveryProgress(
      graphId, null, null, { background: true }
    );
    const request = Promise.resolve(pending).finally(function () {
      if (recoveryProgressPollInFlight === request) {
        recoveryProgressPollInFlight = null;
        recoveryProgressPollGraphId = null;
      }
    });
    recoveryProgressPollInFlight = request;
    return request;
  }

  /** Background refresh; never updates chat status on failure. */
  async function pollChatSidecar() {
    if (!focusGraphId) return;
    const graphId = focusGraphId;
    const progressPoll = pollCurrentRecoveryProgress(graphId);
    if (chatPollInFlight) {
      await progressPoll;
      return;
    }
    chatPollInFlight = true;
    const state = transcriptState;
    try {
      if (!state || state.graphId !== graphId || !state.afterCursor) {
        await loadTranscriptLatest(graphId, { userInitiated: false });
        return;
      }
      const epoch = transcriptEpoch;
      const page = await apiGet(transcriptPagePath(graphId, "after", state.afterCursor));
      if (epoch !== transcriptEpoch || state !== transcriptState ||
          !acceptTranscriptPage(page, graphId, state.incarnation)) return;
      const known = new Set(state.messages.map(function (msg) { return msg.id; }));
      (page.items || []).forEach(function (msg) {
        if (!known.has(msg.id)) {
          state.messages.push(msg);
          known.add(msg.id);
        }
      });
      state.afterCursor = page.after_cursor;
      state.highWaterMark = page.high_water_mark;
      state.completeness = page.completeness;
      renderChatMessages(state.messages);
      updateTranscriptControls();
      clearChatPollDiagnostic();
    } catch (err) {
      const code = err && err.body && err.body.error && err.body.error.code;
      if (state === transcriptState && graphId === focusGraphId &&
          err.status === 409 && code === "cursor_restart") {
        await loadTranscriptLatest(graphId, { userInitiated: false });
      } else if (state === transcriptState && graphId === focusGraphId) {
        reportChatLoadFailure(err, { userInitiated: false });
      }
    } finally {
      chatPollInFlight = false;
      await progressPoll;
    }
  }

  async function waitForChatReplies(graphId, baselineAgentCount) {
    const deadline = Date.now() + 120000;
    const team = graphId.indexOf("feat_") === 0 ? "Feature" : "Epic";
    setStatus(team + " team is thinking…", false);
    while (Date.now() < deadline) {
      await new Promise(function (resolve) {
        setTimeout(resolve, 1500);
      });
      if (graphId !== focusGraphId) return;
      try {
        await pollChatSidecar();
        const messages = transcriptState && transcriptState.graphId === graphId
          ? transcriptState.messages : [];
        if (countAgentChatMessages(messages) > baselineAgentCount) {
          setStatus("");
          return;
        }
      } catch (_e) {
        /* keep polling */
      }
    }
    setStatus("No team reply yet — check Providers and CURSOR_API_KEY.", true);
  }

  if (el.transcriptLoadOlder) {
    el.transcriptLoadOlder.addEventListener("click", function () {
      loadOlderTranscript();
    });
  }

  async function attach(graphId, kind) {
    try {
      if (attachedGraphId && attachedGraphId !== graphId) {
        await apiPost("/api/detach", { graph_id: attachedGraphId }, LIFECYCLE_ACTION_DEADLINE_MS);
        attachedGraphId = null;
      }
      await apiPost("/api/attach", { graph_id: graphId }, LIFECYCLE_ACTION_DEADLINE_MS);
    } catch (err) {
      setStatus(err.message || String(err), true);
      throw err;
    }
    attachedGraphId = graphId;
    focusGraphId = graphId;
    if (kind === "feature" && boardFocus && BoardFocusApi) {
      const featureItem = BoardFocusApi.findFeatureItem(lastBoardView, graphId);
      if (featureItem) {
        boardFocus = BoardFocusApi.applyFeatureSelection(boardFocus, featureItem);
      }
      await loadBoardView();
    }
    updateFocusUi(kind);
    await loadChat();
    setStatus("Attached to " + graphId + ". You can compose chat.");
  }

  async function detach() {
    if (!attachedGraphId) return;
    await apiPost("/api/detach", { graph_id: attachedGraphId }, LIFECYCLE_ACTION_DEADLINE_MS);
    attachedGraphId = null;
    focusGraphId = defaultEpicId;
    updateFocusUi("epic");
    await loadChat();
    setStatus("Detached — Epic War Room.");
  }

  function updateFocusUi(kind, deferReads) {
    el.chatGraphId.textContent = focusGraphId;
    const attached = attachedGraphId === focusGraphId;
    el.chatBody.disabled = !attached;
    el.chatSend.disabled = !attached;
    el.chatBody.placeholder = attached
      ? "Message…"
      : "Attach to this graph to compose…";

    if (kind === "feature" && attachedGraphId) {
      el.featurePlaceholder.hidden = false;
      el.epicChat.querySelector("h2").textContent = "Feature context";
    } else {
      el.featurePlaceholder.hidden = true;
      el.epicChat.querySelector("h2").textContent = "Epic War Room chat";
    }

    el.attachmentLabel.textContent =
      attachedGraphId && kind === "feature"
        ? "Attached: " + attachedGraphId
        : "Epic War Room";
    el.btnDetach.hidden = !attachedGraphId;
    renderCurrentDependencySummary(lastBoardView);
    renderFeatureRoomReview(lastBoardView);
    if (deferReads) return;
    loadCurrentRecoveryProgress(focusGraphId).catch(function () {
      /* The persistent current-progress panel reports typed failures. */
    });
    loadRoomSettings(focusGraphId).catch(function (err) {
      setRoomSettingsStatus(err.message || "Failed to load room settings", true);
    });
  }

  let boardPointerDown = false;
  let boardPointerReleaseTimer = null;
  let deferredBoardView = null;

  function reportBoardLoaded(view) {
    boardRetryAt = 0;
    const status = document.getElementById?.("board-load-status");
    const retry = document.getElementById?.("btn-retry-board");
    if (!status) return;
    const recovered = status.classList.contains("load-deadline");
    const empty = ["epics", "features", "tasks"].every(function (tier) {
      return ["1_backlog", "2_active", "3_completed"].every(function (column) {
        return !(view[tier]?.[column] || []).length;
      });
    });
    status.classList.remove("load-deadline");
    const message = empty ? "No work on the board yet." : recovered ? "Board refreshed." : "";
    if (status.textContent !== message) status.textContent = message;
    if (document.activeElement === retry || document.activeElement === status) {
      document.getElementById("board-heading")?.focus({ preventScroll: true });
    }
    retry.hidden = true;
    retry.disabled = false;
  }

  function renderLoadedBoard(view) {
    if (boardPointerDown) {
      deferredBoardView = view;
      return;
    }
    deferredBoardView = null;
    renderBoard(view);
  }

  function pressBoardPointer() {
    if (boardPointerReleaseTimer !== null) clearTimeout(boardPointerReleaseTimer);
    boardPointerReleaseTimer = null;
    boardPointerDown = true;
  }

  function releaseBoardPointer() {
    if (!boardPointerDown || boardPointerReleaseTimer !== null) return;
    // A click is dispatched after pointerup. Let it reach its original button.
    boardPointerReleaseTimer = setTimeout(function () {
      boardPointerReleaseTimer = null;
      boardPointerDown = false;
      if (deferredBoardView) renderLoadedBoard(deferredBoardView);
    }, 0);
  }

  let openReviewMembership = null;
  let boardRefreshInFlight = null;
  let boardRefreshScope = null;
  let relatedRefreshInFlight = null;

  function boardScopeQuery() {
    let query = "&view=focused";
    if (boardFocus && boardFocus.selected_epic_id) query += "&epic=" + encodeURIComponent(boardFocus.selected_epic_id);
    if (boardFocus && boardFocus.selected_feature_id) query += "&feature=" + encodeURIComponent(boardFocus.selected_feature_id);
    if (attachedGraphId && attachedGraphId.startsWith("feat_")) query += "&room_feature=" + encodeURIComponent(attachedGraphId);
    return query;
  }

  function adoptInitialRoom(view) {
    if (lastBoardView) return;
    const active = (view.epics && view.epics["2_active"]) || [];
    if (active.length && !active.some(function (item) { return item.id === defaultEpicId; })) {
      defaultEpicId = active[0].id;
      if (!attachedGraphId) focusGraphId = defaultEpicId;
      amendmentEpicId = defaultEpicId;
    }
    updateFocusUi("epic");
  }

  /** Share idle reads, but fetch again after an action if an older read is pending. */
  function loadBoardView(forceFresh) {
    const scope = boardScopeQuery();
    if (boardRefreshInFlight) {
      if (forceFresh || boardRefreshScope !== scope) {
        return boardRefreshInFlight.catch(function () {}).then(function () {
          return loadBoardView(forceFresh);
        });
      }
      return boardRefreshInFlight;
    }
    // Cancellation state controls destructive-action availability; load it
    // alongside the board rather than adding a second serial network round trip.
    boardRefreshScope = scope;
    const readSequence = ++boardReadSequence;
    let boardRendered = false;
    boardRefreshInFlight = Promise.all([
      apiGet("/api/board?_=" + Date.now() + scope, BOARD_LOAD_DEADLINE_MS).then(function (view) {
        if (scope !== boardScopeQuery()) return view;
        if (view.local_revision) localRevision = view.local_revision;
        boardReads.set(view, readSequence);
        adoptInitialRoom(view);
        renderLoadedBoard(view);
        boardRendered = true;
        const membership = Object.values(view.features || {}).flat()
          .filter(function (row) { return row.review && row.review.state === "awaiting_review"; })
          .map(function (row) { return [row.id, row.review.url]; })
          .concat(Object.values(view.epics || {}).flat()
            .filter(function (row) {
              return row.implementation_review && row.implementation_review.forge_state === "open";
            })
            .map(function (row) { return [row.id, row.implementation_review.review_url]; }))
          .sort();
        const signature = JSON.stringify(membership);
        if (el.openReviewsPane && el.openReviewsPane.open && openReviewMembership !== null && signature !== openReviewMembership) {
          refreshOpenReviews({ userInitiated: false });
        }
        openReviewMembership = signature;
        reportBoardLoaded(view);
        return view;
      }),
      refreshPendingBriefCancels(!!forceFresh).then(function () {
        if (boardRendered && lastBoardView && scope === boardScopeQuery()) renderLoadedBoard(lastBoardView);
      }),
    ]).then(function (results) { return results[0]; })
      .finally(function () {
        boardRefreshInFlight = null;
      });
    return boardRefreshInFlight;
  }

  function refreshRelatedPanels() {
    if (relatedRefreshInFlight) return relatedRefreshInFlight;
    relatedRefreshInFlight = Promise.all([refreshFlightReport(), refreshBossView()])
      .finally(function () {
        relatedRefreshInFlight = null;
      });
    return relatedRefreshInFlight;
  }

  async function refreshBoard(options) {
    const refreshRelated = !options || options.refreshRelated !== false;
    const forceFresh = !options || options.forceFresh !== false;
    try {
      await loadBoardView(forceFresh);
      if (refreshRelated) {
        refreshRelatedPanels().catch(function () {});
      }
      return true;
    } catch (err) {
      reportBoardLoadFailure(err);
      return false;
    }
  }

  /** Keep lifecycle controls current even when no toast is emitted or a toast is replayed. */
  function pollBoard() {
    return refreshBoard({ refreshRelated: false, forceFresh: false });
  }

  let watchingClose = null;
  let boardRetryAt = 0;
  let localRevision = null;
  let boardEvents = null;
  let pendingRevision = null;
  let applyingRevision = false;
  let streamedClose = null;
  let wakeClose = null;

  async function applyBoardChanges() {
    if (applyingRevision) return;
    applyingRevision = true;
    try {
      while (pendingRevision && !watchingClose && !document.hidden) {
        if (boardRefreshInFlight) await boardRefreshInFlight.catch(function () {});
        if (watchingClose || document.hidden) break;
        const revision = pendingRevision;
        pendingRevision = null;
        // The scheduled retry reads the latest revision, including hints
        // received while the previous projection is still busy.
        if (boardRetryAt > Date.now()) break;
        if (revision !== localRevision && !await pollBoard()) {
          scheduleBoardPoll(3000);
          break;
        }
      }
    } finally {
      applyingRevision = false;
    }
  }

  function checkLocalChanges() {
    if (document.hidden || boardEvents || typeof EventSource === "undefined") return;
    const stream = new EventSource("/api/board-events");
    boardEvents = stream;
    stream.onopen = function () {
      if (stream === boardEvents && !document.hidden && lastBoardView && !boardFocus?.selected_feature_id) {
        scheduleBoardPoll(BOARD_POLL_MAX_MS);
      }
    };
    stream.onmessage = function (event) {
      if (stream !== boardEvents || document.hidden) return;
      const hint = JSON.parse(event.data);
      streamedClose = hint.close && hint.close.job;
      if (wakeClose && watchingClose !== streamedClose) wakeClose();
      if (hint.close && !watchingClose) confirmEpicComplete(hint.close.epic_id, hint.close);
      pendingRevision = hint.revision;
      applyBoardChanges();
    };
    stream.onerror = function () {
      if (stream !== boardEvents) return;
      streamedClose = null;
      if (wakeClose) wakeClose();
      // EventSource reconnects on transport loss. A refused stream is closed.
      if (stream.readyState === EventSource.CLOSED) boardEvents = null;
      scheduleBoardPoll(BOARD_POLL_BASE_MS);
    };
  }

  const BOARD_POLL_BASE_MS = 10000;
  const BOARD_POLL_MAX_MS = 60000;
  let boardPollDelayMs = BOARD_POLL_BASE_MS;
  let boardPollTimer = null;

  function scheduleBoardPoll(delayMs) {
    // Bootstrap and the polling loop also schedule after refreshBoard settles.
    if (boardRetryAt && delayMs > 0) delayMs = Math.max(0, boardRetryAt - Date.now());
    if (boardPollTimer !== null) clearTimeout(boardPollTimer);
    boardPollTimer = setTimeout(async function () {
      boardPollTimer = null;
      boardRetryAt = 0;
      if (document.hidden) return;
      checkLocalChanges();
      const loaded = watchingClose ? true : await pollBoard();
      // The stream carries local writes. Reconcile external changes less often,
      // except when the selected Task lens needs fresh heartbeat ages.
      const streaming = boardEvents?.readyState === 1 && !boardFocus?.selected_feature_id;
      boardPollDelayMs = loaded
        ? (streaming ? BOARD_POLL_MAX_MS : BOARD_POLL_BASE_MS)
        : Math.min(BOARD_POLL_MAX_MS, boardPollDelayMs * 2);
      scheduleBoardPoll(boardPollDelayMs);
    }, delayMs);
  }

  function handleVisibilityChange() {
    if (document.hidden) {
      if (boardEvents) boardEvents.close();
      boardEvents = null;
      pendingRevision = null;
      streamedClose = null;
      supervisorHealthPollToken += 1;
      if (supervisorHealthFreshnessTimer !== null) clearTimeout(supervisorHealthFreshnessTimer);
      supervisorHealthFreshnessTimer = null;
      updateSupervisorBanner(unavailableSupervisorHealth("tab_hidden"));
      if (boardPollTimer !== null) clearTimeout(boardPollTimer);
      boardPollTimer = null;
      return;
    }
    boardPollDelayMs = BOARD_POLL_BASE_MS;
    scheduleBoardPoll(0);
    checkLocalChanges();
    updateSupervisorBanner(unavailableSupervisorHealth("awaiting_health_refresh"));
    pollSupervisorHealth();
  }

  function epicIdForFlightLens() {
    if (boardFocus && boardFocus.selected_epic_id) {
      return boardFocus.selected_epic_id;
    }
    return defaultEpicId;
  }

  function showFlightMessage(message) {
    el.flightBody.innerHTML = "";
    const note = document.createElement("p");
    note.className = "flight-empty";
    note.textContent = message;
    el.flightBody.appendChild(note);
  }

  function renderFlightReport(data, epicId) {
    if (!el.flightPanel || !el.flightBody) return;
    const features = (data.features || []).filter(function (feat) {
      const parentFeat = lastBoardView
        ? BoardFocusApi && BoardFocusApi.findFeatureItem(lastBoardView, feat.work_id)
        : null;
      if (parentFeat && parentFeat.parent === epicId) return true;
      if (!lastBoardView) return true;
      const allFeats = (lastBoardView.features && lastBoardView.features["2_active"]) || [];
      const match = allFeats.find(function (item) {
        return item.id === feat.work_id && item.parent === epicId;
      });
      return !!match;
    });
    const overlaps = (data.overlaps || []).filter(function (row) {
      return (row.work_ids || []).some(function (id) {
        return id === epicId || features.some(function (f) {
          return f.work_id === id;
        });
      });
    });
    if (!features.length && !overlaps.length) {
      el.flightPanel.hidden = false;
      showFlightMessage("Nothing in flight.");
      return;
    }
    el.flightPanel.hidden = false;
    el.flightBody.innerHTML = "";
    features.forEach(function (feat) {
      const block = document.createElement("div");
      block.className = "flight-feature-block";
      const title = document.createElement("div");
      title.className = "flight-feature-title";
      title.textContent = feat.work_id + " (" + feat.branch + ")";
      block.appendChild(title);
      const paths = (data.changed_paths && data.changed_paths[feat.work_id]) || [];
      const pathList = document.createElement("ul");
      pathList.className = "flight-path-list";
      if (!paths.length) {
        const li = document.createElement("li");
        li.textContent = "(no path changes yet)";
        pathList.appendChild(li);
      } else {
        paths.forEach(function (p) {
          const li = document.createElement("li");
          li.textContent = p;
          pathList.appendChild(li);
        });
      }
      block.appendChild(pathList);
      el.flightBody.appendChild(block);
    });
    if (overlaps.length) {
      const hint = document.createElement("div");
      hint.className = "flight-overlap-hint";
      hint.textContent = "Overlapping paths:";
      el.flightBody.appendChild(hint);
      overlaps.forEach(function (row) {
        const line = document.createElement("div");
        line.className = "flight-overlap-row";
        line.textContent =
          (row.work_ids || []).join(" vs ") + ": " + (row.paths || []).join(", ");
        el.flightBody.appendChild(line);
      });
    }
  }

  async function refreshFlightReport() {
    if (!el.flightPanel || !el.flightBody) return;
    const epicId = epicIdForFlightLens();
    const showEpicHome =
      !attachedGraphId || attachedGraphId === defaultEpicId || attachedGraphId === epicId;
    if (!showEpicHome && attachedGraphId && attachedGraphId.indexOf("feat_") === 0) {
      el.flightPanel.hidden = true;
      return;
    }
    try {
      const data = await apiGet("/api/flight");
      renderFlightReport(data, epicId);
    } catch (err) {
      const timedOut = err && (err.name === "TimeoutError" || err.name === "AbortError");
      const msg = timedOut ? "Timed out after 10s" : (err && err.message) || "Load failed";
      el.flightPanel.hidden = false;
      showFlightMessage(msg);
    }
  }

  function setAmendmentStatus(msg, isError) {
    if (!el.amendmentPaneStatus) return;
    el.amendmentPaneStatus.textContent = msg || "";
    el.amendmentPaneStatus.classList.toggle("error", !!isError);
  }

  function renderDiffSplit(text) {
    if (!el.diffBefore || !el.diffAfter) return;
    const beforeLines = [];
    const afterLines = [];
    String(text || "")
      .split("\n")
      .forEach(function (line) {
        if (line.startsWith("+++") || line.startsWith("---") || line.startsWith("@@")) {
          beforeLines.push(line);
          afterLines.push(line);
          return;
        }
        if (line.startsWith("-")) {
          beforeLines.push(line);
          return;
        }
        if (line.startsWith("+")) {
          afterLines.push(line);
          return;
        }
        beforeLines.push(line);
        afterLines.push(line);
      });
    el.diffBefore.innerHTML = beforeLines.map(formatDiffLine).join("\n");
    el.diffAfter.innerHTML = afterLines.map(formatDiffLine).join("\n");
  }

  function formatDiffLine(line) {
    if (line.startsWith("-")) {
      return '<span class="line-remove">' + escapeHtml(line) + "</span>";
    }
    if (line.startsWith("+")) {
      return '<span class="line-add">' + escapeHtml(line) + "</span>";
    }
    return escapeHtml(line);
  }

  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function findAmendment(amdId) {
    return amendments.find(function (row) {
      return row.amd_id === amdId;
    });
  }

  function findAmendmentByDiffPath(diffPath) {
    if (!diffPath) return null;
    return amendments.find(function (row) {
      return row.diff_path === diffPath;
    });
  }

  function hideAmendmentSubforms() {
    if (el.rejectForm) el.rejectForm.hidden = true;
    if (el.reviseForm) el.reviseForm.hidden = true;
  }

  function updateAmendmentActionState(record) {
    const revisePending = record && record.state === "revise_pending";
    if (el.amendmentReviseNotice) {
      el.amendmentReviseNotice.hidden = !revisePending;
    }
    if (el.amendmentActions) {
      el.amendmentActions.hidden = !record || revisePending;
    }
    hideAmendmentSubforms();
  }

  async function selectAmendment(amdId) {
    selectedAmdId = amdId;
    const record = findAmendment(amdId);
    if (!record || !el.amendmentDetail) return;

    Array.from(el.amendmentList.querySelectorAll("li")).forEach(function (node) {
      node.classList.toggle("selected", node.dataset.amdId === amdId);
    });

    el.amendmentDetail.hidden = false;
    el.amendmentMeta.textContent =
      record.amd_id +
      " · " +
      record.feature_id +
      " · section " +
      JSON.stringify(record.section) +
      " · " +
      record.state +
      " — " +
      (record.rationale_summary || "");

    updateAmendmentActionState(record);

    try {
      const resp = await fetch("/api/amendments/" + encodeURIComponent(amdId) + "/diff", {
        signal: deadlineSignal(),
      });
      const text = await resp.text();
      if (!resp.ok) {
        throw new Error(typeof text === "string" ? text : "diff load failed");
      }
      renderDiffSplit(text);
      setAmendmentStatus("");
    } catch (err) {
      const timedOut = err && (err.name === "TimeoutError" || err.name === "AbortError");
      renderDiffSplit("");
      setAmendmentStatus(
        timedOut ? "Timed out after 10s" : err.message || "Could not load diff",
        true
      );
    }
  }

  function renderAmendmentList() {
    if (!el.amendmentList) return;
    el.amendmentList.innerHTML = "";
    if (!amendments.length) {
      setAmendmentStatus("No pending amendments for " + amendmentEpicId + ".");
      if (el.amendmentDetail) el.amendmentDetail.hidden = true;
      selectedAmdId = null;
      return;
    }
    setAmendmentStatus(amendments.length + " pending for " + amendmentEpicId + ".");
    amendments.forEach(function (row) {
      const li = document.createElement("li");
      li.dataset.amdId = row.amd_id;
      li.dataset.diffPath = row.diff_path;
      const idSpan = document.createElement("span");
      idSpan.className = "amd-id";
      idSpan.textContent = row.amd_id;
      li.appendChild(idSpan);
      li.appendChild(
        document.createTextNode(
          " " + row.feature_id + " · " + row.section + " (" + row.state + ")"
        )
      );
      li.addEventListener("click", function () {
        selectAmendment(row.amd_id).catch(function (err) {
          setAmendmentStatus(err.message, true);
        });
      });
      el.amendmentList.appendChild(li);
    });

    let focusId = selectedAmdId;
    if (pendingToastFocus) {
      const byPath = findAmendmentByDiffPath(pendingToastFocus.diff_path);
      if (byPath) {
        focusId = byPath.amd_id;
      }
      pendingToastFocus = null;
    }
    if (focusId && findAmendment(focusId)) {
      selectAmendment(focusId).catch(function (err) {
        setAmendmentStatus(err.message, true);
      });
    } else if (amendments.length === 1) {
      selectAmendment(amendments[0].amd_id).catch(function (err) {
        setAmendmentStatus(err.message, true);
      });
    }
  }

  async function refreshAmendments(focus) {
    if (focus) {
      pendingToastFocus = focus;
      if (focus.epic_id) {
        amendmentEpicId = focus.epic_id;
      }
    }
    try {
      amendments = await apiGet(
        "/api/amendments?epic_id=" + encodeURIComponent(amendmentEpicId)
      );
      if (!Array.isArray(amendments)) {
        amendments = [];
      }
      renderAmendmentList();
    } catch (err) {
      setAmendmentStatus(err.message || "Amendment list failed", true);
    }
  }

  function focusAmendmentPane(focus) {
    if (el.amendmentPane) {
      el.amendmentPane.open = true;
      el.amendmentPane.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
    refreshAmendments(focus);
  }

  async function resolveAmendment(decision, extra) {
    if (!selectedAmdId) return;
    const payload = Object.assign({ decision: decision }, extra || {});
    const { body } = await apiPost(
      "/api/amendments/" + encodeURIComponent(selectedAmdId) + "/resolve",
      payload
    );
    hideAmendmentSubforms();
    if (body.epic_rev) {
      setAmendmentStatus("Accepted — epic_rev " + body.epic_rev);
    } else if (decision === "reject") {
      setAmendmentStatus("Rejected.");
    } else {
      setAmendmentStatus("Counter-proposal sent — awaiting Feature ack.");
    }
    await refreshAmendments();
    await refreshBoard();
  }

  let toastPollInFlight = false;
  let toastHistoryLoaded = false;

  async function pollToasts() {
    if (toastPollInFlight) return;
    toastPollInFlight = true;
    try {
      const data = await apiGet("/api/toasts?after=" + toastOffset + (toastHistoryLoaded ? "" : "&recent=1"));
      if (typeof data.offset === "number" && data.offset > toastOffset) {
        toastOffset = data.offset;
      }
      const replayingHistory = !toastHistoryLoaded;
      toastHistoryLoaded = true;
      const newToasts = data.toasts || [];
      newToasts.forEach(function (toast) {
        const li = document.createElement("li");
        const kind = toast.kind || "event";
        const bodyText = toast.body || "";
        if (kind === "amendment") {
          li.className = "toast-amendment";
        }
        let label = kind + (bodyText ? ": " + bodyText : "");
        if (kind === "orphan" && toast.orphan_id) {
          label = kind + " (" + toast.orphan_id + "): " + bodyText;
        }
        if (kind === "epic_ready_to_close" && toast.epic_id) {
          label = kind + " (" + toast.epic_id + "): " + bodyText;
        }
        if (kind === "flight_overlap" && toast.work_ids && toast.work_ids.length) {
          label =
            kind +
            " (" +
            toast.work_ids.join(" vs ") +
            "): " +
            (toast.paths ? toast.paths.join(", ") : bodyText);
        }
        li.appendChild(document.createTextNode(label));
        if (toast.link) {
          li.appendChild(document.createTextNode(" "));
          const link = document.createElement("a");
          link.href = toast.link;
          link.textContent = toast.link;
          li.appendChild(link);
        }
        if (kind === "amendment") {
          li.addEventListener("click", function () {
            focusAmendmentPane({
              epic_id: toast.epic_id || defaultEpicId,
              diff_path: toast.diff_path,
            });
          });
          if (!replayingHistory) {
            focusAmendmentPane({
              epic_id: toast.epic_id || defaultEpicId,
              diff_path: toast.diff_path,
            });
          }
        }
        el.toastList.prepend(li);
      });
      if (newToasts.length > 0 && !replayingHistory) {
        await refreshBoard();
      }
      while (el.toastList.children.length > 200) el.toastList.lastElementChild.remove();
    } catch (_e) {
      /* ignore transient toast poll errors */
    } finally {
      toastPollInFlight = false;
    }
  }

  async function submitChatCompose() {
    if (!el.chatBody) return;
    const body = el.chatBody.value.trim();
    if (!body || !attachedGraphId) return;
    const graphId = attachedGraphId;
    const draft = body;
    const messages = transcriptState && transcriptState.graphId === graphId
      ? transcriptState.messages : [];
    const baseline = countAgentChatMessages(messages);
    el.chatBody.value = "";
    try {
      await apiPost("/api/chat/" + encodeURIComponent(graphId), { body: draft }, LIFECYCLE_ACTION_DEADLINE_MS);
    } catch (err) {
      if (graphId === attachedGraphId && !el.chatBody.value.trim()) el.chatBody.value = draft;
      setStatus(err.message || "Send failed", true);
      return;
    }
    if (graphId === focusGraphId) {
      pollChatSidecar();
      waitForChatReplies(graphId, baseline);
    }
  }

  if (el.chatCompose) {
    el.chatCompose.addEventListener("submit", function (ev) {
      ev.preventDefault();
      submitChatCompose();
    });
  }
  if (el.chatBody) {
    el.chatBody.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" || ev.shiftKey) return;
      if (ev.isComposing) return;
      ev.preventDefault();
      if (el.chatCompose && typeof el.chatCompose.requestSubmit === "function") {
        el.chatCompose.requestSubmit();
      } else {
        submitChatCompose();
      }
    });
  }

  el.btnDetach.addEventListener("click", function () {
    detach().catch(function (err) {
      setStatus(err.message, true);
    });
  });

  if (el.btnAccept) {
    el.btnAccept.addEventListener("click", function () {
      resolveAmendment("accept").catch(function (err) {
        setAmendmentStatus(err.message, true);
      });
    });
  }
  if (el.btnReject) {
    el.btnReject.addEventListener("click", function () {
      hideAmendmentSubforms();
      if (el.rejectForm) el.rejectForm.hidden = false;
    });
  }
  if (el.btnRevise) {
    el.btnRevise.addEventListener("click", function () {
      hideAmendmentSubforms();
      if (el.reviseForm) el.reviseForm.hidden = false;
    });
  }
  if (el.rejectForm) {
    el.rejectForm.addEventListener("submit", function (ev) {
      ev.preventDefault();
      const note = el.rejectNote ? el.rejectNote.value.trim() : "";
      resolveAmendment("reject", note ? { note: note } : {})
        .catch(function (err) {
          setAmendmentStatus(err.message, true);
        });
    });
    const cancelReject = el.rejectForm.querySelector(".btn-cancel-reject");
    if (cancelReject) {
      cancelReject.addEventListener("click", function () {
        hideAmendmentSubforms();
      });
    }
  }
  if (el.reviseForm) {
    el.reviseForm.addEventListener("submit", function (ev) {
      ev.preventDefault();
      const revised = el.reviseText ? el.reviseText.value.trim() : "";
      if (!revised) {
        setAmendmentStatus("Revised text is required.", true);
        return;
      }
      const note = el.reviseNote ? el.reviseNote.value.trim() : "";
      const payload = { revised_text: revised };
      if (note) payload.note = note;
      resolveAmendment("revise", payload).catch(function (err) {
        setAmendmentStatus(err.message, true);
      });
    });
    const cancelRevise = el.reviseForm.querySelector(".btn-cancel-revise");
    if (cancelRevise) {
      cancelRevise.addEventListener("click", function () {
        hideAmendmentSubforms();
      });
    }
  }

  const OpenReviewsPaneApi = globalThis.OpenReviewsPane;
  const openReviewsPane =
    OpenReviewsPaneApi && OpenReviewsPaneApi.createOpenReviewsPane
      ? OpenReviewsPaneApi.createOpenReviewsPane({
          elements: {
            openReviewsStatus: el.openReviewsStatus,
            openReviewsList: el.openReviewsList,
            btnRefreshOpenReviews: el.btnRefreshOpenReviews,
          },
          apiGet: function (path) { return apiGet(path, 90000); },
          apiPost: function (path, payload) {
            return apiPost(path, payload, LIFECYCLE_ACTION_DEADLINE_MS);
          },
        })
      : null;

  function setOpenReviewsStatus(msg, isError) {
    if (openReviewsPane) {
      openReviewsPane.setOpenReviewsStatus(msg, isError);
    }
  }

  function refreshOpenReviews(options) {
    if (el.openReviewsPane && !el.openReviewsPane.open && options && options.userInitiated === false) {
      return Promise.resolve();
    }
    if (openReviewsPane) {
      return openReviewsPane.refreshOpenReviews(options);
    }
  }

  function setProvidersStatus(msg, isError) {
    if (!el.providersPaneStatus) return;
    el.providersPaneStatus.textContent = msg || "";
    el.providersPaneStatus.classList.toggle("error", !!isError);
  }

  function authSourceLabel(source) {
    if (source === "env") return "Environment variable";
    if (source === "user-store") return "User store (~/.cascade/credentials)";
    if (source === "cli-session") return "CLI login session";
    return "Not configured";
  }

  function signedInLabel(provider) {
    if (!provider.installed) return "N/A (not installed)";
    if (!provider.authenticated) return "Not signed in";
    if (provider.auth_source === "cli-session") return "Signed in (CLI session)";
    if (provider.auth_source === "env") return "Signed in (environment)";
    if (provider.auth_source === "user-store") return "Signed in (saved token)";
    return "Signed in";
  }

  function renderProviderCard(provider) {
    const card = document.createElement("article");
    card.className = "provider-card";
    card.dataset.providerId = provider.id;

    const title = document.createElement("h3");
    title.className = "provider-id";
    title.textContent = provider.id;
    card.appendChild(title);

    const meta = document.createElement("dl");
    meta.className = "provider-meta";

    function addRow(label, value) {
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      dd.textContent = value;
      meta.appendChild(dt);
      meta.appendChild(dd);
    }

    addRow("Installed", provider.installed ? "Yes" : "No");
    addRow("Signed in", signedInLabel(provider));
    addRow("Auth source", authSourceLabel(provider.auth_source));
    card.appendChild(meta);

    if (!provider.installed) {
      const missing = document.createElement("p");
      missing.className = "provider-cli-missing";
      missing.textContent =
        "This provider is not installed on this machine.";
      card.appendChild(missing);
      return card;
    }

    if (provider.auth_source === "cli-session") {
      const cliNote = document.createElement("p");
      cliNote.className = "provider-cli-session";
      cliNote.textContent =
        "Already signed in via CLI login on this machine. No pasted token required.";
      card.appendChild(cliNote);
      return card;
    }

    const form = document.createElement("form");
    form.className = "provider-token-form";
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      const input = form.querySelector('input[type="password"]');
      const token = input ? input.value.trim() : "";
      if (!token) {
        setProvidersStatus("Token must not be blank", true);
        return;
      }
      apiPost("/api/providers/" + encodeURIComponent(provider.id) + "/token", { token: token })
        .then(function () {
          if (input) input.value = "";
          setProvidersStatus("Token saved for " + provider.id, false);
          return refreshProviders();
        })
        .catch(function (err) {
          setProvidersStatus(err.message || "Save failed", true);
        });
    });

    const label = document.createElement("label");
    label.className = "provider-token-label";
    label.textContent = "API token";
    const input = document.createElement("input");
    input.type = "password";
    input.autocomplete = "off";
    input.placeholder = "Paste token (never echoed by GET)";
    label.appendChild(input);
    form.appendChild(label);

    const actions = document.createElement("div");
    actions.className = "provider-actions";
    const saveBtn = document.createElement("button");
    saveBtn.type = "submit";
    saveBtn.textContent = "Save";
    actions.appendChild(saveBtn);

    const forgetBtn = document.createElement("button");
    forgetBtn.type = "button";
    forgetBtn.className = "btn-provider-forget";
    forgetBtn.textContent = "Forget";
    forgetBtn.addEventListener("click", function () {
      apiPost("/api/providers/" + encodeURIComponent(provider.id) + "/forget", {})
        .then(function () {
          if (input) input.value = "";
          setProvidersStatus("Forgot saved token for " + provider.id, false);
          return refreshProviders();
        })
        .catch(function (err) {
          setProvidersStatus(err.message || "Forget failed", true);
        });
    });
    actions.appendChild(forgetBtn);
    form.appendChild(actions);
    card.appendChild(form);
    return card;
  }

  function renderProviders(data) {
    if (!el.providersList) return;
    el.providersList.innerHTML = "";
    const defaultNote = document.createElement("p");
    defaultNote.className = "providers-default";
    defaultNote.textContent = "Workspace default provider: " + (data.default || "cursor");
    el.providersList.appendChild(defaultNote);
    (data.providers || []).forEach(function (provider) {
      el.providersList.appendChild(renderProviderCard(provider));
    });
  }

  async function refreshProviders() {
    if (!el.providersList || (el.providersPane && !el.providersPane.open)) return;
    try {
      const data = await apiGet("/api/providers");
      renderProviders(data);
      setProvidersStatus("", false);
    } catch (err) {
      setProvidersStatus(err.message || "Failed to load providers", true);
    }
  }

  if (el.btnCreateBrief) el.btnCreateBrief.addEventListener("click", openBriefDialog);
  if (el.btnBriefReload) el.btnBriefReload.addEventListener("click", function () { if (briefEditTarget && briefEditTarget.epic_id) openBriefEdit({ id: briefEditTarget.epic_id }); });
  if (el.btnBriefInventoryRetry) {
    el.btnBriefInventoryRetry.addEventListener("click", function () {
      retryBriefInventory().catch(function (err) {
        el.briefStatus.textContent = err.message || "Could not refresh model inventory";
        el.briefStatus.classList.add("error");
        setBriefInventoryRetryVisible(true);
      });
    });
  }
  if (el.btnCloseBrief) el.btnCloseBrief.addEventListener("click", function () { el.briefDialog.close(); });
  if (el.btnCancelBrief) el.btnCancelBrief.addEventListener("click", function () { el.briefDialog.close(); });
  if (el.briefForm) el.briefForm.addEventListener("submit", submitBrief);
  if (el.btnCloseProviderRecovery) el.btnCloseProviderRecovery.addEventListener("click", closeProviderRecoveryDialog);
  if (el.btnCancelProviderRecovery) el.btnCancelProviderRecovery.addEventListener("click", closeProviderRecoveryDialog);
  if (el.providerRecoveryDialog) el.providerRecoveryDialog.addEventListener("cancel", function (ev) {
    if (providerRecoverySubmitInFlight) {
      ev.preventDefault();
      return;
    }
    providerRecoveryLoadToken += 1;
  });
  if (el.providerRecoveryDialog) el.providerRecoveryDialog.addEventListener("close", restoreProviderRecoveryFocus);
  if (el.btnProviderRecoveryInventoryRetry) el.btnProviderRecoveryInventoryRetry.addEventListener("click", retryProviderRecoveryInventory);
  if (el.providerRecoveryForm) el.providerRecoveryForm.addEventListener("submit", submitProviderRecovery);
  if (el.btnPullMain) el.btnPullMain.addEventListener("click", pullMain);
  if (el.roomStackedPrEnabled) {
    el.roomStackedPrEnabled.addEventListener("change", function () {
      saveRoomSettings(el.roomStackedPrEnabled.checked).catch(function (err) {
        setRoomSettingsStatus(err.message || "Failed to save room settings", true);
      });
    });
  }
  if (el.btnRefreshOpenReviews) {
    el.btnRefreshOpenReviews.addEventListener("click", function () {
      refreshOpenReviews({ userInitiated: true }).catch(function (err) {
        setOpenReviewsStatus(err.message || "Refresh failed", true);
      });
    });
  }
  if (el.btnRunHealthAudit && AuditStatusUi) {
    AuditStatusUi.bindRunControl({
      button: el.btnRunHealthAudit,
      status: el.auditRunStatus,
      request: function () { return apiPost("/api/health/audit"); },
      refresh: function () { return pollAuditStatus({ force: true }); },
    });
  }

  // Do not replace the pressed board button between pointerdown and click.
  el.board.addEventListener("pointerdown", function (event) {
    if (event.target.closest("button")) pressBoardPointer();
  });
  window.addEventListener("pointerup", releaseBoardPointer);
  window.addEventListener("pointercancel", releaseBoardPointer);
  window.addEventListener("blur", releaseBoardPointer);

  const retryBoardButton = document.getElementById("btn-retry-board");
  if (retryBoardButton) retryBoardButton.addEventListener("click", async function () {
    const status = document.getElementById("board-load-status");
    status.textContent = "Retrying board…";
    status.tabIndex = -1;
    status.focus({ preventScroll: true });
    retryBoardButton.disabled = true;
    const loaded = await refreshBoard({ refreshRelated: false, forceFresh: false });
    if (!loaded && document.activeElement === status) retryBoardButton.focus({ preventScroll: true });
  });

  async function bootstrapWarRoom() {
    wireCompletedCollapseControls();
    updateFocusUi("epic", true);
    // The health indicator is useful even if the board is still loading.
    pollSupervisorHealth();
    pollAuditStatus();

    if (el.amendmentPane) el.amendmentPane.addEventListener("toggle", function () {
      if (el.amendmentPane.open && !pendingToastFocus) refreshAmendments();
    });
    if (el.auditPane) el.auditPane.addEventListener("toggle", function () {
      if (el.auditPane.open) pollAuditStatus();
    });
    if (el.bossPane) el.bossPane.addEventListener("toggle", function () {
      if (el.bossPane.open) refreshBossView();
    });
    if (el.providersPane) el.providersPane.addEventListener("toggle", function () {
      if (el.providersPane.open) refreshProviders();
    });
    if (el.openReviewsPane) el.openReviewsPane.addEventListener("toggle", function () {
      if (el.openReviewsPane.open) refreshOpenReviews();
    });

    // Load the board first. It supplies the lens used by flight and avoids a
    // burst of duplicate board/flight/boss requests during startup.
    await refreshBoard({ refreshRelated: false });
    // Optional panels must not hold up polling and room interaction. The board
    // has established the focus lens, so these can now refresh independently.
    Promise.allSettled([
      refreshRelatedPanels(),
      (lastBoardView ? loadChat({ userInitiated: true }) : Promise.resolve()).catch(function (err) {
        reportChatLoadFailure(err, { userInitiated: true });
      }),
      pollToasts(),
    ]);


    document.addEventListener("visibilitychange", handleVisibilityChange);
    if (!document.hidden) scheduleBoardPoll(boardPollDelayMs);
    checkLocalChanges();
    setInterval(function () {
      if (document.hidden) return;
      document.querySelectorAll("time.review-clock").forEach(updateReviewClock);
      pollSupervisorHealth();
    }, 3000);
    setInterval(function () {
      if (!document.hidden) pollAuditStatus();
    }, 5000);
    setInterval(function () {
      if (!document.hidden) pollToasts();
    }, 2000);
    setInterval(function () {
      if (!document.hidden && lastBoardView) pollChatSidecar();
    }, 3000);
  }

  bootstrapWarRoom().catch(reportLoadFailure);
})();
