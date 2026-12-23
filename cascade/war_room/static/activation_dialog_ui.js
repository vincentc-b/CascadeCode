(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.ActivationDialogUi = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  const ROLES = ["epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"];
  const ACTIVATION_PATH = "/api/activate_epic";
  const INVENTORY_PATH = "/api/brief/inventory";
  const REFRESH_PATH = "/api/brief/inventory/refresh";

  function mount(options) {
    const dialog = options.dialog;
    const form = options.form;
    let inventory = null;

    function readinessMessage() {
      if (!inventory.providers.length) {
        const details = (inventory.refusals || []).map(function (refusal) {
          return refusal.provider + ": " + refusal.message;
        });
        if ((inventory.unavailable_providers || []).length) {
          details.push("Unavailable: " + inventory.unavailable_providers.join(", "));
        }
        return "No provider is ready." + (details.length ? " " + details.join("; ") : " Refresh inventory and check provider configuration.");
      }
      if (!inventory.document_revision) return "The Epic document revision is unavailable. Activation cannot be confirmed.";
      if (inventory.legacy_replacement_required) return "The saved legacy provider is unavailable. Explicitly choose and confirm a replacement.";
      return "Review every role and explicitly confirm this selection.";
    }

    async function open(workId) {
      inventory = null;
      options.provider.replaceChildren();
      options.provider.disabled = true;
      options.roles.replaceChildren();
      options.flex.checked = false;
      options.flex.disabled = true;
      if (options.flexNote) options.flexNote.textContent = "";
      options.submit.disabled = true;
      options.status.textContent = "Reading fresh provider inventory…";
      if (!dialog.open) dialog.showModal();
      try {
        inventory = await options.apiGet(INVENTORY_PATH + "?work_id=" + encodeURIComponent(workId));
        renderProvider();
        options.status.textContent = readinessMessage();
      } catch (err) {
        options.status.textContent = err.message || String(err);
      }
    }

    function renderProvider() {
      options.provider.replaceChildren();
      options.provider.disabled = !inventory.providers.length;
      inventory.providers.forEach(function (provider) {
        const opt = document.createElement("option");
        opt.value = provider.id;
        opt.textContent = provider.display_name;
        options.provider.appendChild(opt);
      });
      renderRoles();
    }

    function renderRoles() {
      options.roles.replaceChildren();
      const provider = inventory && inventory.providers.find(function (item) {
        return item.id === options.provider.value;
      });
      options.flex.checked = false;
      options.flex.disabled = true;
      options.submit.disabled = true;
      if (options.flexNote) options.flexNote.textContent = "";
      if (!provider) return;
      function updateFlex() {
        const selections = Array.from(options.roles.querySelectorAll("select[data-role]"));
        const unsupported = selections.filter(function (node) {
          const chosen = provider.models.find(function (model) { return model.id === node.value; });
          return !chosen || chosen.supports_flex_mode !== true;
        });
        options.flex.disabled = provider.supports_flex_mode !== true
          || selections.length !== ROLES.length || unsupported.length > 0;
        if (options.flex.disabled) options.flex.checked = false;
        if (options.flexNote) {
          options.flexNote.textContent = provider.supports_flex_mode !== true
            ? "Flex mode is not advertised by this provider."
            : unsupported.length
            ? "Flex mode requires supported models for every role. Unavailable for: "
              + unsupported.map(function (node) { return node.dataset.role.replaceAll("_", " "); }).join(", ") + "."
            : "";
        }
      }
      ROLES.forEach(function (role) {
        const label = document.createElement("label");
        label.textContent = role.replaceAll("_", " ");
        const select = document.createElement("select");
        select.dataset.role = role;
        select.setAttribute?.("aria-label", role.replaceAll("_", " ") + " model");
        provider.models.forEach(function (model) {
          const opt = document.createElement("option");
          opt.value = model.id;
          opt.textContent = (model.display_name || model.id) + (model.size ? " · " + model.size : "");
          opt.selected = provider.defaults.models[role] === model.id;
          select.appendChild(opt);
        });
        const reasoning = document.createElement("select");
        reasoning.dataset.reasoningRole = role;
        reasoning.setAttribute?.("aria-label", role.replaceAll("_", " ") + " reasoning");
        const selectedModel = function () { return provider.models.find(function (m) { return m.id === select.value; }); };
        function updateReasoning() {
          reasoning.replaceChildren();
          const capability = selectedModel() && selectedModel().reasoning;
          const levels = capability ? capability.override_levels : [];
          [""].concat(levels).forEach(function (level) {
            const opt = document.createElement("option"); opt.value = level;
            opt.textContent = level || (capability ? "Provider default" : "No reasoning override");
            opt.selected = provider.defaults.reasoning[role] === level;
            reasoning.appendChild(opt);
          });
          reasoning.disabled = !capability || capability.default_only;
        }
        select.addEventListener("change", function () {
          updateReasoning();
          updateFlex();
        });
        updateReasoning();
        label.append(select, reasoning);
        options.roles.appendChild(label);
      });
      options.flex.checked = !!provider.defaults.flex_mode;
      updateFlex();
      options.submit.disabled = !inventory.document_revision;
    }

    async function refreshAfterRefusal(refusal) {
      options.status.textContent = refusal.message + " Refreshing activation choices…";
      inventory = (await options.apiPost(REFRESH_PATH, { work_id: inventory.work_id })).body;
      renderProvider();
      options.status.textContent = refusal.message + " " + readinessMessage();
    }

    options.provider.addEventListener("change", renderRoles);
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      if (!inventory || options.submit.disabled) return;
      options.status.textContent = "Confirming activation…";
      options.status.tabIndex = -1;
      if (document.activeElement === options.submit) options.status.focus();
      options.submit.disabled = true;
      const models = {}, reasoning = {};
      options.roles.querySelectorAll("select[data-role]").forEach(function (node) { models[node.dataset.role] = node.value; });
      options.roles.querySelectorAll("select[data-reasoning-role]").forEach(function (node) {
        reasoning[node.dataset.reasoningRole] = node.value;
      });
      try {
        const result = (await options.apiPost(ACTIVATION_PATH, {
          work_id: inventory.work_id,
          document_revision: inventory.document_revision,
          inventory_identity: inventory.inventory_identity,
          configuration_identity: inventory.configuration_identity,
          provider: options.provider.value,
          models: models,
          reasoning: reasoning,
          flex_mode: options.flex.checked,
        }, 120000)).body;
        if (!result.ok) {
          if (result.refusal) await refreshAfterRefusal(result.refusal);
          else options.status.textContent = result.message || result.error || ("Activation failed: " + (result.reason || "unknown"));
          return;
        }
        options.status.textContent = "Team activated.";
        if (options.onConfirmed) options.onConfirmed(result.selection);
      } catch (err) {
        const refusal = err.body && err.body.refusal;
        if (refusal) {
          try { await refreshAfterRefusal(refusal); } catch (refreshError) {
            options.status.textContent = refusal.message + " Refresh failed: " + (refreshError.message || String(refreshError));
          }
        } else {
          options.status.textContent = err.message || String(err);
        }
      } finally { options.submit.disabled = !inventory || !inventory.document_revision || !options.provider.value; }
    });
    return { open: open };
  }
  return { ROLES: ROLES, ACTIVATION_PATH: ACTIVATION_PATH, INVENTORY_PATH: INVENTORY_PATH, REFRESH_PATH: REFRESH_PATH, mount: mount };
});
