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
    return [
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
      " · Merge CI: " + (mergeCi.state || "unavailable") +
      " · Trunk: " + (sync.state || "unavailable") +
      " · Board: " + (board.state || "unavailable") +
      " · Closure: " + (closure.state || "pending");
  }

  function actionResultLabel(result) {
    if (!result) return "";
    const state = result.verified ? "Verified" :
      result.executing ? "Executing" :
      result.admitted ? "Admitted" :
      result.refused ? "Refused" :
      result.waiting ? "Waiting" : "Requested";
    const next = result.next_prerequisite || result.next_action || result.blocker;
    return state + (next ? " · Next: " + next : "");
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
      " · Execution: " + (repair.executing ? "executing" : (repair.phase || "not observed")) +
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
    state.textContent = reviewStateLabel(review.state);
    li.appendChild(state);

    const lifecycle = document.createElement("p");
    lifecycle.className = "open-review-lifecycle";
    lifecycle.textContent = "Implementation: " +
      (review.implementation_complete ? "complete" : (review.implementation_status || "unknown")) +
      " · Delivery: " + (review.delivery_status || "unknown") +
      " · Repair generation: " + String((review.repair && review.repair.generation) || 0);
    li.appendChild(lifecycle);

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

    const prerequisite = document.createElement("p");
    prerequisite.className = "open-review-prerequisite";
    prerequisite.textContent = "Next: " + (review.next_prerequisite || "unknown");
    li.appendChild(prerequisite);

    if (review.url) {
      li.appendChild(actionLink("Open review", review.url));
    } else {
      const missing = document.createElement("p");
      missing.className = "open-review-missing-url";
      missing.textContent = "Review URL unavailable.";
      li.appendChild(missing);
    }

    appendPeriodicCheck(li, review);
    const check = review.periodic_check || {};
    if (check.recheck_token && typeof options.onRecheck === "function") {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = options.recheckPending ? "Rechecking…" : "Recheck now";
      button.disabled = !!options.recheckPending;
      button.addEventListener("click", function () {
        if (!button.disabled) options.onRecheck(review);
      });
      li.appendChild(button);
      const result = document.createElement("p");
      result.setAttribute("role", "status");
      result.textContent = options.recheckResult || "";
      li.appendChild(result);
    }
    if (review.accountable_feature_id === null) return li;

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
    submit.textContent = "Request repair";
    submit.disabled = !repairIdentityComplete(review) || typeof options.onRepair !== "function";
    form.appendChild(requestId);
    form.appendChild(reason);
    form.appendChild(submit);
    const actionStatus = document.createElement("p");
    actionStatus.className = "open-review-repair-result";
    actionStatus.setAttribute("role", "status");
    actionStatus.setAttribute("aria-live", "polite");
    actionStatus.textContent = actionResultLabel(options.actionResult);
    form.appendChild(actionStatus);
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (submit.disabled) return;
      submit.disabled = true;
      submit.textContent = "Requesting…";
      actionStatus.textContent = "Submitting authenticated repair request…";
      options.onRepair(review, {
        request_id: requestId.value.trim(),
        reason: reason.value.trim(),
      }).catch(function (error) {
        if (!li.isConnected) return;
        actionStatus.textContent = error.message || "Repair request failed";
        actionStatus.classList.add("error");
        submit.disabled = false;
        submit.textContent = "Request repair";
      });
    });
    li.appendChild(form);

    return li;
  }

  function renderOpenReviews(data, listEl, options) {
    if (!listEl) return;
    listEl.innerHTML = "";
    const reviews = (data && data.reviews) || [];
    if (!reviews.length) {
      const empty = document.createElement("li");
      empty.className = "open-reviews-empty";
      empty.textContent = "No open merge requests.";
      listEl.appendChild(empty);
      return;
    }
    reviews.forEach(function (review) {
      listEl.appendChild(renderOpenReviewCard(review, {
        onRepair: options && options.onRepair,
        onRecheck: options && options.onRecheck,
        recheckPending: options && options.recheckPending && options.recheckPending[review.id],
        recheckResult: options && options.recheckResults && options.recheckResults[review.id],
        actionResult: options && options.actionResults && options.actionResults[review.id],
      }));
    });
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
      if (recheckPending[id]) return;
      recheckPending[id] = true;
      recheckResults[id] = "Requesting authenticated observation…";
      if (lastData) render(lastData);
      try {
        const response = await apiPost("/api/open-reviews/recheck", {
          work_id: id, recheck_token: review.periodic_check.recheck_token,
        });
        const result = response.body || response;
        recheckResults[id] = "Recheck: " + (result.outcome || "unknown") +
          " · " + (result.reason || "see stored evidence") +
          (result.wait_type ? " · " + result.wait_type : "") +
          (result.next_prerequisite ? " · Next: " + result.next_prerequisite : "");
      } catch (error) {
        recheckResults[id] = "Recheck not confirmed: " + (error.message || "request failed");
      } finally {
        delete recheckPending[id];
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
        setOpenReviewsStatus(
          count === 1 ? "1 open merge request." : count + " open merge requests.",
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
        approval_reference: "authenticated-human:" + featureId,
        scope_reference: "open-review:" + identity.review_url,
      });
      const response = await apiPost("/api/open-reviews/repair", payload);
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
    periodicSummary,
    appendPeriodicCheck,
    renderOpenReviewCard,
    reviewStateLabel,
    deliverySummary,
  };
});
