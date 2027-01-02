(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.DependencyReviewUi = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var BINDING_LABELS = {
    dependency_id: "Dependency ID",
    version: "Exact version",
    source: "Authoritative source",
    digest: "Checksum / digest",
    target_environment: "Target environment",
    install_scope: "Install scope",
    install_destination: "Destination",
    operation: "Exact operation",
    cleanup_plan: "Cleanup plan",
  };
  var pingRequestIds = {};
  var planningRetries = {};
  // Live board redraws replace rows while the approval request is in flight.
  var boardActions = new Map();
  var renderGenerations = new WeakMap();

  function appendText(document, parent, tag, className, text) {
    var node = document.createElement(tag);
    node.className = className || "";
    node.textContent = text == null || text === "" ? "Unknown" : String(text);
    parent.appendChild(node);
    return node;
  }

  function displayValue(value) {
    if (value == null || value === "") return "Unknown";
    if (Array.isArray(value)) return value.length ? value.map(displayValue).join(", ") : "None";
    if (typeof value === "object") {
      return Object.keys(value)
        .map(function (key) { return key + "=" + displayValue(value[key]); })
        .join(" · ");
    }
    return String(value);
  }

  function appendField(document, list, label, value, options) {
    var wrap = document.createElement("div");
    wrap.className = "dependency-review-field";
    appendText(document, wrap, "dt", "dependency-review-field-label", label);
    var dd = document.createElement("dd");
    dd.className = "dependency-review-field-value";
    var valueNode = dd;
    if (options && options.pre) {
      valueNode = appendText(
        document,
        dd,
        "pre",
        "dependency-review-output",
        displayValue(value)
      );
    } else {
      dd.textContent = displayValue(value);
    }
    if (options && options.code) valueNode.classList.add("dependency-review-code");
    wrap.appendChild(dd);
    list.appendChild(wrap);
    return valueNode;
  }

  function stateLabel(state) {
    return String(state || "unknown").replace(/_/g, " ");
  }

  function approvalReference(row) {
    var approval = row && row.installation_approval;
    var current = approval && Array.isArray(approval.current) ? approval.current : [];
    return current.length && current[current.length - 1].approval_id
      ? current[current.length - 1].approval_id
      : null;
  }

  function sameBinding(left, right) {
    if (left === right) return true;
    if (!left || !right || typeof left !== "object" || typeof right !== "object") return false;
    return Array.isArray(left) === Array.isArray(right) &&
      Object.keys(left).length === Object.keys(right).length &&
      Object.keys(left).every(function (key) {
        return Object.prototype.hasOwnProperty.call(right, key) && sameBinding(left[key], right[key]);
      });
  }

  function approvalReferences(projection) {
    var references = {};
    (projection.dependencies || []).forEach(function (row) {
      var reference = approvalReference(row);
      if (reference) references[row.dependency_id] = reference;
    });
    return references;
  }

  function pingKey(epicId, projection) {
    var revision = projection.manifest && projection.manifest.revision;
    return "cascade-dependency-ping:" + epicId + ":" + String(revision || "none");
  }

  function attemptId() {
    if (globalThis.crypto && typeof globalThis.crypto.randomUUID === "function") {
      return globalThis.crypto.randomUUID();
    }
    return String(Date.now()) + "-" + String(Math.random()).slice(2);
  }

  function requestId(epicId, projection) {
    var key = pingKey(epicId, projection);
    if (pingRequestIds[key]) return pingRequestIds[key];
    try {
      var saved = globalThis.sessionStorage && globalThis.sessionStorage.getItem(key);
      if (saved) {
        pingRequestIds[key] = saved;
        return saved;
      }
    } catch (_err) {
      /* Stable storage is an enhancement; the id remains stable for this panel. */
    }
    var value = "dependency-ping-" + epicId + "-" + attemptId();
    pingRequestIds[key] = value;
    try {
      if (globalThis.sessionStorage) globalThis.sessionStorage.setItem(key, value);
    } catch (_err2) {
      /* See above. */
    }
    return value;
  }

  function retireRequestId(key, submittedId) {
    if (pingRequestIds[key] !== submittedId) return;
    delete pingRequestIds[key];
    try {
      if (globalThis.sessionStorage && globalThis.sessionStorage.getItem(key) === submittedId) {
        globalThis.sessionStorage.removeItem(key);
      }
    } catch (_err) {}
  }

  function readProjection(epicId, readReview) {
    function get(url) {
      return fetch(url, { cache: "no-store" }).then(function (response) {
        if (!response.ok) throw new Error("Dependency status refresh failed (" + response.status + ")");
        return response.json();
      });
    }
    function readBoardProjection() {
      var id = encodeURIComponent(epicId);
      return get("/api/doc/" + id + "?view=content").then(function (content) {
        if (!content.sha || content.meta.id !== epicId) throw new Error("Epic revision unavailable");
        return get("/api/plan/" + id + "/review-state?document_sha=" + content.sha)
          .then(function (review) {
            if (review.work_id !== epicId || review.document_sha !== content.sha) {
              throw new Error("Epic revision changed");
            }
            return review;
          });
      });
    }
    var request = readReview ? readReview() : readBoardProjection();
    return request.then(function (doc) {
      var next = doc.meta && doc.meta.software_dependency_status;
      if (!next || next.epic_id !== epicId) throw new Error("Current dependency status is unavailable");
      return next;
    });
  }

  function defaultPost(path, payload) {
    return fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(function (response) {
      return response.text().then(function (raw) {
        var body;
        try { body = JSON.parse(raw); } catch (_err) { body = { error: raw }; }
        if (!response.ok) {
          var refusal = body && body.refusal;
          var error = new Error(
            (refusal && refusal.detail) || body.error || response.statusText || "Action refused"
          );
          error.body = body;
          error.status = response.status;
          throw error;
        }
        return body;
      });
    });
  }

  function appendBootstrap(document, body, projection, runAction) {
    var bootstrap = projection.bootstrap;
    // Ordinary dependency bounds are derived automatically, not another human gate.
    if (!bootstrap || !bootstrap.scope || !(bootstrap.scope.feasibility_artifacts || []).length) return;
    var section = document.createElement("section");
    section.className = "dependency-review-bootstrap";
    appendText(document, section, "h4", "dependency-review-subheading", "Bootstrap review");
    var fields = document.createElement("dl");
    fields.className = "dependency-review-fields";
    appendField(document, fields, "State", stateLabel(bootstrap.state));
    appendField(document, fields, "Responsible actor", projection.responsible_actor || "None");
    appendField(document, fields, "Scope revision", bootstrap.revision);
    appendField(document, fields, "Manifest revision in scope", bootstrap.scope_manifest_revision);
    appendField(document, fields, "Scope current", bootstrap.scope_current === true ? "Yes" : "No");
    appendField(document, fields, "Feasibility authorization", stateLabel(bootstrap.authorization_state));
    section.appendChild(fields);

    if (bootstrap.scope) {
      var scopeDetails = document.createElement("details");
      scopeDetails.className = "dependency-review-scope";
      appendText(document, scopeDetails, "summary", "dependency-review-detail-summary", "Reviewed narrow feasibility scope");
      appendText(
        document,
        scopeDetails,
        "pre",
        "dependency-review-output",
        JSON.stringify(bootstrap.scope, null, 2)
      );
      section.appendChild(scopeDetails);
    }
    (bootstrap.projection_blockers || []).forEach(function (blocker) {
      appendText(document, section, "p", "dependency-review-warning", blocker);
    });

    if (
      bootstrap.scope && bootstrap.scope_current === true &&
      bootstrap.authorization_state !== "current" &&
      bootstrap.authorization_state !== "not_required"
    ) {
      var review = appendText(document, section, "button", "dependency-review-action", "Review bootstrap scope");
      review.type = "button";
      review.addEventListener("click", function () {
        runAction(review, "Reviewing bootstrap scope…", "/api/review_dependency_bootstrap", {
          epic_id: projection.epic_id,
          bootstrap_revision: bootstrap.revision,
          scope_fingerprint: bootstrap.scope_fingerprint,
          scope: bootstrap.scope,
        });
      });
    }
    body.appendChild(section);
  }

  function appendBinding(document, parent, binding) {
    var list = document.createElement("dl");
    list.className = "dependency-review-fields dependency-review-binding";
    Object.keys(BINDING_LABELS).forEach(function (key) {
      appendField(document, list, BINDING_LABELS[key], binding && binding[key], {
        code: key === "operation" || key === "cleanup_plan",
      });
    });
    parent.appendChild(list);
  }

  function pendingDependency(row) {
    return row.status !== "ready";
  }

  function needsInstallationApproval(projection) {
    return !!projection.manifest && (projection.dependencies || []).some(function (row) {
      return pendingDependency(row) && (!row.installation_approval || row.installation_approval.state !== "current");
    });
  }

  function needsAction(projection) {
    var bootstrap = projection.bootstrap || {};
    return (!projection.manifest && !projection.explicit_no_dependencies) || (projection.errors || []).length > 0 ||
      projection.status !== "ready" ||
      (projection.dependencies || []).some(pendingDependency) ||
      (bootstrap.projection_blockers || []).length > 0 ||
      (bootstrap.scope && (bootstrap.scope.feasibility_artifacts || []).length > 0 &&
        bootstrap.authorization_state !== "current" && bootstrap.authorization_state !== "not_required");
  }

  function packageReview(projection) {
    return projection.package_review || {
      state: projection.explicit_no_dependencies ? "not_required" : "incomplete",
      packages: [],
      diagnostics: projection.explicit_no_dependencies ? [] :
        [{ message: "Package delta evidence is unavailable for this declaration." }],
    };
  }

  function appendPackages(document, body, review) {
    if (review.state !== "complete" && review.state !== "not_required") {
      appendText(document, body, "p", "dependency-review-warning",
        "Package review: " + stateLabel(review.state));
    }
    (review.diagnostics || []).forEach(function (diagnostic) {
      appendText(document, body, "p", "dependency-review-warning", diagnostic.message || diagnostic.code);
    });
    if (review.omitted_count) {
      appendText(document, body, "p", "dependency-review-warning", review.omitted_count + " additional packages omitted.");
    }
    var seen = new Set();
    (review.packages || []).forEach(function (row) {
      var key = JSON.stringify([row.ecosystem, row.name, row.version, row.artifact_identity]);
      if (seen.has(key)) return;
      seen.add(key);
      var card = document.createElement("article");
      card.className = "dependency-review-entry";
      appendText(document, card, "h4", "dependency-review-subheading",
        row.name + " @ " + row.version + (row.previous_version ? " (previously " + row.previous_version + ")" : ""));
      var facts = document.createElement("dl");
      facts.className = "dependency-review-fields";
      appendField(document, facts, "Introduction", row.relationship || (row.direct ? "direct" : "transitive"));
      if ((row.introduced_by || []).length) appendField(document, facts, "Introduced by", row.introduced_by);
      appendField(document, facts, "Licences", (row.licences || []).length ? row.licences :
        stateLabel(row.licences_state || "unknown"));
      ["datasets", "security"].forEach(function (key) {
        var collection = row[key] || {};
        appendField(document, facts, key === "datasets" ? "Datasets" : "Security evidence",
          stateLabel(collection.state) + ((collection.items || []).length ? ": " + displayValue(collection.items) : "") +
          ((collection.provenance || []).length ? " — " + displayValue(collection.provenance) : ""));
      });
      appendField(document, facts, "Source", row.source);
      appendField(document, facts, "Distribution hashes (not verification)", (row.hashes || []).length ? row.hashes : "Unknown");
      card.appendChild(facts);
      body.appendChild(card);
    });
    if (seen.size) appendText(document, body, "p", "dependency-review-guidance",
      "Informational metadata only; not legal or security clearance.");
  }

  function appendDependency(document, list, row, selected, choices, updateApproval) {
    var card = document.createElement("article");
    card.className = "dependency-review-entry dependency-review-entry-" + String(row.status || "blocked");
    var heading = document.createElement("div");
    heading.className = "dependency-review-entry-heading";
    appendText(document, heading, "h4", "dependency-review-subheading", row.dependency_id);
    var approvalState = row.installation_approval && row.installation_approval.state;
    appendText(
      document,
      heading,
      "span",
      "dependency-review-badge dependency-review-approval-" + String(approvalState || "missing"),
      "Installation approval: " + (row.status === "ready" && approvalState !== "current"
        ? "not needed (already verified)" : stateLabel(approvalState))
    );
    card.appendChild(heading);

    if (row.status === "ready") {
      appendText(document, card, "p", "dependency-review-guidance", "Verification: ready");
    } else if (row.evidence && row.evidence.state) {
      appendText(document, card, "p", "dependency-review-warning", "Verification: " + stateLabel(row.evidence.state));
    }
    if (row.evidence && row.evidence.next_action) {
      appendText(document, card, "p", "dependency-review-warning", row.evidence.next_action);
    }
    var bindingDetails = document.createElement("details");
    bindingDetails.open = approvalState !== "current" && row.status !== "ready";
    appendText(document, bindingDetails, "summary", "dependency-review-detail-summary", "Exact installation binding");
    appendBinding(document, bindingDetails, row.binding || {});
    card.appendChild(bindingDetails);
    if (approvalState !== "current" && row.status !== "ready") {
      var choice = document.createElement("label");
      choice.className = "dependency-review-select";
      var checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = false;
      checkbox.value = row.dependency_id;
      checkbox.addEventListener("change", function () {
        if (checkbox.checked) selected[row.dependency_id] = row.binding;
        else delete selected[row.dependency_id];
        updateApproval();
      });
      checkbox.setAttribute("aria-label", "Include " + row.dependency_id + " in installation approval");
      choices.push(checkbox);
      choice.appendChild(checkbox);
      appendText(document, choice, "span", "", "Include in installation approval");
      card.appendChild(choice);
    }

    var context = document.createElement("dl");
    context.className = "dependency-review-fields";
    appendField(document, context, "Why needed", row.why_needed);
    appendField(document, context, "Responsible actor", row.responsible_actor || "None");
    appendField(document, context, "Actual environment", row.actual_environment);
    appendField(
      document,
      context,
      "Environment matches target",
      row.environment_matches_target == null ? "Not checked" : row.environment_matches_target ? "Yes" : "No"
    );
    if (row.last_check) {
      appendField(document, context, "Last attempt", row.last_check.completed_at || row.last_check.admitted_at);
      appendField(document, context, "Last operation", row.last_check.operation, { code: true });
      appendField(document, context, "Last result", stateLabel(row.last_check.result));
      appendField(document, context, "Redacted output", row.last_check.redacted_output, { pre: true });
    } else {
      appendField(document, context, "Last attempt", "Never checked");
    }
    var evidence = row.evidence || {};
    appendField(document, context, "Failure", evidence.failure || "None", { pre: true });
    appendField(document, context, "Next safe action", evidence.next_action || "No next action recorded");
    var guidance = row.guidance || {};
    appendField(document, context, "Investigation", guidance.investigation || "Unknown — investigate before acting", { code: true });
    appendField(document, context, "Safe setup", guidance.setup || "Unknown — no install command is available", { code: true });
    appendField(document, context, "Verification operation", guidance.verification_operation, { code: true });
    appendField(document, context, "Expected verification", guidance.expected_verification);
    appendField(document, context, "Owned-artifact cleanup", guidance.owned_artifact_cleanup, { code: true });
    var technical = document.createElement("details");
    appendText(document, technical, "summary", "dependency-review-detail-summary", "Verification evidence and guidance");
    technical.appendChild(context);
    card.appendChild(technical);

    var approvals = row.installation_approval || {};
    (approvals.current || []).forEach(function (approval) {
      appendText(
        document,
        card,
        "p",
        "dependency-review-approval-reference",
        "Current approval " + approval.approval_id + " by " + approval.approver_id + " at " + approval.approved_at
      );
    });
    if ((approvals.stale || []).length) {
      appendText(
        document,
        card,
        "p",
        "dependency-review-warning",
        String(approvals.stale.length) + " stale approval record(s); the displayed binding needs fresh approval."
      );
    }
    list.appendChild(card);
  }

  function renderInto(document, host, projection, options) {
    options = options || {};
    var generation = {};
    renderGenerations.set(host, generation);
    var declarationPending = (projection.errors || []).some(function (error) {
      return error.code === "missing_manifest";
    });
    var statusLabel = declarationPending ? "Awaiting Epic Team declaration" : stateLabel(projection.status);
    host.replaceChildren();
    var review = packageReview(projection);
    var action = needsAction(projection);
    var empty = (review.state === "not_required" || review.state === "complete") &&
      !(review.packages || []).length && !review.total_packages && !review.omitted_count;
    var hasReceipts = (projection.dependencies || []).some(approvalReference);
    host.hidden = empty && !action && !hasReceipts;
    if (host.hidden) {
      host.className = "";
      return { host: host, feedback: null, projection: projection };
    }
    host.className = "dependency-review-panel dependency-review-status-" + String(projection.status || "blocked");
    host.setAttribute("role", "region");
    host.setAttribute("aria-label", "Software dependency review for " + projection.epic_id);

    var heading = document.createElement("div");
    heading.className = "dependency-review-heading";
    appendText(document, heading, "h3", "dependency-review-title", "Software dependencies");
    appendText(
      document,
      heading,
      "span",
      "dependency-review-badge",
      statusLabel
    );
    host.appendChild(heading);

    var feedback = appendText(document, host, "p", "dependency-review-feedback", "");
    feedback.setAttribute("role", "status");
    feedback.tabIndex = -1;
    feedback.hidden = true;
    if (options.liveBoard && options.message) {
      feedback.textContent = options.message;
      feedback.hidden = false;
    }

    var body = document.createElement("div");
    body.className = "dependency-review-body";
    host.appendChild(body);

    if (!action && !hasReceipts) {
      appendPackages(document, body, review);
      return { host: host, feedback: feedback, projection: projection };
    }

    (projection.errors || []).forEach(function (error) {
      appendText(document, body, "p", "dependency-review-warning", error.code === "missing_manifest" ? "Waiting for the Epic Team to declare software prerequisites. Plan approval remains unavailable until declaration and verification are complete." : error.code + ": " + error.detail);
    });

    if (declarationPending) {
      appendText(document, body, "p", "dependency-review-guidance",
        "The Epic Manager or Architect must declare dependencies first. Next, ask the team to use read_dependency_manifest and write_dependency_manifest. If none are needed, declare none_required with a complete target environment. Installation approval remains a separate human action.");
      appendPackages(document, body, review);
      return { host: host, feedback: feedback, projection: projection };
    }

    if (!projection.manifest) {
      appendPackages(document, body, review);
      return { host: host, feedback: feedback, projection: projection };
    }

    var post = options.post || defaultPost;
    var actions = [];
    var pendingCount = 0;

    function isCurrent() {
      return renderGenerations.get(host) === generation &&
        host.isConnected !== false && host.contains(feedback);
    }

    function applyProjection(next) {
      var rendered = renderInto(document, host, next, options);
      var nextGeneration = renderGenerations.get(host);
      if (typeof options.onProjection === "function") options.onProjection(next);
      return renderGenerations.get(host) === nextGeneration && host.isConnected !== false
        ? rendered : null;
    }
    function responseFeedback(rendered) {
      if (rendered.feedback) return rendered.feedback;
      // Keep the acknowledgement independent of the suppressed review panel.
      var parent = host.parentNode;
      var node;
      if (parent) {
        node = appendText(document, parent, "p", "dependency-review-feedback", "");
      } else {
        host.hidden = false;
        node = appendText(document, host, "p", "dependency-review-feedback", "");
      }
      node.setAttribute("role", "status");
      node.tabIndex = -1;
      return node;
    }
    function showResults(node, extra, refreshFailed) {
      node.hidden = false;
      node.classList.toggle("dependency-review-feedback-error", actions.some(function (action) {
        return action.failed;
      }) || !!refreshFailed);
      node.textContent = actions.map(function (action) {
        return actions.length > 1 ? action.label + ": " + action.message : action.message;
      }).concat(extra ? [extra] : []).join(" ");
    }

    function finishProjection(next) {
      var retainFocus = document.activeElement === feedback;
      var rendered = applyProjection(next);
      if (!rendered) return;
      var result = responseFeedback(rendered);
      actions.forEach(function (action) {
        if (!action.unconfirmed || next.epic_id !== projection.epic_id ||
            !next.manifest || next.manifest.revision !== projection.manifest.revision) return;
        var confirmed = action.unconfirmed.every(function (entry) {
          return (next.dependencies || []).some(function (row) {
            return row.dependency_id === entry.dependency_id && sameBinding(row.binding, entry.binding) &&
              row.installation_approval && row.installation_approval.state === "current" && approvalReference(row);
          });
        });
        if (confirmed) {
          action.failed = false;
          action.message = "Installation approval saved. " + (next.status === "ready"
            ? "Dependencies verified." : "Remaining prerequisites need attention.");
        }
      });
      showResults(result);
      if (options.liveBoard && actions.some(function (action) { return action.admissionAttempt; })) {
        if (next.status === "ready" && actions.length === 1 && !actions[0].failed) {
          boardActions.set(next.epic_id, {
            projection: next, message: result.textContent,
            acknowledgedThrough: options.latestBoardRead()
          });
        } else {
          boardActions.delete(projection.epic_id);
        }
      }
      if (retainFocus) result.focus();
    }

    function reconcile() {
      // Neither manifest revision nor delivery order orders evidence within
      // a revision. Read canonical status after every overlapping POST settles.
      choices.forEach(function (choice) { choice.disabled = true; });
      body.querySelectorAll("button").forEach(function (button) {
        button.disabled = true;
      });
      showResults(feedback, "Refreshing current dependency status…");
      return readProjection(projection.epic_id, options.readReview).then(function (next) {
        if (isCurrent()) finishProjection(next);
      }, function () {
        if (!isCurrent()) return;
        showResults(feedback, "Current dependency status could not be refreshed.", true);
        var refresh = appendText(document, controls, "button", "dependency-review-action", "Refresh dependency status");
        refresh.type = "button";
        refresh.addEventListener("click", function () {
          if (!isCurrent() || refresh.disabled) return;
          if (document.activeElement === refresh) feedback.focus();
          refresh.remove();
          reconcile();
        });
      });
    }

    var attemptStored;
    function ownsAttempt(id) {
      var current = planningRetries[retryKey];
      if (!current || current.attemptId !== id) return false;
      try {
        if (attemptStored) {
          var stored = JSON.parse(globalThis.localStorage.getItem(retryKey));
          return stored && stored.attemptId === id;
        }
      } catch (_err) {
        // Storage may be unavailable. Compare the in-page attempt instead.
      }
      return true;
    }

    function persistRetry() {
      try {
        if (planningRetries[retryKey]) {
          globalThis.localStorage.setItem(retryKey, JSON.stringify(planningRetries[retryKey]));
        } else {
          globalThis.localStorage.removeItem(retryKey);
        }
      } catch (_err) {
        return false; // Retain the in-page retry if storage is unavailable.
      }
      return true;
    }

    function settleAction(action, next) {
      pendingCount -= 1;
      if (!isCurrent()) return;
      showResults(feedback);
      if (pendingCount) return;
      if (actions.length > 1 || options.readReview || (approve && action.button === approve && !next)) return reconcile();
      if (next) finishProjection(next);
      else {
        if (options.liveBoard && action.admissionAttempt) boardActions.delete(projection.epic_id);
        action.button.disabled = false;
      }
    }

    function runAction(button, pending, path, payload) {
      if (button.disabled || !isCurrent()) return;
      if (!pendingCount) actions = [];
      var action = { button: button, label: button.textContent, message: pending, failed: false };
      actions.push(action);
      pendingCount += 1;
      if (options.onPending) options.onPending();
      var submittedPingKey = path === "/api/ping_dependency_team" ? pingKey(projection.epic_id, projection) : null;
      // Place the live result immediately before the control that initiated it.
      var actionGroup = button.parentNode;
      if (actionGroup === controls) body.insertBefore(feedback, controls);
      else actionGroup.insertBefore(feedback, button);
      showResults(feedback);
      if (document.activeElement === button) feedback.focus();
      button.disabled = true;
      var admissionAttempt;
      if (button === approve) {
        choices.forEach(function (choice) { choice.disabled = true; });
        // A reload can interrupt the response after the server saves consent.
        admissionAttempt = attemptId();
        planningRetries[retryKey] = {
          attemptId: admissionAttempt,
          selection: payload.entries.map(function (entry) { return entry.dependency_id; }),
          bindings: payload.entries.map(function (entry) { return entry.binding; }),
        };
      } else if (button === ping && retryPlanning) {
        // The previous refusal says nothing about admission of this replay.
        admissionAttempt = attemptId();
        planningRetries[retryKey] = Object.assign({}, saved, { admissionUnknown: true, attemptId: admissionAttempt });
      }
      if (admissionAttempt) {
        action.admissionAttempt = admissionAttempt;
        attemptStored = persistRetry();
        if (options.liveBoard) boardActions.set(projection.epic_id, { host: host, projection: projection });
      }
      return Promise.resolve().then(function () { return post(path, payload); }).then(function (result) {
        if (admissionAttempt && !ownsAttempt(admissionAttempt)) {
          if (boardActions.get(projection.epic_id)?.host === host) {
            boardActions.delete(projection.epic_id);
          }
          pendingCount -= 1;
          return;
        }
        var bodyResult = result && result.body ? result.body : result;
        if (submittedPingKey) retireRequestId(submittedPingKey, payload.request_id);
        var continuation = bodyResult && (bodyResult.continuation || bodyResult.ping);
        action.message = continuation
          ? (continuation.ready ? "Dependencies verified. Planning can continue."
            : continuation.next_action || "Verification is still blocked. Review the failure details; installation approval is separate from verification.")
          : "Dependency state refreshed.";
        if (continuation && continuation.ready) {
          var status = continuation.planning_status;
          if (status === "retry_required") {
            action.message = "Dependencies verified. Planning did not start. Retry planning when new work is accepted.";
          } else if (status === "queued") {
            action.message = "Dependencies verified. Planning queued.";
          } else if (status === "submitted") {
            action.message = "Dependencies verified. Planning submitted.";
          }
          if (bodyResult.approvals && bodyResult.dependency_status) {
            if (status === "retry_required") {
              planningRetries[retryKey] = {
                references: approvalReferences(bodyResult.dependency_status),
                selection: payload.entries.map(function (entry) { return entry.dependency_id; }),
              };
            } else {
              delete planningRetries[retryKey];
            }
            persistRetry();
          }
        }
        if (bodyResult && (bodyResult.approvals || []).length &&
            !action.message.includes("Installation approval saved")) {
          action.message = "Installation approval saved. " + action.message;
        }
        return settleAction(action, bodyResult && bodyResult.dependency_status);
      }, function (error) {
        var errorBody = error && error.body;
        var refusal = errorBody && errorBody.refusal;
        action.failed = true;
        action.message = (refusal && refusal.detail) || (error && error.message) || "Action refused";
        if (approve && button === approve && !(errorBody && errorBody.dependency_status)) {
          action.unconfirmed = payload.entries;
          action.message += " Approval outcome uncertain. Check current approvals before selecting again.";
        }
        return settleAction(action, errorBody && errorBody.dependency_status);
      });
    }

    appendBootstrap(document, body, projection, runAction);

    var selected = Object.create(null);
    var approve;
    var choices = [];
    function updateApproval() {
      approve.disabled = !Object.keys(selected).length || choices.some(function (choice) {
        return choice.disabled;
      });
    }
    var dependencies = document.createElement("div");
    dependencies.className = "dependency-review-entries";
    (projection.dependencies || []).forEach(function (row) {
      if (pendingDependency(row) || approvalReference(row)) appendDependency(document, dependencies, row, selected, choices, updateApproval);
    });
    if (dependencies.children.length) {
      appendText(document, body, "h4", "dependency-review-subheading", "Installation approvals and prerequisites");
      appendText(document, body, "p", "dependency-review-guidance",
        "Manifest revision " + projection.manifest.revision + " · Review each binding before selecting it.");
      body.appendChild(dependencies);
    }

    var retryKey = "planning:" + pingKey(projection.epic_id, projection);
    var references = approvalReferences(projection);
    var saved = planningRetries[retryKey];
    try {
      if (!saved && globalThis.localStorage) saved = JSON.parse(globalThis.localStorage.getItem(retryKey));
    } catch (_err) {
      // Use the in-page result.
    }
    var retryPlanning = projection.status === "ready" && hasReceipts && saved &&
      (saved.references ? sameBinding(saved.references, references) :
        sameBinding(saved.bindings, saved.selection && Array.isArray(saved.selection) &&
          saved.selection.map(function (id) {
            var row = projection.dependencies.find(function (item) { return item.dependency_id === id; });
            return row && row.binding;
          }))) && Array.isArray(saved.selection) &&
      saved.selection.length && saved.selection.every(function (id) { return references[id]; });
    if (!action && !retryPlanning) {
      appendPackages(document, body, review);
      return { host: host, feedback: feedback, projection: projection };
    }

    var controls = document.createElement("div");
    controls.className = "dependency-review-controls";
    if (needsInstallationApproval(projection)) {
      approve = appendText(document, controls, "button", "dependency-review-action", "Approve selected installations");
      approve.type = "button";
      updateApproval();
      approve.addEventListener("click", function () {
        if (approve.disabled || !isCurrent()) return;
        var entries = Object.keys(selected).map(function (dependencyId) {
          return { dependency_id: dependencyId, binding: selected[dependencyId] };
        });
        runAction(approve, "Approving installation and verifying dependencies…", "/api/approve_dependency_installations", {
          epic_id: projection.epic_id,
          manifest_revision: projection.manifest.revision,
          entries: entries,
        });
      });
    }

    if (retryPlanning && (!saved.references || saved.admissionUnknown)) {
      appendText(document, body, "p", "dependency-review-warning",
        "Installation approved and verified. Planning status unknown. Retry planning to confirm the request.");
    } else if (retryPlanning && feedback.hidden) {
      feedback.hidden = false;
      feedback.textContent = "Installation approved and verified. Planning did not start. Retry when new work is accepted.";
    }
    var ping = appendText(document, controls, "button", "dependency-review-action",
      retryPlanning ? "Retry planning" : "Retry verification");
    ping.type = "button";
    ping.addEventListener("click", function () {
      if (retryPlanning) {
        var entries = saved.selection.map(function (id) {
          var row = projection.dependencies.find(function (item) { return item.dependency_id === id; });
          return { dependency_id: row.dependency_id, binding: row.binding };
        });
        runAction(ping, "Retrying planning…", "/api/approve_dependency_installations", {
          epic_id: projection.epic_id,
          manifest_revision: projection.manifest.revision,
          entries: entries,
        });
        return;
      }
      runAction(ping, "Requesting a same-run dependency recheck…", "/api/ping_dependency_team", {
        epic_id: projection.epic_id,
        request_id: requestId(projection.epic_id, projection),
        approval_references: approvalReferences(projection),
      });
    });
    appendPackages(document, body, review);
    appendText(document, body, "p", "dependency-review-guidance", "Existing installations are verified automatically. Human approval permits only the displayed installation; verification and planning continuation then run automatically.");
    body.appendChild(feedback);
    body.appendChild(controls);

    if (projection.planning_readiness) {
      var planning = projection.planning_readiness;
      appendText(
        document,
        body,
        "p",
        planning.can_approve_plan ? "dependency-review-planning" : "dependency-review-warning",
        "Planning readiness: " + stateLabel(planning.status) +
          (planning.approve_disabled_reason ? " — " + stateLabel(planning.approve_disabled_reason) : "")
      );
    }
    return { host: host, feedback: feedback, projection: projection };
  }

  function appendPanel(document, parent, projection, options) {
    if (!projection) return null;
    if (options && options.liveBoard) {
      var active = boardActions.get(projection.epic_id);
      if (active) {
        var prior = active.projection;
        var sameBindings = prior.manifest && projection.manifest &&
          prior.manifest.revision === projection.manifest.revision &&
          (prior.dependencies || []).length === (projection.dependencies || []).length &&
          (prior.dependencies || []).every(function (row) {
            var current = (projection.dependencies || []).find(function (item) {
              return item.dependency_id === row.dependency_id;
            });
            return current && sameBinding(row.binding, current.binding);
          });
        // A read started before the acknowledgement cannot revoke it.
        if (sameBindings && options.boardRead <= active.acknowledgedThrough) {
          projection = prior;
          options.onProjection(prior);
        }
        var references = approvalReferences(projection);
        var previous = approvalReferences(prior);
        var sameScope = sameBindings && Object.keys(previous).every(function (id) {
          return previous[id] === references[id];
        });
        if (sameScope && active.host) {
          parent.appendChild(active.host);
          return { host: active.host, projection: projection };
        }
        if (sameScope && projection.status === "ready" &&
            sameBinding(previous, references)) {
          options.message = active.message;
        } else {
          boardActions.delete(projection.epic_id);
        }
      }
    }
    var host = document.createElement("section");
    parent.appendChild(host);
    host.addEventListener("click", function (event) {
      if (event && typeof event.stopPropagation === "function") event.stopPropagation();
    });
    return renderInto(document, host, projection, options);
  }

  return {
    BINDING_LABELS: BINDING_LABELS,
    approvalReferences: approvalReferences,
    displayValue: displayValue,
    needsInstallationApproval: needsInstallationApproval,
    renderInto: renderInto,
    appendPanel: appendPanel,
  };
});
