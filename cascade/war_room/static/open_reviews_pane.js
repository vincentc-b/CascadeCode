(function (root, factory) {
  const api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.OpenReviewsPane = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  function actionLink(label, href) {
    const link = document.createElement("a");
    link.className = "board-action-link";
    link.href = href;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = label;
    if (typeof link.addEventListener === "function") {
      link.addEventListener("click", function (ev) {
        ev.stopPropagation();
      });
    }
    return link;
  }

  function reviewStateLabel(state) {
    if (state === "awaiting_review") return "Awaiting review";
    if (state === "preparing_review") return "Preparing review";
    return state || "Unknown";
  }

  function evidenceSummary(review) {
    const evidence = review.evidence || {};
    const ci = evidence.ci || {};
    const feedback = evidence.feedback || {};
    return "CI: " + (evidence.health_state || "unknown") +
      " · policy: " + (ci.policy_status || "unknown") +
      " · feedback: " + (feedback.approval_state || feedback.status || "unknown") +
      " · freshness: " + (evidence.freshness || "unknown");
  }

  function periodicSummary(review) {
    const check = review.periodic_check || {};
    const policy = check.policy || {};
    const restoration = check.restoration || {};
    const lines = [
      "Check: " + (check.check_id || "open_review.delivery") + " · " + (check.outcome || "unavailable") +
        " · " + (check.reason || "periodic evidence missing"),
      "Owner: " + (check.owner_tier || "unknown") + " / " + (check.owner_id || "unknown") +
        " · Scope: " + (check.scope || "unavailable"),
      "Observed: " + (check.observed_at || "unavailable") + " · Freshness: " + (check.freshness || "unknown") +
        " · Fresh until: " + (check.fresh_until || "unavailable") + " · Next observation estimate: " +
        (check.next_check_at || "unavailable") + " · Configured cadence: " +
        (check.cadence_seconds == null ? "unavailable" : check.cadence_seconds + "s") +
        " · Schedule at observation: " + (check.schedule_enabled === true ? "enabled" : check.schedule_enabled === false ? "disabled" : "unknown"),
      "Policy: forge " + (policy.forge_policy || "unknown") + " · project " + (policy.project_policy || "unknown") +
        " · config " + (policy.project_config_identity || "unknown") +
        " · mandatory: " + ((policy.required || []).join(", ") || (policy.available ? "none" : "unknown")) +
        (policy.required_omitted ? " (+" + policy.required_omitted + " omitted)" : "") +
        " · project: " + ((policy.project_required || []).join(", ") || "none recorded") +
        (policy.project_required_omitted ? " (+" + policy.project_required_omitted + " omitted)" : "") +
        " · forge: " + ((policy.forge_required || []).join(", ") || "none recorded") +
        (policy.forge_required_omitted ? " (+" + policy.forge_required_omitted + " omitted)" : "") +
        (policy.reason ? " · " + policy.reason : ""),
      "Evidence: " + (check.evidence_ref || "unavailable") + " · Generation: " + (check.material_generation || "unknown"),
      "Independent check restoration: " + (restoration.state || "not observed") +
        (restoration.reason ? " · " + restoration.reason : "") + " · Not delivery acceptance",
      "Check prerequisite: " + (check.next_prerequisite || "none recorded"),
    ];
    if (check.scope === "owned_delivery") {
      const observation = globalThis.OperatorDecisionUi?.observationLines(check);
      lines.splice(3, 1, ...(observation || ["Classification: " + (check.classification || "unavailable")]));
      const diagnostic = check.diagnostic || {};
      lines.push("Observed checkout: " + (diagnostic.branch || "unknown") +
        " · Head: " + (diagnostic.head || "unknown") +
        " · Queue cursor: " + (diagnostic.cursor ?? "unavailable"));
      const request = check.request || {};
      lines.push("Owner request: " + (request.action_id || "none recorded") +
        " · Generation: " + (request.generation || "unknown") +
        " · Repair generation: " + (request.repair_generation || "unknown") +
        " · State: " + (request.state || "not observed"));
    }
    return lines;
  }

  function safeEvidenceLink(value) {
    try {
      const url = new URL(value);
      return url.protocol === "https:" && !url.username && !url.password && !url.search && !url.hash;
    } catch (_) { return false; }
  }

  function appendPeriodicCheck(container, review) {
    periodicSummary(review).forEach(function (value) {
      const line = document.createElement("p");
      line.className = "open-review-periodic-check";
      line.textContent = value;
      container.appendChild(line);
    });
    const check = review.periodic_check || {};
    (check.checks || []).slice(0, 20).forEach(function (run) {
      const line = document.createElement("p");
      line.textContent = run.name + " · " + run.status + " · " +
        JSON.stringify(run.identity || {}) + " · run " + JSON.stringify(run.generation) +
        " · binding " + (run.binding || "unknown") + " · source " + (run.source_head || "unknown");
      if (safeEvidenceLink(run.details_url)) line.appendChild(actionLink("Run evidence", run.details_url));
      container.appendChild(line);
    });
    if (check.checks_omitted) {
      const line = document.createElement("p");
      line.textContent = check.checks_omitted + " check results omitted";
      container.appendChild(line);
    }
  }

  function deliverySummary(review) {
    const delivery = review.post_merge_delivery || {};
    const prospective = delivery.prospective_validation || {};
    const accepted = delivery.accepted_merge || {};
    const mergeCi = delivery.merge_ci || {};
    const sync = delivery.trunk_sync || {};
    const board = delivery.physical_board || {};
    const closure = delivery.verified_closure || {};
    return "Prospective: " + (prospective.state || "unavailable") +
      " · Accepted: " + (accepted.merge_sha || accepted.state || "pending") +
      (mergeCi.state === "not_applicable" ? " · Integration checks on the Epic PR" :
        " · Merge CI: " + (mergeCi.state || "unavailable")) +
      " · Trunk: " + (sync.state || "unavailable") +
      " · Board: " + (board.state || "unavailable") +
      " · Closure: " + (closure.state || "pending");
  }

  function actionResultLabel(result) {
    if (!result) return "";
    if (result.outcome === "queued") return "Repair queued";
    if (result.outcome === "already_requested") return "Continuation already requested";
    const state = result.verified ? "Verified" :
      result.executing ? "Executing" :
      result.admitted ? "Admitted" :
      result.refused ? "Refused" :
      result.waiting ? "Waiting" : "Requested";
    const next = result.next_prerequisite || result.next_action || result.blocker;
    return state + (next ? " · Next: " + next : "");
  }

  function recoveryObligation(review) {
    const repair = review.repair || {};
    const evidence = review.evidence || {};
    const check = review.periodic_check || {};
    const restoration = check.restoration || {};
    const recovery = review.recovery || {};
    const owner = review.delivery?.accountable_owner || review.accountable_feature_id ||
      review.accountable_epic_id || check.owner_id || "unknown";
    const pending = restoration.state === "pending" || restoration.state === "stale";
    let next = recovery.operation || review.next_prerequisite || check.next_prerequisite || "unknown";
    if (pending && !repair.owner_stage) next = restoration.reason || "verify_original_mandatory_checks";
    if (check.outcome === "unavailable" && check.next_prerequisite) next = check.next_prerequisite;
    if (review.next_prerequisite === "refresh_review_observation") next = review.next_prerequisite;
    const stage = repair.blocker?.label || repair.owner_stage || (repair.phase === "verified" && !repair.verified ?
      "verification_unavailable" : repair.phase || review.delivery_status);
    const operations = {
      owner_review_resolution: "The team will resolve the issue in its checkout",
      answer_open_operator_decision: "Answer the open decision to resume this repair",
      await_candidate_validation: "Wait for local validation to finish",
      inspect_repair_attempts: "Review the failed attempts and reconcile the owned checkout before retrying",
      confirm_source_publication: "Confirm the new commit on the registered review",
      independent_review_verification: "Wait for checks on the published commit",
      reconcile_original_incident_budget: "Restore the original repair allowance record",
      extend_original_incident_budget: "Review the attempts and authorize a finite extension of this repair",
      wait_for_incident_backoff: "Cascade will retry when the delay expires",
      publish_repair_review: "Publish the repair to the original review",
      independent_review_repair_postcheck_pending: "Independently verify the published repair",
      refresh_exact_merge_checks: "Refresh checks for the accepted merge",
      verify_current_review_repair: "Verify the current repair against the accepted merge",
      refresh_review_observation: "Refresh the original review evidence",
      refresh_check_restoration: "Refresh mandatory checks for the published head",
      refresh_exact_published_review_pair: "Refresh the published source and target heads",
      refresh_current_mandatory_policy_and_runs: "Refresh mandatory policy and runs for the current heads",
      refresh_changed_mandatory_policy: "Refresh the changed mandatory check policy",
      wait_for_fresh_mandatory_runs: "Wait for fresh mandatory check runs",
      wait_for_fresh_passing_original_mandatory_run: "Wait for a fresh pass of the original mandatory check",
      verify_original_mandatory_checks: "Verify the original mandatory checks",
      unknown: "Prerequisite unavailable",
    };
    const lines = [
      "Owner: " + owner + " · Stage: " + (stage || "unknown").replaceAll("_", " "),
      "Next: " + (repair.blocker?.detail || (Object.hasOwn(operations, next) ? operations[next] : next)),
      "Last evidence: " + (evidence.observed_at || check.observed_at || "unavailable") +
        " · " + (evidence.freshness || check.freshness || "unknown"),
    ];
    if (repair.waiting || pending || check.outcome === "passive_wait" ||
        ["review_pending", "integration_pending"].includes(repair.phase)) {
      const since = pending || !recovery.updated_at ? check.observed_at : recovery.updated_at;
      const seconds = Math.floor((Date.now() - Date.parse(since)) / 1000);
      lines.push("Waiting since last update: " + (seconds >= 0 ?
        Math.floor(seconds / 3600) + "h " + Math.floor(seconds % 3600 / 60) + "m" : "unknown"));
    }
    return lines;
  }

  function appendReviewDecision(host, review, requests) {
    const action = review.repair?.action_id;
    if (!action || review.next_prerequisite === "refresh_review_observation") return;
    const current = (requests || []).filter(row => row.action_id === action &&
      row.outcome !== "disposition_applied" &&
      row.current === true && row.saved === false && !row.queued && row.request_id && row.owner_id);
    if (current.length) globalThis.OperatorDecisionUi?.appendDecisionLinks(host, {operator_requests: current});
  }

  function recoverySummary(review) {
    const identity = review.repair_identity || {};
    const repair = review.repair || {};
    const evidence = review.evidence || {};
    return "Route: " + (identity.source_ref || "unknown") + " → " + (identity.target_ref || "unknown") +
      " · Source: " + (identity.observed_source_head || "unknown") +
      " · Target: " + (identity.observed_target_head || "unknown") +
      " · Observation: " + (evidence.health_reason || evidence.health_state || "unknown") +
      " · Action: " + (repair.action_id || "none") +
      " · Generation: " + String(repair.generation || 0) +
      " · Admission: " + (repair.admitted ? "admitted" : "not admitted") +
      " · Execution: " + (repair.blocker?.label || repair.owner_stage || (repair.executing ? "executing" : repair.phase || "not observed")) +
      " · Verification: " + (repair.verified ? "verified" : "not verified");
  }

  function repairIdentityComplete(review) {
    const identity = review.repair_identity || {};
    return ["review_url", "review_forge", "source_ref", "target_ref",
      "observed_source_head", "observed_target_head"].every(function (field) {
        return typeof identity[field] === "string" && identity[field].length > 0;
      }) && Number.isInteger(identity.observed_review_generation) &&
      identity.observed_review_generation >= 0;
  }

  function publishedReview(review) {
    return review?.url && (review.draft === false || (review.accountable_feature_id === null && review.draft !== true)) && review.implementation_complete === true &&
      ["awaiting_review", "awaiting_integration", "awaiting_closeout", "merged", "closed_unmerged"].includes(review.state);
  }

  function renderOpenReviewCard(review, options) {
    options = options || {};
    const li = document.createElement("li");
    li.className = "open-review-card";
    li.dataset.reviewId = review.id || "";

    const title = document.createElement("h3");
    title.className = "open-review-feature-title";
    const ctx = review.context || {};
    title.textContent = ctx.feature_title || ctx.epic_title || review.id || "Review";
    li.appendChild(title);

    const meta = document.createElement("p");
    meta.className = "open-review-context";
    const epicLabel = [ctx.epic_id, ctx.epic_title].filter(Boolean).join(" · ") || "—";
    const featureId = ctx.feature_id || "";
    meta.textContent =
      (featureId ? featureId + " · " : "") + "Epic: " + epicLabel;
    li.appendChild(meta);

    const state = document.createElement("p");
    state.className = "open-review-state";
    state.textContent = review.repair?.blocker?.label || reviewStateLabel(review.state);
    li.appendChild(state);

    const lifecycle = document.createElement("p");
    lifecycle.className = "open-review-lifecycle";
    lifecycle.textContent = "Implementation: " +
      (review.implementation_complete ? "complete" : (review.implementation_status || "unknown")) +
      " · Delivery: " + (review.delivery_status || "unknown") +
      " · Repair generation: " + String((review.repair && review.repair.generation) || 0);
    li.appendChild(lifecycle);

    const prerequisite = document.createElement("p");
    prerequisite.className = "open-review-prerequisite";
    const [stage, operation, ...timing] = recoveryObligation(review);
    const next = document.createElement("strong");
    next.textContent = operation;
    prerequisite.appendChild(next);
    const detail = document.createElement("span");
    detail.textContent = [stage, ...timing].join(" · ");
    prerequisite.appendChild(detail);
    li.appendChild(prerequisite);

    if (publishedReview(review)) {
      li.appendChild(actionLink("Open review", review.url));
    } else {
      const missing = document.createElement("p");
      missing.className = "open-review-missing-url";
      missing.textContent = review.url ? "Waiting for team publication." : "Review URL unavailable.";
      li.appendChild(missing);
    }

    appendReviewDecision(li, review, options.requests);
    const health = document.createElement("p");
    health.className = "open-review-evidence";
    health.textContent = evidenceSummary(review);
    li.appendChild(health);

    const recovery = document.createElement("p");
    recovery.className = "open-review-recovery";
    recovery.textContent = recoverySummary(review);
    li.appendChild(recovery);

    const deliveryEvidence = document.createElement("p");
    deliveryEvidence.className = "open-review-delivery-evidence";
    deliveryEvidence.textContent = deliverySummary(review);
    li.appendChild(deliveryEvidence);

    appendPeriodicCheck(li, review);
    const check = review.periodic_check || {};
    if (check.recheck_token && typeof options.onRecheck === "function") {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.reviewFocus = "recheck:" + review.id;
      button.textContent = options.recheckPending ? "Rechecking…" : "Recheck now";
      button.disabled = !!options.recheckPending;
      button.addEventListener("click", function () {
        if (!button.disabled) options.onRecheck(review);
      });
      li.appendChild(button);
      const result = document.createElement("p");
      result.setAttribute("role", "status");
      result.dataset.reviewFocus = "recheck:" + review.id;
      result.tabIndex = -1;
      result.textContent = options.recheckResult || "";
      li.appendChild(result);
    }
    if (review.accountable_feature_id === null) return li;

    const resume = review.repair?.blocker?.resume_task_id;
    const form = document.createElement("form");
    form.className = "open-review-repair-form";
    const requestId = document.createElement("input");
    requestId.name = "request_id";
    requestId.required = true;
    requestId.maxLength = 160;
    requestId.placeholder = "Stable request ID";
    requestId.setAttribute("aria-label", "Stable repair request ID for " + (review.id || "Feature"));
    const reason = document.createElement("input");
    reason.name = "reason";
    reason.required = true;
    reason.maxLength = 500;
    reason.placeholder = "Repair reason";
    reason.setAttribute("aria-label", "Repair reason for " + (review.id || "Feature"));
    const submit = document.createElement("button");
    submit.type = "submit";
    const label = resume ? "Extend and resume " + resume : "Request repair";
    submit.textContent = label;
    submit.disabled = (resume ? !review.repair.action_id : !repairIdentityComplete(review)) || typeof options.onRepair !== "function";
    if (resume) {
      form.append("One extension adds up to 3 paid turns and 45 minutes of model time, with a 90-minute window. ");
    } else {
      form.appendChild(requestId);
      form.appendChild(reason);
    }
    form.appendChild(submit);
    const actionStatus = document.createElement("p");
    actionStatus.className = "open-review-repair-result";
    actionStatus.setAttribute("role", "status");
    actionStatus.setAttribute("aria-live", "polite");
    actionStatus.dataset.reviewFocus = "repair:" + review.id;
    actionStatus.tabIndex = -1;
    actionStatus.textContent = actionResultLabel(options.actionResult);
    form.appendChild(actionStatus);
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (submit.disabled) return;
      actionStatus.textContent = "Submitting repair request…";
      if (document.activeElement === submit) actionStatus.focus();
      submit.disabled = true;
      submit.textContent = "Requesting…";
      options.onRepair(review, {
        request_id: requestId.value.trim(),
        reason: reason.value.trim(),
      }).catch(function (error) {
        if (!li.isConnected) return;
        actionStatus.textContent = error.message || "Repair request failed";
        actionStatus.classList.add("error");
        submit.disabled = false;
        submit.textContent = label;
      });
    });
    li.appendChild(form);

    return li;
  }

  function trunkInspectionSummary(delivery) {
    const sync = (delivery || {}).trunk_sync || {};
    const inspection = sync.inspection || {};
    const accepted = (delivery || {}).accepted_merge || {};
    const lines = [
      "Remote acceptance: " + (accepted.state || "unavailable") +
        " · Merge: " + (accepted.merge_sha || "unknown"),
      "Operator-local synchronization: " + (sync.state || "unavailable") +
        " · Local: " + (sync.local_sha || "unknown") + " · Remote: " + (sync.remote_sha || "unknown"),
      "Stored inspection: " + (inspection.state || "unavailable") +
        " · Branch: " + (inspection.current_branch || "unknown") +
        " · Target: " + (inspection.remote || "unknown") + "/" + (inspection.target || "unknown") +
        " · Ancestry: " + (inspection.ancestry || "unknown") +
        " · Ahead: " + (inspection.ahead ?? "unknown") + " · Behind: " + (inspection.behind ?? "unknown"),
      "Ownership: " + (inspection.ownership === "unknown" ? "unknown (mixed/unproved changes)" : (inspection.ownership || "unknown")) +
        " · Accountable owner: " + (inspection.owner || "unknown") +
        " · Inspection generation: " + (inspection.generation || "unknown"),
    ];
    (inspection.paths || []).slice(0, 20).forEach(row => lines.push(row[0] + " · " + row[1]));
    if (inspection.omitted_paths) lines.push(inspection.omitted_paths + " paths omitted");
    if ((inspection.operations || []).length) lines.push("Operations: " + inspection.operations.join(", "));
    if (inspection.state === "stale" && (inspection.local_sha || inspection.remote_sha)) {
      lines.push("Historical local: " + (inspection.local_sha || "unknown") +
        " · Historical remote: " + (inspection.remote_sha || "unknown"));
    }
    if (sync.prerequisite || inspection.prerequisite) {
      lines.push("Prerequisite: " + (sync.prerequisite || inspection.prerequisite));
    }
    return lines;
  }

  function renderTeamCheckCard(row, options) {
    const li = document.createElement("li");
    li.className = "open-review-card team-check-card";
    li.setAttribute("data-team-check-id", row.id);
    const title = document.createElement("h3");
    title.textContent = "Team delivery · " + row.id;
    li.appendChild(title);
    appendPeriodicCheck(li, row);
    globalThis.OperatorDecisionUi?.appendDecisionLinks(li, row);
    if (row.post_merge_delivery) {
      trunkInspectionSummary(row.post_merge_delivery).forEach(value => {
        const line = document.createElement("p");
        line.textContent = value;
        li.appendChild(line);
      });
    }
    const check = row.periodic_check || {};
    if (check.recheck_token && options && options.onRecheck) {
      const key = check.check_id;
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.reviewFocus = "team-check:" + key;
      button.disabled = !!(options.recheckPending || {})[key];
      button.textContent = button.disabled ? "Rechecking…" : "Recheck now";
      button.addEventListener("click", () => {
        if (!button.disabled) options.onRecheck(row);
      });
      li.appendChild(button);
      const result = document.createElement("p");
      result.setAttribute("role", "status");
      result.dataset.reviewFocus = "team-check:" + key;
      result.tabIndex = -1;
      result.textContent = (options.recheckResults || {})[key] || "";
      li.appendChild(result);
    }
    return li;
  }

  function renderOpenReviews(data, listEl, options) {
    if (!listEl) return;
    const focused = document.activeElement;
    const focusKey = focused && listEl.contains?.(focused) && focused.dataset.reviewFocus;
    const focusedUrl = focused && listEl.contains?.(focused) && focused.tagName === "A" && focused.href;
    listEl.innerHTML = "";
    const reviews = (data && data.reviews) || [];
    if (!reviews.length) {
      const empty = document.createElement("li");
      empty.className = "open-reviews-empty";
      empty.textContent = "No open merge requests.";
      listEl.appendChild(empty);
    }
    const checks = (data && data.team_checks) || [];
    const requests = new Map(checks.map(row => [row.id, row.operator_requests]));
    reviews.forEach(function (review) {
      listEl.appendChild(renderOpenReviewCard(review, {
        requests: requests.get(review.id),
        onRepair: options && options.onRepair,
        onRecheck: options && options.onRecheck,
        recheckPending: options && options.recheckPending && options.recheckPending[review.id],
        recheckResult: options && options.recheckResults && options.recheckResults[review.id],
        actionResult: options && options.actionResults && options.actionResults[review.id],
      }));
    });
    if (checks.length) {
      const heading = document.createElement("li");
      heading.textContent = "Stored team delivery obligations";
      listEl.appendChild(heading);
      checks.forEach(row => listEl.appendChild(renderTeamCheckCard(row, options)));
    }
    if (data && data.team_checks_omitted) {
      const omitted = document.createElement("li");
      omitted.textContent = data.team_checks_omitted + " team obligations omitted";
      listEl.appendChild(omitted);
    }
    if (focusedUrl) {
      const replacement = Array.from(listEl.querySelectorAll("a")).find(link => link.href === focusedUrl);
      if (replacement) replacement.focus();
      else {
        listEl.tabIndex = -1;
        listEl.focus();
      }
    } else if (focusKey) {
      const result = Array.from(listEl.querySelectorAll('[role="status"][data-review-focus]'))
        .find(node => node.dataset.reviewFocus === focusKey);
      const control = Array.from(listEl.querySelectorAll('button[data-review-focus]'))
        .find(node => node.dataset.reviewFocus === focusKey && !node.disabled);
      if (focused.tagName === "BUTTON" && control) control.focus();
      else if (result) result.focus();
      else {
        listEl.tabIndex = -1;
        listEl.focus();
      }
    }
  }

  function createOpenReviewsPane(config) {
    const paneEl = (config && config.elements) || {};
    const apiGet = config && config.apiGet;
    const apiPost = config && config.apiPost;
    let openReviewsLoadInFlight = false;
    let refreshAgain = false;
    let responseToken = 0;
    let lastData = null;
    const actionTokens = {};
    const actionResults = {};
    const recheckPending = Object.create(null);
    const recheckResults = Object.create(null);

    function render(data) {
      renderOpenReviews(data, paneEl.openReviewsList, {
        onRepair: submitRepair, actionResults: actionResults,
        onRecheck: typeof apiPost === "function" ? submitRecheck : null,
        recheckPending: recheckPending, recheckResults: recheckResults,
      });
    }

    async function submitRecheck(review) {
      const id = review.id;
      const key = review.periodic_check.scope === "owned_delivery" ? review.periodic_check.check_id : id;
      if (recheckPending[key]) return;
      recheckPending[key] = true;
      recheckResults[key] = "Requesting a fresh observation…";
      if (lastData) render(lastData);
      try {
        const response = await apiPost("/api/open-reviews/recheck", {
          work_id: id, recheck_token: review.periodic_check.recheck_token,
        });
        const result = response.body || response;
        recheckResults[key] = "Recheck: " + (result.outcome || "unknown") +
          " · " + (result.reason || "see stored evidence") +
          (result.wait_type ? " · " + result.wait_type : "") +
          (result.next_prerequisite ? " · Next: " + result.next_prerequisite : "");
      } catch (error) {
        recheckResults[key] = "Recheck not confirmed: " + (error.message || "request failed");
      } finally {
        delete recheckPending[key];
        responseToken += 1;
        if (lastData) render(lastData);
        await refreshOpenReviews({ userInitiated: false });
      }
    }

    function setOpenReviewsStatus(msg, isError) {
      const statusEl = paneEl.openReviewsStatus;
      if (!statusEl) return;
      statusEl.textContent = msg || "";
      statusEl.classList.toggle("error", !!isError);
    }

    async function refreshOpenReviews(options) {
      if (!paneEl.openReviewsList) return;
      if (typeof apiGet !== "function") return;
      const userInitiated = !options || options.userInitiated !== false;
      if (openReviewsLoadInFlight) {
        refreshAgain = true;
        return;
      }
      const token = ++responseToken;
      openReviewsLoadInFlight = true;
      if (userInitiated && paneEl.btnRefreshOpenReviews) {
        paneEl.btnRefreshOpenReviews.disabled = true;
      }
      if (userInitiated) {
        setOpenReviewsStatus("Loading…", false);
      }
      try {
        const data = await apiGet("/api/open-reviews");
        if (token !== responseToken) return;
        lastData = data;
        render(data);
        const count = ((data && data.reviews) || []).length;
        const teamCount = ((data && data.team_checks) || []).length;
        const reviewCountText = count === 1 ? "1 open merge request." : count + " open merge requests.";
        setOpenReviewsStatus(
          reviewCountText + (teamCount ? " " + teamCount + " stored team checks." : ""),
          false
        );
      } catch (err) {
        if (paneEl.openReviewsList) {
          paneEl.openReviewsList.innerHTML = "";
        }
        setOpenReviewsStatus(err.message || "Failed to load open reviews", true);
      } finally {
        openReviewsLoadInFlight = false;
        if (paneEl.btnRefreshOpenReviews) {
          paneEl.btnRefreshOpenReviews.disabled = false;
        }
        if (refreshAgain) {
          refreshAgain = false;
          refreshOpenReviews({ userInitiated: false }).catch(function (error) {
            setOpenReviewsStatus(error.message || "Refresh failed", true);
          });
        }
      }
    }

    async function submitRepair(review, input) {
      if (typeof apiPost !== "function") return;
      const identity = review.repair_identity || {};
      const featureId = review.accountable_feature_id || review.id;
      const token = (actionTokens[featureId] || 0) + 1;
      actionTokens[featureId] = token;
      responseToken += 1; // A GET started before this action cannot overwrite its result.
      const payload = Object.assign({}, identity, {
        feature_id: featureId,
        request_id: input.request_id,
        reason: input.reason,
        evidence: {
          source: "war_room",
          review_health: review.evidence || {},
        },
        approval_reference: "local:operator:" + featureId,
        scope_reference: "open-review:" + identity.review_url,
      });
      const task = review.repair?.blocker?.resume_task_id;
      const response = task
        ? await apiPost("/api/open-reviews/resume", {
            feature_id: featureId, action_id: review.repair.action_id, task_id: task,
          })
        : await apiPost("/api/open-reviews/repair", payload);
      if (actionTokens[featureId] !== token) return;
      actionResults[featureId] = response && response.body ? response.body : response;
      if (lastData) {
        render(lastData);
      }
      await refreshOpenReviews({ userInitiated: false });
    }

    return {
      setOpenReviewsStatus,
      refreshOpenReviews,
      renderOpenReviews,
      publishedReview,
    renderOpenReviewCard,
      reviewStateLabel,
      submitRepair,
      submitRecheck,
    };
  }

  return {
    createOpenReviewsPane,
    renderOpenReviews,
    recoverySummary,
    recoveryObligation,
    appendReviewDecision,
    periodicSummary,
    appendPeriodicCheck,
    publishedReview,
    renderOpenReviewCard,
    reviewStateLabel,
    deliverySummary,
    trunkInspectionSummary,
    renderTeamCheckCard,
  };
});
