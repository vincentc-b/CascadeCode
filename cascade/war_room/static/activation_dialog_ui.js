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

    async function open(workId) {
      options.status.textContent = "Reading fresh provider inventory…";
      if (!dialog.open) dialog.showModal();
      try {
        inventory = await options.apiGet(INVENTORY_PATH + "?work_id=" + encodeURIComponent(workId));
        renderProvider();
        options.status.textContent = inventory.legacy_replacement_required
          ? "The saved legacy provider is unavailable. Explicitly choose and confirm a replacement."
          : inventory.providers.length
          ? "Review every role and explicitly confirm this selection."
          : "No provider is ready. Resolve the listed mapping or availability refusal and reopen.";
      } catch (err) {
        options.status.textContent = err.message || String(err);
      }
    }

    function renderProvider() {
      options.provider.replaceChildren();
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
      if (!provider) return;
      ROLES.forEach(function (role) {
        const label = document.createElement("label");
        label.textContent = role.replaceAll("_", " ");
        const select = document.createElement("select");
        select.dataset.role = role;
        provider.models.forEach(function (model) {
          const opt = document.createElement("option");
          opt.value = model.id;
          opt.textContent = model.display_name + " · " + model.size;
          opt.selected = provider.defaults.models[role] === model.id;
          select.appendChild(opt);
        });
        const reasoning = document.createElement("select");
        reasoning.dataset.reasoningRole = role;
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
          const selections = Array.from(options.roles.querySelectorAll("select[data-role]"));
          const supportsFlex = selections.every(function (node) {
            const chosen = provider.models.find(function (model) { return model.id === node.value; });
            return chosen && chosen.supports_flex_mode;
          });
          options.flex.disabled = !provider.supports_flex_mode || !supportsFlex;
          if (options.flex.disabled) options.flex.checked = false;
        }
        select.addEventListener("change", updateReasoning);
        updateReasoning();
        label.append(select, reasoning);
        options.roles.appendChild(label);
      });
      options.flex.checked = !!provider.defaults.flex_mode;
      options.flex.disabled = !provider.supports_flex_mode;
      options.submit.disabled = false;
    }

    async function refreshAfterRefusal(refusal) {
      options.status.textContent = refusal.message + " Refreshing activation choices…";
      inventory = (await options.apiPost(REFRESH_PATH, { work_id: inventory.work_id })).body;
      renderProvider();
      options.status.textContent = refusal.message + " Review the refreshed choices and confirm again.";
    }

    options.provider.addEventListener("change", renderRoles);
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      if (!inventory) return;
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
        })).body;
        if (!result.ok) {
          await refreshAfterRefusal(result.refusal);
          return;
        }
        options.status.textContent = "Selection confirmed and ready for activation.";
        if (options.onConfirmed) options.onConfirmed(result.selection);
      } catch (err) {
        const refusal = err.body && err.body.refusal;
        if (refusal) {
          await refreshAfterRefusal(refusal);
        } else {
          options.status.textContent = err.message || String(err);
        }
      } finally { options.submit.disabled = false; }
    });
    return { open: open };
  }
  return { ROLES: ROLES, ACTIVATION_PATH: ACTIVATION_PATH, INVENTORY_PATH: INVENTORY_PATH, REFRESH_PATH: REFRESH_PATH, mount: mount };
});
