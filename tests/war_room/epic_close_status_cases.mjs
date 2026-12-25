import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../../cascade/war_room/static/war_room.js", import.meta.url), "utf8");
const start = source.indexOf("  async function confirmEpicComplete(epicId, receipt) {");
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

let posts = 0;
let observations = 0;
Object.assign(context, {
  watchingClose: null, streamedClose: null, boardEvents: null,
  setTimeout: callback => callback(),
  apiPost: async (path, payload) => {
    assert.equal(payload.background, true);
    posts++;
    return {body: {running: true, job: "one"}};
  },
  apiGet: async path => {
    assert.equal(path, "/api/local-changes?close=one");
    if (++observations === 1) throw {status: 503};
    return observations === 2 ? {running: true} : {ok: true};
  },
});
await context.confirmEpicComplete("epic_065");
assert.equal(posts, 1);
assert.equal(observations, 3);
assert.equal(status.textContent, "Closed epic_065.");
assert.equal(context.watchingClose, null);

// A connected stream wakes the waiter. There is no receipt read while active.
Object.assign(context, {
  streamedClose: "one", boardEvents: {readyState: 1}, wakeClose: null,
  setTimeout, clearTimeout,
});
const pending = context.confirmEpicComplete("epic_065", {running: true, job: "one"});
assert.equal(observations, 3);
context.streamedClose = null;
context.wakeClose();
await pending;
assert.equal(observations, 4);
assert.equal(posts, 1);
assert.equal(status.textContent, "Closed epic_065.");
