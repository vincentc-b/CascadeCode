import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { createElement } from "./plan_dom_fixture.mjs";

const require = createRequire(import.meta.url);
const repoRoot = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const DependencyReviewUi = require(
  join(repoRoot, "cascade/war_room/static/dependency_review_ui.js")
);
const PlanViewer = require(join(repoRoot, "cascade/war_room/static/plan_viewer.js"));

function enhancedElement(tag) {
  const el = createElement(tag);
  const listeners = new Map();
  el.addEventListener = (type, handler) => {
    if (!listeners.has(type)) listeners.set(type, []);
    listeners.get(type).push(handler);
  };
  el.dispatch = (type) => {
    for (const handler of listeners.get(type) || []) {
      handler({ type, stopPropagation() {} });
    }
  };
  el.replaceChildren = (...children) => {
    el.children = [];
    for (const child of children) el.appendChild(child);
  };
  return el;
}

const document = { createElement: enhancedElement };

function descendants(root) {
  const rows = [];
  function visit(node) {
    rows.push(node);
    for (const child of node.children || []) visit(child);
  }
  visit(root);
  return rows;
}

function byText(root, tag, text) {
  return descendants(root).find(
    (node) => node.tagName === tag.toUpperCase() && node.textContent === text
  );
}

function tick() {
  return new Promise((resolve) => setImmediate(resolve));
}

const hostileOutput = "failed <script>globalThis.compromised = true</script>\nrm -rf /not-run";
const binding = {
  dependency_id: "dep_tool",
  version: "1.2.3",
  source: "https://tool.example/releases/1.2.3.tgz",
  digest: "sha256:fixed",
  target_environment: {
    environment_id: "ci-container",
    kind: "container",
    os: "linux",
    architecture: "x86_64",
  },
  install_scope: "project-local",
  install_destination: ".tools/tool",
  operation: "install exact tool archive into .tools/tool",
  cleanup_plan: "remove .tools/tool",
};

const projection = {
  epic_id: "epic_001",
  status: "dependency_blocked",
  responsible_actor: "human",
  explicit_no_dependencies: false,
  manifest: { revision: 4 },
  bootstrap: {
    state: "awaiting_authorization",
    revision: 2,
    scope_manifest_revision: 4,
    scope_current: true,
    scope_fingerprint: "scope-fingerprint",
    scope: {
      manifest_revision: 4,
      entries: [{ dependency_id: "dep_tool", setup_operation: binding.operation }],
      feasibility_artifacts: [{ artifact_id: "probe" }],
    },
    authorization_state: "missing",
    projection_blockers: ["Human feasibility review is required."],
  },
  dependencies: [
    {
      dependency_id: "dep_tool",
      status: "blocked",
      responsible_actor: "human",
      binding,
      why_needed: ["render architecture"],
      actual_environment: {
        environment_id: "host",
        kind: "host",
        os: "linux",
        architecture: "x86_64",
      },
      environment_matches_target: false,
      last_check: {
        admitted_at: "2026-11-07T01:00:00+00:00",
        completed_at: "2026-11-07T01:00:01+00:00",
        operation: "tool --version",
        result: "failed",
        redacted_output: hostileOutput,
      },
      evidence: {
        state: "failed",
        failure: hostileOutput,
        next_action: "Install only the reviewed project-local archive, then ping the team.",
      },
      guidance: {
        investigation: "tool --version",
        setup: binding.operation,
        verification_operation: ".tools/tool --version",
        expected_verification: "tool 1.2.3",
        owned_artifact_cleanup: binding.cleanup_plan,
      },
      installation_approval: { state: "missing", current: [], stale: [] },
    },
  ],
  planning_readiness: {
    status: "planning",
    can_approve_plan: false,
    approve_disabled_reason: "dependency_evidence_not_ready",
  },
  errors: [],
};

// The collapsed Epic card and the panel must offer review for the same bindings.
for (const [status, state, expected] of [
  ["blocked", "missing", true], ["blocked", "stale", true],
  ["blocked", "current", false], ["ready", "missing", false],
]) {
  const row = { ...projection.dependencies[0], status, installation_approval: { state } };
  assert.equal(DependencyReviewUi.needsInstallationApproval({ ...projection, dependencies: [row] }), expected);
}
assert.equal(DependencyReviewUi.needsInstallationApproval({ ...projection, manifest: null }), false);

const calls = [];
const host = enhancedElement("section");
DependencyReviewUi.renderInto(document, host, projection, {
  post(path, payload) {
    calls.push({ path, payload });
    if (path === "/api/approve_dependency_installations") {
      const current = structuredClone(projection);
      current.dependencies[0].installation_approval = {
        state: "current",
        current: [{
          approval_id: "approval-1",
          approver_id: "operator@example.test",
          approved_at: "2026-11-07T02:00:00+00:00",
        }],
        stale: [],
      };
      return Promise.resolve({ dependency_status: current });
    }
    return Promise.resolve({ dependency_status: projection });
  },
});

assert.equal(byText(host, "dd", "1.2.3").textContent, "1.2.3");
assert.ok(byText(host, "dd", ".tools/tool"), "complete binding includes destination");
assert.ok(byText(host, "dd", "No") || byText(host, "dd", "No"));
assert.ok(
  descendants(host).some((node) => node.textContent === hostileOutput),
  "redacted output remains visible as text"
);
assert.equal(descendants(host).some((node) => node.tagName === "SCRIPT"), false);
assert.equal(globalThis.compromised, undefined);
assert.ok(byText(host, "button", "Review bootstrap scope"));
assert.ok(byText(host, "button", "Retry verification"));

const approve = byText(host, "button", "Approve selected installations");
function selectBinding(root) {
  const input = descendants(root).find(node => node.type === "checkbox");
  assert.equal(input.checked, false);
  input.checked = true;
  input.dispatch("change");
}
assert.equal(approve.disabled, true);
approve.dispatch("click");
assert.equal(calls.length, 0);
selectBinding(host);
assert.equal(approve.disabled, false);
approve.dispatch("click");
await tick();
await tick();
assert.equal(calls[0].path, "/api/approve_dependency_installations");
assert.equal(calls[0].payload.manifest_revision, 4);
assert.deepEqual(calls[0].payload.entries, [
  { dependency_id: "dep_tool", binding },
]);
assert.ok(byText(host, "p", "Dependency state refreshed."));
assert.ok(
  descendants(host).some((node) =>
    String(node.textContent).includes("Current approval approval-1 by operator@example.test")
  )
);

const refusalHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, refusalHost, projection, {
  post(_path, _payload) {
    const error = new Error("stale bootstrap scope");
    error.body = {
      refusal: { code: "stale_bootstrap_scope", detail: "Refresh and review the current scope." },
      dependency_status: projection,
    };
    return Promise.reject(error);
  },
});
const review = byText(refusalHost, "button", "Review bootstrap scope");
review.dispatch("click");
assert.ok(byText(refusalHost, "p", "Reviewing bootstrap scope…"), "pending feedback is visible");
await tick();
await tick();
assert.ok(byText(refusalHost, "p", "Refresh and review the current scope."));

const pingCalls = [];
const pingHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, pingHost, projection, {
  post(path, payload) {
    pingCalls.push({ path, payload });
    return Promise.resolve({ dependency_status: projection });
  },
});
byText(pingHost, "button", "Retry verification").dispatch("click");
await tick();
await tick();
byText(pingHost, "button", "Retry verification").dispatch("click");
await tick();
await tick();
assert.equal(pingCalls[0].path, "/api/ping_dependency_team");
assert.notEqual(pingCalls[0].payload.request_id, pingCalls[1].payload.request_id);
assert.deepEqual(pingCalls[0].payload.approval_references, {});

// Ambiguous delivery retains its durable identity; an acknowledged response
// retires it even if verification remains blocked.
const ambiguousCalls = [];
const ambiguousHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, ambiguousHost, projection, {
  post(path, payload) {
    ambiguousCalls.push(payload.request_id);
    if (ambiguousCalls.length === 1) return Promise.reject(new Error("connection lost"));
    return Promise.resolve({ dependency_status: projection });
  },
});
byText(ambiguousHost, "button", "Retry verification").dispatch("click");
await tick();
await tick();
byText(ambiguousHost, "button", "Retry verification").dispatch("click");
await tick();
await tick();
assert.equal(ambiguousCalls[0], ambiguousCalls[1]);


const noDependencies = enhancedElement("section");
DependencyReviewUi.renderInto(document, noDependencies, {
  epic_id: "epic_002",
  status: "ready",
  explicit_no_dependencies: true,
  dependencies: [],
  errors: [],
  planning_readiness: { status: "ready_for_review", can_approve_plan: true },
});
assert.equal(noDependencies.hidden, true);
assert.equal(noDependencies.children.length, 0);
assert.equal(byText(noDependencies, "button", "Retry verification"), undefined);

const planHost = enhancedElement("div");
planHost.hidden = true;
globalThis.document = {
  createElement: enhancedElement,
  getElementById(id) {
    return id === "dependency-review-host" ? planHost : null;
  },
};
const planPanel = PlanViewer.initDependencyReviewChrome(
  "epic_001",
  projection,
  null,
  { DependencyReviewUi }
);
assert.ok(planPanel, "plan view mounts the shared canonical panel");
assert.equal(planHost.hidden, false);
assert.equal(planHost.getAttribute("aria-label"), "Software dependency review for epic_001");

const missingDeclaration = enhancedElement("section");
DependencyReviewUi.renderInto(document, missingDeclaration, {
  epic_id: "epic_001", status: "blocked", manifest: null,
  errors: [{ code: "missing_manifest", detail: "Declaration required" }],
  dependencies: [],
  // Even a stale bootstrap projection must not expose controls before declaration.
  bootstrap: projection.bootstrap,
});
assert.ok(descendants(missingDeclaration).some((node) =>
  String(node.textContent).includes("Epic Manager or Architect must declare dependencies first")
));
assert.ok(descendants(missingDeclaration).some((node) =>
  String(node.textContent).includes("read_dependency_manifest and write_dependency_manifest")
));
assert.equal(descendants(missingDeclaration).filter((node) => node.tagName === "BUTTON").length, 0);
assert.ok(descendants(missingDeclaration).some((node) =>
  String(node.textContent).includes("Awaiting Epic Team declaration")
));
assert.ok(descendants(missingDeclaration).some((node) =>
  String(node.textContent).includes("Plan approval remains unavailable")
));


const verifiedHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, verifiedHost, {
  ...projection,
  status: "ready",
  bootstrap: { ...projection.bootstrap, scope: { entries: [], feasibility_artifacts: [] } },
  dependencies: projection.dependencies.map(row => ({ ...row, status: "ready", installation_approval: { state: "missing", current: [] } })),
});
assert.equal(byText(verifiedHost, "h4", "dep_tool"), undefined);
assert.equal(byText(verifiedHost, "button", "Approve selected installations"), undefined);
assert.equal(byText(verifiedHost, "button", "Review bootstrap scope"), undefined);


// Package rows are informational and distinct from canonical prerequisites.
const metadata = {
  ecosystem: "python", name: "new-package", version: "2.0", previous_version: "1.0",
  relationship: "transitive", introduced_by: ["parent-a", "parent-b"],
  source: "<img src=x>", hashes: ["sha256:abc"], artifact_identity: "artifact",
  licences: [{ value: "MIT", provenance: "METADATA" }, { value: "Apache-2.0", provenance: "NOTICE" }],
  datasets: { state: "known", items: [{ name: "<dataset>", licences: [{ value: "CC0", provenance: "card" }] }], provenance: ["report"] },
  security: { state: "not_assessed", items: [], provenance: [] },
};
const ready = {
  ...projection, status: "ready", bootstrap: null,
  dependencies: projection.dependencies.map(row => ({ ...row, status: "ready" })),
  package_review: { state: "complete", packages: [metadata, metadata], total_packages: 1 },
};
const packageHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, packageHost, ready);
assert.equal(descendants(packageHost).filter(node => node.textContent === "new-package @ 2.0 (previously 1.0)").length, 1);
assert.equal(descendants(packageHost).filter(node => node.tagName === "INPUT").length, 0);
assert.equal(byText(packageHost, "h4", "dep_tool"), undefined);
for (const value of ["MIT", "Apache-2.0", "METADATA", "NOTICE", "<dataset>", "CC0", "not assessed", "<img src=x>", "sha256:abc", "transitive"]) {
  assert.ok(descendants(packageHost).some(node => String(node.textContent).includes(value)), value);
}
assert.equal(descendants(packageHost).some(node => node.tagName === "IMG"), false);
const empty = { ...ready, package_review: { state: "complete", packages: [], total_packages: 0 } };
DependencyReviewUi.renderInto(document, packageHost, empty);
assert.equal(packageHost.hidden, true);
assert.equal(packageHost.children.length, 0);
for (const state of ["incomplete", "stale", "unavailable"]) {
  DependencyReviewUi.renderInto(document, packageHost, { ...empty, package_review: { state, packages: [] } });
  assert.equal(packageHost.hidden, false);
  assert.ok(byText(packageHost, "p", "Package review: " + state));
}
const parent = enhancedElement("div");
for (const errorResponse of [false, true]) {
  const rendered = DependencyReviewUi.appendPanel(document, parent, {
    ...projection, package_review: empty.package_review,
  }, {
    post() {
      if (!errorResponse) return Promise.resolve({ dependency_status: empty });
      const error = new Error("Refused");
      error.body = { dependency_status: empty };
      return Promise.reject(error);
    },
  });
  assert.ok(byText(rendered.host, "h4", "dep_tool"));
  assert.ok(descendants(rendered.host).some(node => node.tagName === "DETAILS" && !node.open));
  byText(rendered.host, "button", "Retry verification").dispatch("click");
  await tick();
  assert.equal(rendered.host.hidden, true);
  assert.equal(rendered.host.children.length, 0);
  assert.ok(byText(parent, "p", errorResponse ? "Refused" : "Dependency state refreshed."));
}

DependencyReviewUi.renderInto(document, packageHost, {
  ...ready,
  package_review: { state: "complete", packages: [
    { ...metadata, name: "none-data", licences: [], datasets: { state: "none", items: [], provenance: ["declared absent"] } },
    { ...metadata, name: "unknown-data", licences: [], datasets: { state: "unknown", items: [], provenance: [] } },
  ] },
});
assert.ok(byText(packageHost, "dd", "none — declared absent"));
assert.ok(byText(packageHost, "dd", "unknown"));
const staleApproval = structuredClone(projection);
staleApproval.dependencies[0].installation_approval = { state: "stale", stale: [{ approval_id: "old" }] };
staleApproval.package_review = empty.package_review;
DependencyReviewUi.renderInto(document, packageHost, staleApproval);
assert.ok(descendants(packageHost).some(node => String(node.textContent).includes("needs fresh approval")));
assert.ok(descendants(packageHost).some(node => node.tagName === "DETAILS" && node.open &&
  byText(node, "summary", "Exact installation binding")));

// Overlapping action responses are observations of different points in time,
// including within the same manifest revision. Re-read after both settle.
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

function actionRefusal(next, detail) {
  return Object.assign(new Error(detail), {
    body: { refusal: { detail }, dependency_status: next },
  });
}

const originalFetch = globalThis.fetch;
for (const { approvalFirst, revision, refused } of [true, false].flatMap(approvalFirst =>
  [4, 5].flatMap(revision => [true, false].map(refused => ({ approvalFirst, revision, refused }))))) {
  const concurrentHost = enhancedElement("section");
  const requests = [];
  const applied = [];
  const read = deferred();
  const canonical = structuredClone(projection);
  canonical.manifest.revision = revision;
  canonical.dependencies[0].installation_approval = {
    state: "current", current: [{ approval_id: "canonical-receipt" }], stale: [],
  };
  canonical.dependencies[0].evidence.next_action = "Current canonical evidence";
  let reads = 0;
  globalThis.fetch = (url, options) => {
    if (url === "/api/doc/epic_001?view=content") {
      return Promise.resolve({ ok: true, json: async () => ({ meta: { id: "epic_001" }, sha: "a".repeat(40) }) });
    }
    assert.equal(url, "/api/plan/epic_001/review-state?document_sha=" + "a".repeat(40));
    assert.equal(options.cache, "no-store");
    reads++;
    return read.promise;
  };
  DependencyReviewUi.renderInto(document, concurrentHost, projection, {
    post(path, payload) {
      const transport = deferred();
      requests.push({ path, payload, ...transport });
      return transport.promise;
    },
    onProjection: next => applied.push(next),
  });
  const retry = byText(concurrentHost, "button", "Retry verification");
  const approve = byText(concurrentHost, "button", "Approve selected installations");
  selectBinding(concurrentHost);
  retry.dispatch("click");
  assert.equal(approve.disabled, false);
  approve.dispatch("click");
  await tick();
  assert.deepEqual(requests[1].payload, {
    epic_id: "epic_001", manifest_revision: 4, entries: [{ dependency_id: "dep_tool", binding }],
  });
  const [pingRequest, approvalRequest] = requests;
  const approveResult = {
    dependency_status: canonical, approvals: [{ approval_id: "canonical-receipt" }],
    continuation: { ready: false, next_action: "Verification remains blocked." },
  };
  const completePing = () => refused
    ? pingRequest.reject(actionRefusal(projection, "Retry refused."))
    : pingRequest.resolve({ dependency_status: projection, ping: { ready: false, next_action: "Retry still blocked." } });
  if (approvalFirst) approvalRequest.resolve(approveResult);
  else completePing();
  await tick();
  assert.deepEqual(applied, []);
  assert.equal(reads, 0);
  if (approvalFirst) completePing();
  else approvalRequest.resolve(approveResult);
  await tick();
  assert.equal(reads, 1);
  assert.deepEqual(applied, []);
  const status = concurrentHost.querySelector(".dependency-review-feedback");
  assert.match(status.textContent, /Installation approval saved\. Verification remains blocked\./);
  assert.match(status.textContent, refused ? /Retry refused\./ : /Retry still blocked\./);
  read.resolve({ ok: true, json: async () => ({ work_id: "epic_001", document_sha: "a".repeat(40), meta: { software_dependency_status: canonical } }) });
  await tick();
  assert.deepEqual(applied, [canonical]);
  assert.ok(byText(concurrentHost, "p", "Current canonical evidence"));
  assert.equal(byText(concurrentHost, "button", "Approve selected installations"), undefined);
  assert.match(concurrentHost.querySelector(".dependency-review-feedback").textContent, /Installation approval saved/);
}

// Replaced and detached hosts cannot apply late success or refusal. A replay
// can acknowledge an old retry after a new request ID has already been issued.
const replayStorage = new Map();
globalThis.sessionStorage = {
  getItem: key => replayStorage.get(key) || null,
  setItem: (key, value) => replayStorage.set(key, value),
  removeItem: key => replayStorage.delete(key),
};
const replayHost = enhancedElement("section");
const replayRequests = [];
const replayApplied = [];
const replayOptions = {
  post(path, payload) {
    const transport = deferred();
    replayRequests.push({ path, payload, ...transport });
    return transport.promise;
  },
  onProjection: next => replayApplied.push(next),
};
const drawReplay = () => DependencyReviewUi.renderInto(document, replayHost, projection, replayOptions);
const clickRetry = async () => {
  byText(replayHost, "button", "Retry verification").dispatch("click");
  await tick();
};
drawReplay();
await clickRetry();
drawReplay();
await clickRetry();
assert.equal(replayRequests[0].payload.request_id, replayRequests[1].payload.request_id);
replayRequests[0].resolve({ dependency_status: projection });
await tick();
assert.deepEqual(replayApplied, []);
drawReplay();
await clickRetry();
assert.notEqual(replayRequests[2].payload.request_id, replayRequests[1].payload.request_id);
assert.equal(replayStorage.get("cascade-dependency-ping:epic_001:4"), replayRequests[2].payload.request_id);
replayRequests[1].resolve({ dependency_status: projection });
await tick();
assert.deepEqual(replayApplied, []);
assert.equal(replayStorage.get("cascade-dependency-ping:epic_001:4"), replayRequests[2].payload.request_id);
drawReplay();
await clickRetry();
assert.equal(replayRequests[3].payload.request_id, replayRequests[2].payload.request_id);
replayRequests[2].reject(actionRefusal(projection, "Obsolete refusal"));
await tick();
assert.equal(byText(replayHost, "p", "Obsolete refusal"), undefined);
replayHost.isConnected = false;
replayRequests[3].reject(actionRefusal(projection, "Detached refusal"));
await tick();
assert.deepEqual(replayApplied, []);
assert.equal(byText(replayHost, "p", "Detached refusal"), undefined);
replayHost.isConnected = true;
drawReplay();
await clickRetry();
replayHost.isConnected = false;
replayRequests[4].resolve({ dependency_status: projection });
await tick();
assert.deepEqual(replayApplied, []);
assert.equal(replayStorage.has("cascade-dependency-ping:epic_001:4"), false);
delete globalThis.sessionStorage;
globalThis.fetch = originalFetch;

// A failed canonical read retains both results and exposes a read-only retry.
// A subsequent external render fences that read just like an action response.
const refreshHost = enhancedElement("section");
const refreshRequests = [];
const refreshApplied = [];
const refreshRead = deferred();
let refreshReads = 0;
globalThis.fetch = () => {
  refreshReads++;
  return refreshReads === 1
    ? Promise.reject(new Error("read unavailable"))
    : refreshRead.promise;
};
const refreshOptions = {
  post(path, payload) {
    const transport = deferred();
    refreshRequests.push({ path, payload, ...transport });
    return transport.promise;
  },
  onProjection: next => refreshApplied.push(next),
};
DependencyReviewUi.renderInto(document, refreshHost, projection, refreshOptions);
byText(refreshHost, "button", "Retry verification").dispatch("click");
selectBinding(refreshHost);
byText(refreshHost, "button", "Approve selected installations").dispatch("click");
await tick();
refreshRequests[0].resolve({ dependency_status: projection });
refreshRequests[1].resolve({ dependency_status: projection, approvals: [{}] });
await tick();
assert.match(refreshHost.querySelector(".dependency-review-feedback").textContent, /Current dependency status could not be refreshed/);
assert.equal(byText(refreshHost, "button", "Approve selected installations").disabled, true);
byText(refreshHost, "button", "Refresh dependency status").dispatch("click");
await tick();
assert.equal(refreshReads, 2);
assert.equal(refreshRequests.length, 2);
DependencyReviewUi.renderInto(document, refreshHost, projection, refreshOptions);
refreshRead.resolve({ ok: true, json: async () => ({ meta: { software_dependency_status: projection } }) });
await tick();
assert.deepEqual(refreshApplied, []);
assert.equal(byText(refreshHost, "button", "Approve selected installations").disabled, true);
globalThis.fetch = originalFetch;

for (const outcome of ["blocked", "partial", "ready", "changed"]) {
  const uncertainHost = enhancedElement("section");
  let submissions = 0;
  const row = projection.dependencies[0];
  const approved = {
    ...row,
    status: outcome === "blocked" ? "blocked" : "ready",
    binding: outcome === "changed" ? {...binding, digest: "different"} : {...binding},
    installation_approval: {
      state: "current", current: [{approval_id: "durable-receipt"}], stale: [],
    },
  };
  const refreshed = {
    ...projection, bootstrap: null,
    status: outcome === "partial" || outcome === "blocked" ? "dependency_blocked" : "ready",
    dependencies: outcome === "partial" ? [approved, {...row, dependency_id: "other"}] : [approved],
  };
  DependencyReviewUi.renderInto(document, uncertainHost, projection, {
    post() {
      submissions++;
      throw new Error("Connection interrupted");
    },
    readReview: async () => ({meta: {software_dependency_status: refreshed}}),
  });
  selectBinding(uncertainHost);
  const submit = byText(uncertainHost, "button", "Approve selected installations");
  submit.dispatch("click");
  submit.dispatch("click");
  await tick();
  assert.equal(submissions, 1);
  const message = uncertainHost.querySelector(".dependency-review-feedback").textContent;
  if (outcome === "changed") {
    assert.match(message, /uncertain/);
    continue;
  }
  assert.match(message, /Installation approval saved/);
  assert.doesNotMatch(message, /uncertain/);
  assert.ok(descendants(uncertainHost).some(node => String(node.textContent).includes("Current approval durable-receipt")));
  if (outcome !== "blocked") assert.ok(byText(uncertainHost, "p", "Verification: ready"));
  assert.equal(!!byText(uncertainHost, "button", "Approve selected installations"), outcome === "partial");
}

console.log("dependency_review_ui_cases: ok");

const recoveryHost = enhancedElement("section");
const verified = structuredClone(projection);
verified.status = "ready";
verified.dependencies[0].status = "ready";
verified.bootstrap = { state: "ready", authorization_state: "not_required", projection_blockers: [] };
verified.dependencies[0].installation_approval = {
  state: "current", current: [{ approval_id: "saved" }], stale: [],
};
const heldRetry = deferred();
const attempts = [];
const recoveryOptions = {
  post(path, payload) {
    attempts.push({ path, payload });
    if (attempts.length === 2) return heldRetry.promise;
    return Promise.resolve({
      approvals: [{ approval_id: "saved" }], dependency_status: verified,
      continuation: { ready: true, planning_resumed: false,
        planning_status: attempts.length === 1 ? "retry_required" : "queued" },
    });
  },
};
DependencyReviewUi.renderInto(document, recoveryHost, projection, recoveryOptions);
selectBinding(recoveryHost);
byText(recoveryHost, "button", "Approve selected installations").dispatch("click");
await tick();
assert.equal(descendants(recoveryHost).filter(node => node.textContent.includes("Planning did not start")).length, 1);
DependencyReviewUi.renderInto(document, recoveryHost, verified, recoveryOptions);
byText(recoveryHost, "button", "Retry planning").dispatch("click");
await tick();
assert.deepEqual(attempts[1], attempts[0]);
DependencyReviewUi.renderInto(document, recoveryHost, verified, recoveryOptions);
assert.ok(descendants(recoveryHost).some(node => node.textContent.includes("Planning status unknown")));
assert.ok(!descendants(recoveryHost).some(node => node.textContent.includes("Planning did not start")));
byText(recoveryHost, "button", "Retry planning").dispatch("click");
await tick();
assert.deepEqual(attempts[2], attempts[0]);
assert.ok(descendants(recoveryHost).some(node => node.textContent.includes("Planning queued")));
assert.equal(byText(recoveryHost, "button", "Retry planning"), undefined);

// A superseded refusal must not resurrect recovery after queue acceptance.
heldRetry.resolve({
  approvals: [{ approval_id: "saved" }], dependency_status: verified,
  continuation: { ready: true, planning_status: "retry_required" },
});
await tick();
DependencyReviewUi.renderInto(document, recoveryHost, verified, recoveryOptions);
assert.equal(byText(recoveryHost, "button", "Retry planning"), undefined);
assert.ok(!descendants(recoveryHost).some(node => node.textContent.includes("Planning did not start")));

const lostHost = enhancedElement("section");
DependencyReviewUi.renderInto(document, lostHost, projection, {
  post() { return new Promise(() => {}); },
});
selectBinding(lostHost);
byText(lostHost, "button", "Approve selected installations").dispatch("click");
await tick();
const reopened = enhancedElement("section");
DependencyReviewUi.renderInto(document, reopened, verified, recoveryOptions);
assert.ok(descendants(reopened).some(node => node.textContent.includes("Planning status unknown")));
const changed = structuredClone(verified);
changed.manifest.revision += 1;
DependencyReviewUi.renderInto(document, reopened, changed, recoveryOptions);
assert.equal(byText(reopened, "button", "Retry planning"), undefined);
DependencyReviewUi.renderInto(document, reopened, verified, recoveryOptions);
byText(reopened, "button", "Retry planning").dispatch("click");
await tick();
assert.deepEqual(attempts[3], attempts[0]);
