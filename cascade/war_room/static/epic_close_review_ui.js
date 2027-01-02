(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.EpicCloseReviewUi = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  function append(document, row, actions, review, helpers) {
    if (!review || !review.close_stage) return;

    var stage = review.close_stage;
    var status = document.createElement("span");
    status.className = "epic-close-status epic-close-status-" + stage;
    status.textContent = stage === "implementation_review_pending"
      ? "Implementation review pending"
      : stage === "completed" ? "Close completed" : "Close blocked";
    status.setAttribute("aria-label", "Epic close status: " + status.textContent);
    row.appendChild(status);

    var delivery = review.delivery || {};
    var accepted = delivery.accepted_merge || {};
    var mergeCi = delivery.merge_ci || {};
    var sync = delivery.trunk_sync || {};
    var physicalBoard = delivery.physical_board || {};
    var closure = delivery.verified_closure || {};
    var summary = document.createElement("div");
    summary.className = "task-activity";
    if (stage === "completed" && closure.verified === true) {
      summary.textContent = "Merged and verified on the target branch.";
      if (mergeCi.state === "red") summary.textContent += " A post-merge check failed. Review the failing check. Track any correction on the current target.";
      if (mergeCi.state === "pending") summary.textContent += " Post-merge checks are running.";
      if (sync.retirement_pending) {
        summary.textContent += " Local cleanup pending. " + [sync.reason, sync.prerequisite].filter(Boolean).join(" ");
      } else if (sync.state !== "succeeded") summary.textContent += " Local checkout sync is deferred.";
    } else if (mergeCi.state === "red") {
      summary.textContent = "A required check failed on the merged commit. Review the failing check.";
    } else if (mergeCi.state === "pending") {
      summary.textContent = "Waiting for required checks on the merged commit.";
    } else if (sync.state === "failed") {
      summary.textContent = "The local checkout could not be updated. Check the files and branch below.";
    } else if (review.forge_state === "open") {
      var health = review.recovery?.evidence?.health_state;
      summary.textContent = health === "pending" ? "CI is running. You can review the Epic PR now." :
        health === "failed" ? "CI failed on the Epic PR. The Epic team owns the follow-up." :
        "Cascade closes the Epic automatically when the reviewed merge lands.";
    } else if (stage !== "completed" && !review.blocker) {
      summary.textContent = "Waiting for current delivery evidence.";
    }
    if (summary.textContent) row.appendChild(summary);
    var evidence = document.createElement("details");
    evidence.className = "epic-close-delivery-evidence";
    var heading = document.createElement("summary");
    heading.textContent = "Delivery evidence";
    evidence.appendChild(heading);
    var facts = document.createElement("div");
    facts.textContent =
      "Accepted: " + (accepted.merge_sha || accepted.state || "pending") +
      " · Merge CI: " + (mergeCi.state || "unavailable") +
      " · Operator-local Trunk: " + (sync.state || "pending") +
      " (local " + (sync.local_sha || "unavailable") +
      ", remote " + (sync.remote_sha || "unavailable") + ")" +
      " · Board: " + (physicalBoard.state || "pending") +
      " · Closure: " + (closure.state || "pending");
    evidence.appendChild(facts);
    row.appendChild(evidence);
    if (sync.inspection && globalThis.OpenReviewsPane) {
      globalThis.OpenReviewsPane.trunkInspectionSummary(delivery).slice(2).forEach(function (value) {
        var line = document.createElement("div");
        line.textContent = value;
        row.appendChild(line);
      });
    }
    if (stage !== "completed" && review.recovery && globalThis.OpenReviewsPane) {
      var recovery = document.createElement("div");
      recovery.className = "epic-review-recovery";
      recovery.textContent = "Accountable Epic: " + review.recovery.accountable_epic_id +
        " · " + globalThis.OpenReviewsPane.recoverySummary(review.recovery) +
        " · " + globalThis.OpenReviewsPane.recoveryObligation(review.recovery).join(" · ");
      row.appendChild(recovery);
      globalThis.OpenReviewsPane.appendPeriodicCheck(row, review.recovery);
    }

    if (delivery.next_prerequisite) {
      var next = document.createElement("div");
      next.className = "epic-close-next-prerequisite";
      var requirement = delivery.next_prerequisite;
      var instruction = requirement === "authorize_corrective_scope_on_current_target"
        ? "Authorize the repair against the current target branch."
        : String(requirement).replaceAll("_", " ");
      next.textContent = "Next step · " + instruction;
      next.title = String(requirement);
      row.appendChild(next);
    }

    if (stage !== "completed" && review.review_url && review.draft !== true &&
        ["open", "merged", "closed"].includes(review.forge_state)) {
      actions.appendChild(helpers.actionLink(
        "Open implementation review",
        review.review_url
      ));
    }

    var blocker = review.blocker;
    if (stage === "blocked" && blocker) {
      var detail = document.createElement("div");
      detail.className = "epic-close-blocker";
      // Forge-provided messages are deliberately assigned as text, never markup.
      detail.textContent = blocker.message;
      row.appendChild(detail);
      if (blocker.retryable === true) {
        actions.appendChild(helpers.actionButton("Finish close", helpers.finishClose));
      }
    }
  }

  return { append: append };
});
