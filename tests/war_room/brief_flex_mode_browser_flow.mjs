/** Focused provider-neutral preference flow against a live War Room server. */

import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const repoRoot = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const BriefDefaultsUi = require(join(repoRoot, "cascade/war_room/static/brief_defaults_ui.js"));
const base = process.env.WAR_ROOM_BASE;
assert.ok(base, "WAR_ROOM_BASE is required");

async function get(path) {
  const response = await fetch(`${base}${path}`);
  const body = await response.text();
  assert.equal(response.status, 200, body);
  return JSON.parse(body);
}

async function post(path, payload) {
  const response = await fetch(`${base}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.text();
  assert.equal(response.status, 201, body);
  return JSON.parse(body);
}

const template = await get("/api/brief/template");
assert.equal("provider" in template, false);
assert.equal("models" in template, false);
let selection = BriefDefaultsUi.initialPreferences(template);
assert.equal(BriefDefaultsUi.validPreferences(selection), true);
selection.model_preferences.swe = { size: "small", reasoning: "ultra" };
selection.flex_preference = false;

const submitted = BriefDefaultsUi.buildPreferencePayload({
  title: "Neutral preference system test",
  intent: "Exercise the neutral preference editor flow.",
  success_criteria: "The persisted preferences follow the UI selection.",
  constraints: "",
}, selection);
assert.equal("provider" in submitted, false);
assert.equal(submitted.model_preferences.swe.size, "small");
const created = await post("/api/briefs", submitted);

const reopened = await get(`/api/brief/template?epic_id=${encodeURIComponent(created.epic_id)}`);
selection = BriefDefaultsUi.initialPreferences(reopened);
assert.equal(selection.model_preferences.swe.size, "small");
assert.equal(selection.model_preferences.swe.reasoning, "ultra");
assert.equal(selection.flex_preference, false);

console.log("brief_neutral_preferences_browser_flow: ok");
