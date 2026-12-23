(function (root) {
  "use strict";

  function append(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.appendChild(node);
    return node;
  }

  function describe(value) {
    return String(value || "unknown").replaceAll("_", " ");
  }

  function outcomeText(row) {
    if (!row.saved) return row.current ? "User input needed" : "Request is no longer current";
    if (row.outcome === "disposition_applied") return "Cancellation disposition applied";
    if (row.outcome === "cancellation_application_pending") return "Answer saved · cancellation application pending";
    if (!row.queued) return "Answer saved · waiting for delivery";
    if (row.outcome === "provider_settled") {
      return "Answer saved · queued · owner turn " + describe(row.provider_outcome);
    }
    if (row.outcome === "waiting_for_original_budget") {
      return "Answer saved · queued · waiting for the original allowance";
    }
    if (row.outcome === "provider_reserved") {
      return "Answer saved · queued · owner turn reserved";
    }
    return "Answer saved · queued";
  }

  function verificationText(row) {
    if (!row.queued || row.checkout_outcome) return "";
    return {
      restored: "Original obligation independently verified",
      pending: "Awaiting independent verification",
      stale: "Independent verification evidence is stale",
    }[row.verification] || "Independent verification unavailable";
  }

  function observationLines(check) {
    if (!check) return [];
    const stage = check.lifecycle || {};
    const lines = [
      "Team check: " + describe(check.freshness === "stale" ? "stale" :
        stage.classification || check.classification || check.outcome),
    ];
    if (stage.accountable_role) lines.push("Owed role: " + describe(stage.accountable_role));
    const blocker = check.freshness === "stale" ? check.reason : stage.blocker || check.reason;
    if (blocker) lines.push("Observation: " + describe(blocker));
    if (stage.last_progress_at) {
      lines.push("Last meaningful progress: " + stage.last_progress_at +
        (stage.last_progress_source ? " · " + describe(stage.last_progress_source) : "") +
        (stage.age_seconds == null ? "" : " · " + stage.age_seconds + "s old at observation"));
    }
    if (stage.last_action_id || stage.last_action_result) {
      lines.push("Last action: " + [stage.last_action_id, describe(stage.last_action_result)].filter(Boolean).join(" · "));
    }
    const next = stage.next_check_at || check.next_check_at;
    if (next) lines.push("Next check: " + next);
    if (check.restoration && check.restoration.state === "restored") {
      lines.push("Original obligation independently verified");
    }
    return lines;
  }

  function appendDecisionLinks(host, item) {
    for (const row of item.operator_requests || []) {
      const entry = append(host, "p", "");
      append(entry, "span", outcomeText(row) + " ");
      const link = append(entry, "a", row.current && !row.queued && row.outcome !== "disposition_applied" ? "Review and respond" : "Review request");
      const params = new URLSearchParams({action_id: row.action_id, request_id: row.request_id});
      link.href = "/plan/" + encodeURIComponent(row.owner_id) + "?" + params + "#operator-decision";
      link.className = "board-action-link";
      link.dataset.operatorRequest = row.request_id;
      link.addEventListener("click", event => event.stopPropagation());
      const verification = verificationText(row);
      if (verification) append(entry, "span", " · " + verification);
    }
  }

  function appendCancellationEvidence(host, evidence) {
    const fields = [
      ["Canonical owner", evidence.owner],
      ["Owner checkout", evidence.owner_path],
      ["Cancellation reason", evidence.reason],
      ["Cancelled at", evidence.cancelled_at],
      ["Supersession request", evidence.request_id],
      ["Plan revision", evidence.plan_revision],
      ["Cleanup checkpoint", evidence.cleanup_step],
      ["Disposition", evidence.disposition],
      ["Replacement", evidence.replacement_id],
      ["Replacement revision", evidence.replacement_revision],
      ["Accepted delivery", evidence.accepted_delivery],
      ["Outstanding prerequisite", evidence.prerequisite],
    ];
    for (const [label, value] of fields) {
      if (value) append(host, "p", label + ": " + value);
    }
  }

  function appendDecisionSummary(host, item) {
    if (item.cancellation) appendCancellationEvidence(host, item.cancellation);
    for (const line of observationLines(item.periodic_check)) append(host, "p", line);
    appendDecisionLinks(host, item);
  }

  async function decisionFetch(path, options) {
    const response = await fetch(path, {signal: AbortSignal.timeout(12000), ...options});
    return {code: response.status, result: await response.json()};
  }

  function renderCheckoutDecision(host, request, outcome) {
    const evidence = request.checkout_evidence;
    const capture = request.evidence_ref.split(":")[2];
    append(host, "p", "Target commit: " + evidence.target);
    append(host, "p", "Private recovery in the Git common directory: cascade-checkout-recovery/" + capture);
    append(host, "p", "Original commit ref in the private recovery repository: refs/cascade/recovery/original");
    append(host, "h3", "Checkout changes");
    const changes = append(host, "ul", "");
    for (const row of evidence.safe_diff) append(changes, "li", row);
    if (outcome) {
      append(host, "p", "Local result: " + describe(outcome.local_result));
      append(host, "p", "Review prerequisite: " + describe(outcome.review_prerequisite));
      append(host, "p", "Boss verification: " + describe(outcome.boss_verification));
    }
  }

  function renderOperatorRequest(host, view, read, refreshSummary, status) {
    const request = view.request;
    const heading = append(host, "h2", "Operator decision");
    heading.tabIndex = -1;
    heading.focus();
    append(host, "p", outcomeText(view));
    const verification = verificationText(view);
    if (verification) append(host, "p", verification);
    append(host, "p", "Objective: " + request.objective);
    append(host, "p", "Accountable owner: " + request.owner_id + " · " + describe(request.role));
    append(host, "p", "Affected work: " + request.affected_ids.join(", "));
    append(host, "p", "Evidence reference: " + request.evidence_ref);
    if (request.cancellation_evidence) {
      append(host, "p", "Decision generation: " + request.generation);
      appendCancellationEvidence(host, request.cancellation_evidence);
    }
    if (request.checkout_evidence) {
      renderCheckoutDecision(host, request, view.checkout_outcome);
    }
    append(host, "p", "Decision: " + request.decision);
    if (request.choices.length) {
      const choices = append(host, "ul", "");
      for (const choice of request.choices) {
        append(choices, "li", choice.label + " · " + choice.consequence);
      }
    }
    if (request.recommendation) {
      const choice = request.choices.find(value => value.id === request.recommendation.choice_id);
      append(host, "p", "Recommendation: " + choice.label + " · " + request.recommendation.rationale);
    }
    const outcome = append(host, "p", status || "");
    outcome.setAttribute("role", "status");
    outcome.tabIndex = -1;
    if (view.queued && view.checkout_outcome) {
      const refresh = append(host, "button", "Refresh outcome");
      refresh.type = "button";
      refresh.addEventListener("click", async () => {
        outcome.textContent = "Refreshing checkout outcome…";
        if (document.activeElement === refresh) outcome.focus();
        refresh.disabled = true;
        try {
          const {result: current} = await read();
          if (!current.request) throw new Error("Request unavailable");
          refreshSummary(current);
          host.replaceChildren();
          renderOperatorRequest(host, current, read, refreshSummary);
        } catch (_) {
          outcome.textContent = "Could not refresh the checkout outcome.";
          refresh.disabled = false;
        }
      });
    }
    if (!view.current || view.queued || view.outcome === "disposition_applied") return;
    if (view.saved) {
      append(host, "p", "Submit the same answer to retry delivery.");
    }

    const form = append(host, "form", "");
    let selection, freeText;
    if (request.choices.length) {
      const label = append(form, "label", "Choice ");
      selection = append(label, "select", "");
      append(selection, "option", "Select a choice").value = "";
      for (const choice of request.choices) append(selection, "option", choice.label).value = choice.id;
      selection.required = !request.text_limit;
    }
    if (request.text_limit) {
      const label = append(form, "label", selection ? " Or write an answer " : "Your answer ");
      freeText = append(label, "textarea", "");
      freeText.maxLength = request.text_limit;
      freeText.required = !selection;
    }
    const submit = append(form, "button", view.saved ? "Retry delivery" : "Submit answer");
    submit.type = "submit";
    form.appendChild(outcome);
    const messages = {
      stale_evidence: "The evidence changed. Open the current request from the board.",
      conflicting_answer: "A different answer was already saved.",
      unavailable_owner: "Answer saved · waiting for the registered owner.",
      invalid_answer: "Use a published choice or enter an answer within the displayed limit.",
    };

    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (submit.disabled) return;
      const choice = selection?.value;
      const written = freeText?.value.trim();
      if (Boolean(choice) === Boolean(written) ||
          (written && new TextEncoder().encode(written).length > request.text_limit)) {
        outcome.textContent = "Enter one answer within the allowed limit.";
        outcome.focus();
        return;
      }
      const answer = choice ? {choice_id: choice} : {text: written};
      const {action_id, request_id, generation, evidence_ref} = request;
      outcome.textContent = "Submitting answer…";
      if (document.activeElement === submit) outcome.focus();
      submit.disabled = true;
      let message;
      let responseLost = false;
      try {
        const {code, result} = await decisionFetch("/api/operator-decision/answer", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({action_id, request_id, generation, evidence_ref, answer}),
        });
        message = code === 401 ? "Open War Room from the authenticated local operator session and retry." :
          messages[result.status] || (result.saved ? outcomeText(result) :
            "Submission could not be confirmed. You can retry the same answer.");
      } catch (_) {
        responseLost = true;
        outcome.textContent = "Response unavailable. Checking the saved answer…";
      }
      try {
        const {result: current} = await read();
        if (current.request) {
          if (current.saved || !current.current) {
            const notice = responseLost && current.saved ? "Saved answer recovered." : message;
            refreshSummary(current);
            host.replaceChildren();
            renderOperatorRequest(host, current, read, refreshSummary, notice);
            return;
          }
          if (responseLost) message = "Answer unconfirmed. Retry the same answer.";
        }
      } catch (_) {
        message = "Could not refresh the saved answer. Reload or retry the same answer.";
      }
      outcome.textContent = message || "Answer unconfirmed. Retry the same answer.";
      outcome.focus();
      submit.disabled = false;
    });
  }

  function mountOperatorDecision(host, item) {
    if (!host) return;
    const summary = append(host, "div", "");
    appendDecisionSummary(summary, item);
    host.hidden = !summary.childElementCount;
    const params = new URLSearchParams(window.location.search);
    const action_id = params.get("action_id"), request_id = params.get("request_id");
    if (!action_id || !request_id) return;
    host.hidden = false;
    const detail = append(host, "div", "");
    const state = append(detail, "p", "Loading operator decision…");
    state.setAttribute("role", "status");
    const query = new URLSearchParams({owner_id: item.id, action_id, request_id});
    const read = () => decisionFetch("/api/operator-decision?" + query);
    const refreshSummary = view => {
      const rows = (item.operator_requests || []).map(row =>
        row.request_id === request_id ? {...row, ...view} : row);
      summary.replaceChildren();
      appendDecisionSummary(summary, {...item, operator_requests: rows});
    };
    read().then(({result}) => {
      if (!result.request) throw new Error("Request unavailable.");
      detail.replaceChildren();
      refreshSummary(result);
      renderOperatorRequest(detail, result, read, refreshSummary);
    }).catch(() => {
      state.textContent = "Request unavailable. Reload the plan or open a current request from the board.";
    });
  }

  root.OperatorDecisionUi = {appendDecisionLinks, appendDecisionSummary, mountOperatorDecision, observationLines};
})(globalThis);
