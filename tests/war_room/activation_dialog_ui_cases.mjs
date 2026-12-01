import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ui = require("../../cascade/war_room/static/activation_dialog_ui.js");
assert.deepEqual(ui.ROLES, ["epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"]);
assert.equal(ui.ACTIVATION_PATH, "/api/activate_epic");
assert.equal(ui.INVENTORY_PATH, "/api/brief/inventory");
assert.equal(ui.REFRESH_PATH, "/api/brief/inventory/refresh");
assert.equal(typeof ui.mount, "function");
