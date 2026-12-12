import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ui = require("../../cascade/war_room/static/activation_dialog_ui.js");
assert.deepEqual(ui.ROLES, ["epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"]);
assert.equal(ui.ACTIVATION_PATH, "/api/activate_epic");
assert.equal(ui.INVENTORY_PATH, "/api/brief/inventory");
assert.equal(ui.REFRESH_PATH, "/api/brief/inventory/refresh");
assert.equal(typeof ui.mount, "function");

// A small DOM fixture with native select default-selection semantics.
function element(tag) {
  const listeners = {};
  let value;
  return {
    tag, dataset: {}, children: [], checked: false, disabled: false,
    get value() {
      if (tag === "select") return value ?? (this.children.find(c => c.selected) || this.children[0])?.value ?? "";
      return value ?? "";
    },
    set value(v) { value = v; },
    appendChild(child) { this.children.push(child); },
    append(...children) { this.children.push(...children); },
    replaceChildren() { this.children = []; value = undefined; },
    addEventListener(type, fn) { listeners[type] = fn; },
    async fire(type) { await listeners[type]?.({ preventDefault() {} }); },
    querySelectorAll(selector) {
      const key = selector === "select[data-role]" ? "role" : "reasoningRole";
      return this.children.flatMap(c => c.children).filter(c => c.tag === "select" && c.dataset[key]);
    },
    showModal() { this.open = true; },
  };
}
globalThis.document = { createElement: element };
const defaults = {
  models: Object.fromEntries(ui.ROLES.map(role => [role, "flex-model"])),
  reasoning: Object.fromEntries(ui.ROLES.map(role => [role, "high"])),
  flex_mode: true,
};
const capable = {
  id: "capable", display_name: "Capable", supports_flex_mode: true, defaults,
  models: [
    { id: "flex-model", display_name: "Flex Model", size: null, supports_flex_mode: true,
      reasoning: { override_levels: ["high"], default_only: false } },
    { id: "standard", display_name: "Standard", size: "medium", supports_flex_mode: false },
  ],
};
const standardOnly = {
  ...capable, id: "codex", display_name: "Codex", supports_flex_mode: false,
  defaults: { ...defaults, flex_mode: false },
};
const mixed = {
  ...capable, id: "mixed",
  defaults: { ...defaults, models: { ...defaults.models, swe: "standard" } },
};
const options = Object.fromEntries(["dialog", "form", "status", "roles", "flex", "flexNote", "submit"].map(k => [k, element(k)]));
options.provider = element("select");
options.apiGet = async () => ({ document_revision: "revision", providers: [capable, standardOnly, mixed] });
let posted;
let confirmed = 0;
options.onConfirmed = () => { confirmed++; };
options.apiPost = async (_path, body) => { posted = body; return { body: { ok: true } }; };
const dialog = ui.mount(options);
await dialog.open("epic_001");
const models = options.roles.querySelectorAll("select[data-role]");
assert.equal(models[0].children[0].textContent, "Flex Model");
assert.equal(models[0].children[1].textContent, "Standard · medium");
assert.equal(options.roles.querySelectorAll("select[data-reasoning-role]")[0].value, "high");
assert.equal(options.flex.disabled, false);
assert.equal(options.flex.checked, true);
models.at(-1).value = "standard";
await models.at(-1).fire("change");
assert.equal(options.flex.disabled, true);
assert.equal(options.flex.checked, false);
assert.match(options.flexNote.textContent, /swe/);
models.at(-1).value = "flex-model";
await models.at(-1).fire("change");
assert.equal(options.flex.disabled, false);
options.flex.checked = true;
await options.form.fire("submit");
assert.equal(posted.flex_mode, true);
assert.equal(confirmed, 1);
options.apiPost = async () => ({ body: { ok: false, reason: "unmet_deps" } });
await options.form.fire("submit");
assert.match(options.status.textContent, /unmet_deps/);
assert.equal(confirmed, 1);
options.provider.value = "codex";
await options.provider.fire("change");
assert.equal(options.flex.disabled, true);
assert.equal(options.flex.checked, false);
assert.match(options.flexNote.textContent, /not advertised/);
assert.equal(options.roles.querySelectorAll("select[data-role]").length, 5);
assert.equal(options.submit.disabled, false);
options.apiPost = async (_path, body) => { posted = body; return { body: { ok: true } }; };
await options.form.fire("submit");
assert.equal(posted.provider, "codex");
assert.equal(posted.flex_mode, false);
options.provider.value = "mixed";
await options.provider.fire("change");
assert.equal(options.flex.disabled, true);
assert.equal(options.flex.checked, false);


// An unavailable configuration is actionable, and stale controls never remain visible.
options.apiGet = async () => ({ document_revision: "revision", providers: [],
  refusals: [{ provider: "codex", message: "No configured model mapping exists" }],
  unavailable_providers: ["cursor"] });
await dialog.open("epic_002");
assert.equal(options.provider.disabled, true);
assert.equal(options.provider.children.length, 0);
assert.equal(options.roles.children.length, 0);
assert.equal(options.submit.disabled, true);
assert.match(options.status.textContent, /codex: No configured model mapping exists/);
assert.match(options.status.textContent, /Unavailable: cursor/);
options.apiGet = async () => ({ document_revision: "revision", providers: [capable] });
await dialog.open("epic_002");
assert.equal(options.provider.disabled, false);
assert.equal(options.roles.querySelectorAll("select[data-role]").length, 5);
assert.equal(options.submit.disabled, false);
