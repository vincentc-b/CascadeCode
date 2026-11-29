import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../../cascade/war_room/static/war_room.js", import.meta.url), "utf8");
const start = source.indexOf("  async function confirmEpicComplete(epicId) {");
const end = source.indexOf("\n  }", start) + 4;
assert.ok(start >= 0 && end > start);
const status = { textContent: "", classList: { toggle(name, value) { status.error = value; } } };
let refreshed = false;
const context = {
  el: { epicCloseStatus: status },
  apiPost: async () => ({ body: { ok: false, reason: "child_repair_verification_pending", blocker_ids: ["feat_055_003"] } }),
  EPIC_CLOSE_DEADLINE_MS: 60000,
  refreshBoard: async () => { refreshed = true; },
};
vm.createContext(context);
vm.runInContext(source.slice(start, end), context);
await context.confirmEpicComplete("epic_055");
assert.match(status.textContent, /independent child repair verification pending: feat_055_003/);
assert.equal(status.error, true);
assert.equal(refreshed, true);
