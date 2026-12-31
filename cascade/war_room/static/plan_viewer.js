// Vendored: marked 12.0.2, mermaid 10.9.3 (see static/vendor/)
(function (root, factory) {
  const api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.PlanViewer = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var MERMAID_FENCE_RE = /^```\s*mermaid\s*\n([\s\S]*?)^```\s*$/gm;
  var WORK_ID_FROM_PATH_RE = /^((?:epic|feat|task)_\d+)/;

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  var ALLOWED_URL_SCHEME_RE = /^(https?|mailto):/i;

  function safeUrl(href) {
    if (href == null || href === "") {
      return null;
    }
    var trimmed = String(href).trim();
    if (trimmed === "") {
      return null;
    }
    if (trimmed.charAt(0) === "#") {
      return trimmed;
    }
    if (trimmed.charAt(0) === "/") {
      return trimmed;
    }
    var schemeMatch = /^([a-z][a-z0-9+.-]*):/i.exec(trimmed);
    if (!schemeMatch) {
      return trimmed;
    }
    if (ALLOWED_URL_SCHEME_RE.test(trimmed)) {
      return trimmed;
    }
    return null;
  }

  function findMermaidFences(markdown) {
    var fences = [];
    if (markdown == null || markdown === "") {
      return fences;
    }
    var re = new RegExp(MERMAID_FENCE_RE.source, MERMAID_FENCE_RE.flags);
    var match;
    while ((match = re.exec(markdown)) !== null) {
      fences.push({
        start: match.index,
        content: match[1].replace(/\n$/, ""),
      });
    }
    return fences;
  }

  function workIdFromDocHref(href) {
    if (href == null || href === "") {
      return null;
    }
    var trimmed = String(href).trim();
    if (/^(https?:|mailto:|#|\/)/i.test(trimmed)) {
      return null;
    }
    var base = trimmed.split(/[/\\]/).pop() || "";
    var withoutExt = base.replace(/\.md$/i, "");
    var m = WORK_ID_FROM_PATH_RE.exec(withoutExt);
    return m ? m[1] : null;
  }

  function planHrefFromRelative(href) {
    var workId = workIdFromDocHref(href);
    return workId ? "/plan/" + workId : null;
  }

  function rewriteWorkDocLinks(html) {
    if (html == null || html === "") {
      return html;
    }
    return String(html).replace(
      /<a\b([^>]*?)\bhref=(["'])(.*?)\2([^>]*)>/gi,
      function (full, before, quote, href, after) {
        var planHref = planHrefFromRelative(href);
        if (!planHref) {
          return full;
        }
        return "<a" + before + "href=" + quote + planHref + quote + after + ">";
      }
    );
  }

  function offsetToSourceLine(body, offset) {
    var line = 1;
    for (var i = 0; i < offset && i < body.length; i += 1) {
      if (body.charCodeAt(i) === 10) {
        line += 1;
      }
    }
    return line;
  }

  function blockLineNumbersForBody(body) {
    var text = body != null ? String(body) : "";
    if (typeof marked === "undefined") {
      return [];
    }
    var tokens = marked.lexer(text);
    var offset = 0;
    var lines = [];
    for (var i = 0; i < tokens.length; i += 1) {
      var tok = tokens[i];
      var raw = tok.raw || "";
      if (tok.type === "space") {
        offset += raw.length;
        continue;
      }
      lines.push(offsetToSourceLine(text, offset));
      offset += raw.length;
    }
    return lines;
  }

  function dataSrcLineAttr(line) {
    return line != null ? ' data-src-line="' + line + '"' : "";
  }

  var SECTION_SLUG_NON = /[^a-z0-9]+/g;

  function sectionSlug(heading) {
    var slug = String(heading != null ? heading : "")
      .trim()
      .toLowerCase()
      .replace(SECTION_SLUG_NON, "-")
      .replace(/^-+|-+$/g, "");
    return slug;
  }

  function blockSourceRangesForBody(body) {
    var text = body != null ? String(body) : "";
    if (typeof marked === "undefined") {
      return [];
    }
    var tokens = marked.lexer(text);
    var offset = 0;
    var ranges = [];
    for (var i = 0; i < tokens.length; i += 1) {
      var tok = tokens[i];
      var raw = tok.raw || "";
      if (tok.type === "space") {
        offset += raw.length;
        continue;
      }
      var startLine = offsetToSourceLine(text, offset);
      var endOffset = offset + raw.length;
      var endLine = offsetToSourceLine(text, Math.max(offset, endOffset - 1));
      ranges.push({ lineStart: startLine, lineEnd: endLine });
      offset = endOffset;
    }
    return ranges;
  }

  function headingIndexForBody(body) {
    var lines = String(body != null ? body : "").split("\n");
    var headings = [];
    var firstH2Line = null;
    for (var i = 0; i < lines.length; i += 1) {
      var match = /^(#{1,6})\s+(.+?)\s*$/.exec(lines[i]);
      if (!match) {
        continue;
      }
      var level = match[1].length;
      var title = match[2];
      var lineNum = i + 1;
      if (level >= 2 && firstH2Line === null) {
        firstH2Line = lineNum;
      }
      headings.push({ line: lineNum, level: level, title: title, slug: sectionSlug(title) });
    }
    return { headings: headings, firstH2Line: firstH2Line };
  }

  function sectionForSourceLine(body, line) {
    var idx = headingIndexForBody(body);
    var headings = idx.headings;
    var firstH2 = idx.firstH2Line;
    var lineNum = line != null ? line : 1;
    var h1 = null;
    var nearestH2Plus = null;
    for (var i = 0; i < headings.length; i += 1) {
      var h = headings[i];
      if (h.line > lineNum) {
        break;
      }
      if (h.level === 1) {
        h1 = h;
      }
      if (h.level >= 2) {
        nearestH2Plus = h;
      }
    }
    if (firstH2 !== null && lineNum < firstH2) {
      if (h1 && h1.slug) {
        return h1.slug;
      }
      return "general";
    }
    if (nearestH2Plus && nearestH2Plus.slug) {
      return nearestH2Plus.slug;
    }
    if (h1 && h1.slug) {
      return h1.slug;
    }
    return "general";
  }

  function lineRangeForSectionSlug(body, slug) {
    var want = String(slug != null ? slug : "");
    if (!want) {
      return null;
    }
    var lines = String(body != null ? body : "").split("\n");
    var idx = headingIndexForBody(body);
    var headings = idx.headings;
    for (var i = 0; i < headings.length; i += 1) {
      var h = headings[i];
      if (h.level < 2 || h.slug !== want) {
        continue;
      }
      var startLine = h.line;
      var endLine = lines.length;
      for (var j = i + 1; j < headings.length; j += 1) {
        if (headings[j].level <= h.level) {
          endLine = headings[j].line - 1;
          break;
        }
      }
      return { headingLine: h.line, startLine: startLine, endLine: endLine };
    }
    return null;
  }

  function isSectionThread(body, section) {
    return lineRangeForSectionSlug(body, section) != null;
  }

  function findAnchorLineInRange(body, anchor, startLine, endLine) {
    if (anchor == null || String(anchor).trim() === "") {
      return null;
    }
    var lines = String(body != null ? body : "").split("\n");
    var start = Math.max(1, startLine || 1);
    var end = Math.min(lines.length, endLine != null ? endLine : lines.length);
    if (start > end) {
      return null;
    }
    var chunk = lines.slice(start - 1, end).join("\n");
    var needle = String(anchor);
    var pos = chunk.indexOf(needle);
    if (pos === -1) {
      return null;
    }
    var before = chunk.slice(0, pos);
    return start + before.split("\n").length - 1;
  }

  function blockStartLineForSourceLine(body, line) {
    var lineNum = line != null ? line : 1;
    var ranges = blockSourceRangesForBody(body);
    for (var i = 0; i < ranges.length; i += 1) {
      if (lineNum >= ranges[i].lineStart && lineNum <= ranges[i].lineEnd) {
        return ranges[i].lineStart;
      }
    }
    var best = null;
    for (var j = 0; j < ranges.length; j += 1) {
      if (ranges[j].lineStart <= lineNum) {
        best = ranges[j].lineStart;
      }
    }
    return best != null ? best : lineNum;
  }

  function placementForRootThread(root, body, currentSha) {
    var storedLine = root && root.line_start != null ? root.line_start : 1;
    var threadSha = root && root.doc_sha != null ? String(root.doc_sha) : "";
    var current = currentSha != null ? String(currentSha) : "";
    if (threadSha !== "" && threadSha === current) {
      return { gutterLine: storedLine, outdated: false };
    }
    var anchor = root && root.anchor;
    var section = root && root.section != null ? root.section : "";
    var lines = String(body != null ? body : "").split("\n");
    var sectionRange = lineRangeForSectionSlug(body, section);
    if (sectionRange) {
      var inSection = findAnchorLineInRange(
        body,
        anchor,
        sectionRange.startLine,
        sectionRange.endLine
      );
      if (inSection != null) {
        return { gutterLine: inSection, outdated: false };
      }
      return { gutterLine: sectionRange.headingLine, outdated: true };
    }
    var inDoc = findAnchorLineInRange(body, anchor, 1, lines.length);
    if (inDoc != null) {
      return { gutterLine: inDoc, outdated: false };
    }
    return { gutterLine: 1, outdated: true };
  }

  function lineEndForBlockStart(body, lineStart) {
    var ranges = blockSourceRangesForBody(body);
    for (var i = 0; i < ranges.length; i += 1) {
      if (ranges[i].lineStart === lineStart) {
        return ranges[i].lineEnd;
      }
    }
    return lineStart;
  }

  function snippetFromLines(body, lineStart, lineEnd, maxLen) {
    var lines = String(body != null ? body : "").split("\n");
    var start = Math.max(1, lineStart || 1);
    var end = Math.min(lines.length, lineEnd || start);
    var chunk = lines.slice(start - 1, end).join("\n").trim();
    var limit = maxLen != null ? maxLen : 120;
    if (chunk.length > limit) {
      chunk = chunk.slice(0, limit);
    }
    return chunk;
  }

  function rootCommentPayload(workId, text, target, docSha, blocking) {
    return {
      doc_id: workId,
      section: target && target.section ? target.section : "general",
      body: text,
      line_start: target && target.line_start != null ? target.line_start : null,
      line_end: target && target.line_end != null ? target.line_end : null,
      anchor: target && target.anchor ? target.anchor : null,
      doc_sha: docSha || null,
      blocking: !!blocking,
    };
  }

  function srcLineFromDomNode(node, bodyEl) {
    var el = node && node.nodeType === 1 ? node : node && node.parentElement;
    while (el && el !== bodyEl) {
      if (el.getAttribute && el.hasAttribute("data-src-line")) {
        var parsed = parseInt(el.getAttribute("data-src-line"), 10);
        return Number.isFinite(parsed) ? parsed : null;
      }
      el = el.parentElement;
    }
    return null;
  }

  function buildMarkedParseOptions(body) {
    if (typeof marked === "undefined") {
      return null;
    }
    var text = body != null ? String(body) : "";
    var defaultRenderer = new marked.Renderer();
    var blockLines = blockLineNumbersForBody(text);
    var blockIndex = 0;

    function takeBlockLine() {
      if (blockIndex >= blockLines.length) {
        return null;
      }
      var line = blockLines[blockIndex];
      blockIndex += 1;
      return line;
    }

    var renderer = new marked.Renderer();
    renderer.html = function (rawText) {
      return escapeHtml(rawText);
    };
    renderer.link = function (href, title, linkText) {
      var safe = safeUrl(href);
      if (!safe) {
        return escapeHtml(linkText);
      }
      var out = '<a href="' + escapeHtml(safe) + '"';
      if (title) {
        out += ' title="' + escapeHtml(title) + '"';
      }
      return out + ">" + linkText + "</a>";
    };
    renderer.image = function (href, title, altText) {
      var safe = safeUrl(href);
      if (!safe) {
        return escapeHtml(altText || "");
      }
      var out = '<img src="' + escapeHtml(safe) + '" alt="' + escapeHtml(altText || "") + '"';
      if (title) {
        out += ' title="' + escapeHtml(title) + '"';
      }
      return out + ">";
    };
    renderer.code = function (codeText, lang) {
      var line = takeBlockLine();
      var language = (lang || "").trim().toLowerCase();
      if (language === "mermaid") {
        return (
          '<div class="mermaid"' +
          dataSrcLineAttr(line) +
          ">" +
          escapeHtml(codeText) +
          "</div>\n"
        );
      }
      var langAttr = language ? ' class="language-' + escapeHtml(language) + '"' : "";
      return (
        "<pre" +
        dataSrcLineAttr(line) +
        "><code" +
        langAttr +
        ">" +
        escapeHtml(codeText) +
        "</code></pre>\n"
      );
    };
    renderer.heading = function (headingText, level) {
      var line = takeBlockLine();
      return (
        "<h" +
        level +
        dataSrcLineAttr(line) +
        ">" +
        headingText +
        "</h" +
        level +
        ">\n"
      );
    };
    renderer.paragraph = function (paragraphText) {
      var line = takeBlockLine();
      return "<p" + dataSrcLineAttr(line) + ">" + paragraphText + "</p>\n";
    };
    renderer.table = function (header, tableBody) {
      var line = takeBlockLine();
      return defaultRenderer.table
        .call(this, header, tableBody)
        .replace(/^<table>/, "<table" + dataSrcLineAttr(line) + ">");
    };
    renderer.blockquote = function (quote) {
      var line = takeBlockLine();
      return "<blockquote" + dataSrcLineAttr(line) + ">\n" + quote + "</blockquote>\n";
    };
    renderer.list = function (listBody, ordered, start) {
      var line = takeBlockLine();
      var tag = ordered ? "ol" : "ul";
      var startAttr =
        ordered && start !== "" && start != null && start !== 1 ? ' start="' + start + '"' : "";
      return (
        "<" +
        tag +
        dataSrcLineAttr(line) +
        startAttr +
        ">\n" +
        listBody +
        "</" +
        tag +
        ">\n"
      );
    };
    renderer.hr = function () {
      var line = takeBlockLine();
      return "<hr" + dataSrcLineAttr(line) + ">\n";
    };
    return { gfm: true, breaks: false, renderer: renderer };
  }

  function markdownToHtml(body) {
    var options = buildMarkedParseOptions(body);
    if (!options) {
      return null;
    }
    return marked.parse(body != null ? String(body) : "", options);
  }

  function mermaidNodeHasDiagram(node) {
    return !!(node && node.querySelector && node.querySelector("svg"));
  }

  function mermaidNodeToPre(node) {
    if (mermaidNodeHasDiagram(node)) {
      return;
    }
    var pre = document.createElement("pre");
    if (node.getAttribute) {
      var srcLine = node.getAttribute("data-src-line");
      if (srcLine != null && srcLine !== "") {
        pre.setAttribute("data-src-line", srcLine);
      }
    }
    var code = document.createElement("code");
    code.textContent = node.textContent || "";
    pre.appendChild(code);
    if (node.parentNode) {
      node.parentNode.replaceChild(pre, node);
    }
  }

  function fallbackAllMermaid(container) {
    if (!container || !container.querySelectorAll) {
      return;
    }
    var nodes = container.querySelectorAll(".mermaid");
    for (var i = 0; i < nodes.length; i += 1) {
      mermaidNodeToPre(nodes[i]);
    }
  }

  var PAGE_LOAD_MS = 10000;
  var PLAN_DOCUMENT_MS = 50000;
  var LIFECYCLE_ACTION_MS = 120000;
  var MERMAID_SCRIPT_SRC = "/static/vendor/mermaid.min.js";
  var mermaidLoadPromise = null;

  function withDeadline(work, ms) {
    var limit = ms == null ? PAGE_LOAD_MS : ms;
    return new Promise(function (resolve, reject) {
      var timer = setTimeout(function () {
        var err = new Error("Timed out after 10s");
        err.name = "TimeoutError";
        reject(err);
      }, limit);
      Promise.resolve(work).then(
        function (value) {
          clearTimeout(timer);
          resolve(value);
        },
        function (err) {
          clearTimeout(timer);
          reject(err);
        }
      );
    });
  }

  function pageLoadSignal(ms) {
    var timeout = ms || PAGE_LOAD_MS;
    if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
      return AbortSignal.timeout(timeout);
    }
    var controller = new AbortController();
    setTimeout(function () {
      controller.abort();
    }, timeout);
    return controller.signal;
  }

  function loadMermaidScript(src) {
    if (typeof mermaid !== "undefined") {
      return Promise.resolve();
    }
    if (typeof document === "undefined") {
      return Promise.resolve();
    }
    if (mermaidLoadPromise) {
      return mermaidLoadPromise;
    }
    var scriptSrc = src != null ? src : MERMAID_SCRIPT_SRC;
    mermaidLoadPromise = new Promise(function (resolve) {
      var settled = false;
      function finish() {
        if (settled) return;
        settled = true;
        resolve();
      }
      var script = document.createElement("script");
      script.src = scriptSrc;
      script.onload = finish;
      script.onerror = finish;
      setTimeout(finish, PAGE_LOAD_MS);
      document.head.appendChild(script);
    });
    return mermaidLoadPromise;
  }

  function runMermaidDiagrams(container, timeoutMs) {
    var limit = timeoutMs != null ? timeoutMs : PAGE_LOAD_MS;
    if (!container) {
      return Promise.resolve();
    }
    if (typeof mermaid === "undefined") {
      fallbackAllMermaid(container);
      return Promise.resolve();
    }
    var nodes = container.querySelectorAll(".mermaid");
    if (!nodes.length) {
      return Promise.resolve();
    }
    try {
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
    } catch (_err) {
      fallbackAllMermaid(container);
      return Promise.resolve();
    }
    var nodeList = Array.prototype.slice.call(nodes);
    // Decode HTML entities (e.g. --&gt; → -->) into text nodes so mermaid.parse
    // sees flowchart arrows, not leftover entity markup from innerHTML.
    nodeList.forEach(function (node) {
      if (!mermaidNodeHasDiagram(node)) {
        node.textContent = node.textContent || "";
      }
    });
    var runPromise;
    try {
      runPromise = mermaid.run({ nodes: nodeList });
    } catch (_err) {
      fallbackAllMermaid(container);
      return Promise.resolve();
    }
    if (!runPromise || typeof runPromise.then !== "function") {
      return Promise.resolve();
    }
    var timeoutPromise = new Promise(function (_resolve, reject) {
      setTimeout(function () {
        reject(new Error("mermaid timeout"));
      }, limit);
    });
    return Promise.race([runPromise, timeoutPromise]).catch(function () {
      nodeList.forEach(function (node) {
        if (node.parentNode) {
          mermaidNodeToPre(node);
        }
      });
    });
  }

  function renderPlanBody(bodyEl, body, options) {
    if (!bodyEl) {
      return Promise.resolve();
    }
    var html = markdownToHtml(body);
    if (html == null) {
      bodyEl.innerHTML = "";
      var pre = document.createElement("pre");
      pre.textContent = body != null ? body : "";
      bodyEl.appendChild(pre);
      return Promise.resolve();
    }
    html = rewriteWorkDocLinks(html);
    bodyEl.innerHTML = html;
    // mermaid.run measures SVG via getBoundingClientRect. A [hidden] article is
    // display:none, so the measure throws and our fallback used to replace a
    // painted diagram with the injected stylesheet text.
    bodyEl.hidden = false;
    return loadMermaidScript(options && options.mermaidScriptSrc).then(function () {
      return runMermaidDiagrams(bodyEl, options && options.mermaidTimeoutMs);
    });
  }

  function postJson(path, payload, timeoutMs, signal) {
    var request = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    };
    if (timeoutMs != null && typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
      request.signal = AbortSignal.timeout(timeoutMs);
    }
    if (signal) {
      request.signal = request.signal && AbortSignal.any ? AbortSignal.any([signal, request.signal]) : signal;
    }
    return fetch(path, request).then(function (resp) {
      return resp.text().then(function (raw) {
        var parsed;
        try {
          parsed = JSON.parse(raw);
        } catch (_e) {
          parsed = { error: raw };
        }
        if (!resp.ok) {
          var err = new Error(parsed.error || resp.statusText);
          err.status = resp.status;
          err.body = parsed;
          throw err;
        }
        return parsed;
      });
    });
  }

  function initEpicPlanReadinessChrome(workId, readiness, options) {
    options = options || {};
    var EpicPlanReadinessUi = options.EpicPlanReadinessUi || globalThis.EpicPlanReadinessUi;
    var host = document.getElementById("epic-plan-readiness-host");
    if (!host || !EpicPlanReadinessUi || !readiness) {
      return null;
    }

    host.hidden = false;
    host.replaceChildren();
    var chrome = EpicPlanReadinessUi.renderPlanReadinessBar(document, readiness, workId);
    host.appendChild(chrome.bar);

    function markApproved(body) {
      chrome.approvalConfirmed = true;
      chrome.approveButton.textContent = "Approved";
      chrome.approveButton.classList.add("approval-confirmed");
      chrome.approveButton.disabled = true;
      chrome.approveButton.setAttribute("aria-disabled", "true");
      if (chrome.disabledReasonNote) chrome.disabledReasonNote.hidden = true;
      chrome.errorElement.hidden = true;
      chrome.errorElement.textContent = "";
      if (body && body.dispatch_pending) {
        chrome.errorElement.textContent = body.message || "Approval saved; dispatch pending.";
        chrome.errorElement.hidden = false;
      }
    }

    function refreshReadiness() {
      chrome.approveButton.disabled = true;
      return options.readReview()
        .then(function (doc) {
          if (options.current && !options.current()) return;
          if (doc.meta && doc.meta.plan_approved) {
            markApproved();
          } else if (doc.plan_readiness) {
            options.reviewContext = doc.paired_review && doc.paired_review.approval_context;
            EpicPlanReadinessUi.applyReadinessToPlanBar(
              chrome,
              document,
              doc.plan_readiness,
              workId
            );
          }
        });
    }

    chrome.approveButton.addEventListener("click", function () {
      if (options.current && !options.current()) return;
      if (chrome.approveButton.disabled || chrome.approveButton.getAttribute("aria-busy") === "true") return;
      chrome.errorElement.hidden = true;
      chrome.errorElement.textContent = "";
      chrome.approveButton.disabled = true;
      chrome.approvalPending = true;
      chrome.approveButton.textContent = "Approving…";
      chrome.approveButton.setAttribute("aria-busy", "true");
      var request = { id: workId };
      if (options.reviewContext) request.review_context = options.reviewContext;
      postJson("/api/approve_epic_plan", request)
        .then(function (body) {
          if (options.current && !options.current()) return;
          if (!body || body.ok !== true) {
            throw new Error("Unexpected approval response");
          }
          markApproved(body);
        })
        .catch(function (err) {
          if (options.current && !options.current()) return;
          chrome.approvalPending = false;
          chrome.approveButton.textContent = "Approve plan";
          chrome.errorElement.textContent = err.status
            ? EpicPlanReadinessUi.staleApprovalErrorMessage(err)
            : "Approval outcome not confirmed; checking the saved plan. " + (err.message || String(err));
          chrome.errorElement.hidden = false;
          return refreshReadiness().catch(function () {
            chrome.approveButton.disabled = true;
          });
        })
        .finally(function () {
          chrome.approvalPending = false;
          chrome.approveButton.removeAttribute("aria-busy");
        });
    });

    return {
      chrome: chrome, refreshReadiness: refreshReadiness,
      setReviewContext: function (context) { options.reviewContext = context; },
    };
  }

  function featureReviewContextText(context) {
    if (!context) return "";
    return "Reviewed scope: plan " + context.plan_revision +
      " · review " + context.review_unit_id +
      " · tuple " + context.reviewed_tuple_digest +
      " · repository " + context.target_repository_key + ".";
  }

  function initFeaturePlanApprovalChrome(workId, readiness, options) {
    options = options || {};
    var host = document.getElementById("epic-plan-readiness-host");
    if (!host || !readiness) return null;
    if (readiness.approval && readiness.approval.read_only) {
      host.hidden = false;
      host.textContent = readiness.approval.explanation;
      return null;
    }

    var state = {
      phase: readiness.approval && readiness.approval.state === "approved" ? "saved" : "idle",
      reviewContext: options.reviewContext || null,
      writtenPlan: options.writtenPlan === true,
      readiness: readiness,
      result: null,
      retryAllowed: false,
      observation: 0,
    };
    host.hidden = false;

    function reasonRows() {
      var explanation = state.readiness && state.readiness.explanation;
      return explanation && Array.isArray(explanation.reasons) ? explanation.reasons : [];
    }

    function affectedWorkIds() {
      var ids = [];
      var resultIds = state.result && state.result.affected_work_ids;
      if (Array.isArray(resultIds)) ids = ids.concat(resultIds);
      reasonRows().forEach(function (reason) {
        if (Array.isArray(reason.affected_work_ids)) ids = ids.concat(reason.affected_work_ids);
      });
      return ids.filter(function (value, index) { return ids.indexOf(value) === index; });
    }

    function render(focusButton) {
      host.replaceChildren();
      var region = document.createElement("section");
      region.className = "feature-plan-approval feature-plan-approval-" + state.phase;
      region.setAttribute("role", "region");
      region.setAttribute("aria-label", "Feature approval for " + workId);

      var scope = document.createElement("p");
      scope.className = "feature-plan-approval-scope";
      scope.textContent = state.reviewContext
        ? featureReviewContextText(state.reviewContext)
        : state.phase === "saved" ? "The approved scope covers the written Feature plan."
        : state.writtenPlan ? "Review the written feature plan before approving."
        : options.waitReason || "No current reviewed scope is available. Complete the architecture review above, then refresh this plan.";
      region.appendChild(scope);

      var status = document.createElement("p");
      status.className = "feature-plan-approval-status";
      status.setAttribute("role", state.phase === "refused" ? "alert" : "status");
      status.setAttribute("aria-live", state.phase === "refused" ? "assertive" : "polite");
      var approval = state.readiness.approval || {};
      var explanation = state.result && state.result.approval_explanation;
      var code = explanation && explanation.code;
      var ids = affectedWorkIds();
      var codes = reasonRows().map(function (reason) { return reason.code; });
      if (state.phase === "pending") {
        status.textContent = "Approval pending for the displayed review tuple.";
      } else if (state.phase === "unconfirmed") {
        status.textContent = "Approval outcome unconfirmed. Canonical approval evidence is being checked before retry.";
      } else if (state.phase === "refused") {
        status.textContent = (explanation && explanation.message) || "Feature approval was refused.";
        if (code) status.textContent += " Code: " + code + ".";
      } else if (state.phase === "saved" || approval.state === "approved") {
        var execution = state.result && state.result.execution_state;
        status.textContent = execution === "waiting"
          ? "Approval saved; execution is waiting for canonical prerequisites."
          : "Feature approval is current.";
        if (code) status.textContent += " Code: " + code + ".";
        if (codes.length) status.textContent += " Prerequisites: " + codes.join(", ") + ".";
      } else if (state.writtenPlan) {
        status.textContent = "This plan is ready for approval.";
      } else if (!state.reviewContext) {
        status.textContent = "Approval is disabled until a current reviewed tuple is available.";
      } else {
        status.textContent = "Review the exact tuple above before approving this Feature.";
      }
      if (ids.length) status.textContent += " Affected: " + ids.join(", ") + ".";
      region.appendChild(status);

      var button = document.createElement("button");
      button.type = "button";
      button.className = "feature-plan-approval-button";
      button.textContent = state.phase === "pending" ? "Approving…" :
        state.phase === "saved" || approval.state === "approved" ? "Approved" :
        !state.reviewContext ? "Approve feature" :
        state.phase === "refused" || state.phase === "unconfirmed" ? "Retry approval" :
        "Approve feature";
      button.disabled = (!state.reviewContext && !state.writtenPlan) || state.phase === "pending" ||
        state.phase === "saved" || approval.state === "approved" ||
        (state.phase === "unconfirmed" && !state.retryAllowed);
      if (button.disabled) button.setAttribute("aria-disabled", "true");
      button.setAttribute("aria-busy", state.phase === "pending" ? "true" : "false");
      button.setAttribute("aria-label", button.textContent + " for " + workId);
      region.appendChild(button);
      host.appendChild(region);
      if (focusButton) {
        setTimeout(function () { button.focus(); }, 0);
      }

      button.addEventListener("click", function () {
        if (button.disabled || (options.current && !options.current())) return;
        var token = ++state.observation;
        var submittedContext = state.reviewContext;
        state.phase = "pending";
        state.retryAllowed = false;
        state.result = null;
        render(true);
        postJson("/api/approve_feature", {
          id: workId,
          ...(submittedContext ? { review_context: submittedContext } : {}),
        }, LIFECYCLE_ACTION_MS)
          .then(function (body) {
            if (token !== state.observation || (options.current && !options.current())) return;
            state.result = body;
            state.phase = body && body.approval_result === "approved" ? "saved" : "refused";
            render(true);
            return refreshCanonical(token, false);
          })
          .catch(function (err) {
            if (token !== state.observation || (options.current && !options.current())) return;
            if (err.status && err.body) {
              state.phase = "refused";
              state.result = err.body;
              var refusal = err.body.approval_explanation || {};
              if ([
                "review_context_refused",
                "stale_review_context",
                "stale_revision",
                "artifact_changed",
                "review_required",
              ].indexOf(refusal.code) !== -1) {
                state.reviewContext = null;
                state.writtenPlan = false;
              }
              state.retryAllowed = !!state.reviewContext || state.writtenPlan;
              render(true);
              return;
            }
            state.phase = "unconfirmed";
            state.result = {
              approval_explanation: {
                code: "transport_unconfirmed",
                message: "Approval outcome was not confirmed.",
              },
              affected_work_ids: [workId],
            };
            render(true);
            return refreshCanonical(token, true);
          });
      });
      return button;
    }

    function refreshCanonical(token, reconcileTransport) {
      if (token !== state.observation) return Promise.resolve();
      state.reviewContext = null;
      state.writtenPlan = false;
      render(false);
      return options.readReview()
        .then(function (doc) {
          if (token !== state.observation || (options.current && !options.current())) return;
          var next = doc.feature_readiness;
          var canonicalApproval = next && next.approval;
          if (canonicalApproval && canonicalApproval.state === "approved") {
            state.readiness = next;
            state.phase = "saved";
            state.retryAllowed = false;
            if (reconcileTransport) {
              state.result = {
                approval_explanation: {
                  code: "canonical_approval_current",
                  message: "Canonical receipt-backed approval evidence is current.",
                },
                affected_work_ids: canonicalApproval.affected_work_ids || [workId],
                execution_state: next.blockers && next.blockers.length ? "waiting" : "admitted",
              };
            }
          } else if (!next && doc.meta && doc.meta.status !== "backlog" && doc.meta.status !== "ready_to_plan") {
            state.phase = "saved";
            state.retryAllowed = false;
          } else if (next) {
            state.readiness = next;
            state.reviewContext = doc.paired_review && doc.paired_review.approval_context;
            state.writtenPlan = !!doc.paired_review && doc.paired_review.approval_without_context === true;
            state.retryAllowed = !!state.reviewContext || state.writtenPlan;
          }
          render(true);
        })
        .catch(function () {
          if (token !== state.observation || (options.current && !options.current())) return;
          state.reviewContext = null;
          state.writtenPlan = false;
          state.retryAllowed = false;
          render(true);
        });
    }

    var approveButton = render();
    return { state: state, approveButton: approveButton, refreshCanonical: refreshCanonical };
  }

  function initDependencyReviewChrome(workId, projection, readinessMount, options) {
    options = options || {};
    var DependencyReviewUi = options.DependencyReviewUi || globalThis.DependencyReviewUi;
    var host = document.getElementById("dependency-review-host");
    if (!host || !DependencyReviewUi || !projection) return null;
    host.hidden = false;
    return DependencyReviewUi.renderInto(document, host, projection, {
      post: options.post,
      readReview: options.readReview,
      onPending: options.onPending,
      onProjection: function (next) {
        if (
          !options.readReview && readinessMount && next.planning_readiness &&
          globalThis.EpicPlanReadinessUi
        ) {
          globalThis.EpicPlanReadinessUi.applyReadinessToPlanBar(
            readinessMount.chrome,
            document,
            next.planning_readiness,
            workId
          );
        }
        if (typeof options.onProjection === "function") options.onProjection(next);
      },
    });
  }

  function fillHeaderElements(meta, sha, workId) {
    var title = (meta && meta.title) || workId || "Plan";
    var pageTitleEl = document.getElementById("plan-page-title");
    if (pageTitleEl) {
      pageTitleEl.textContent = title + " — Plan";
    }
    function setText(id, value) {
      var el = document.getElementById(id);
      if (el) {
        el.textContent = value;
      }
    }
    setText("plan-meta-id", (meta && meta.id) || workId);
    setText("plan-meta-title", title);
    setText("plan-meta-tier", (meta && meta.tier) || "—");
    setText("plan-meta-status", (meta && meta.status) || "—");
    setText("plan-meta-path", (meta && meta.path) || "—");
    setText("plan-meta-sha", sha != null && sha !== "" ? sha : "uncommitted");

    var parentRevNote = document.getElementById("plan-meta-parent-rev-note");
    if (parentRevNote) {
      var pinned = meta && meta.parent_rev;
      if (pinned != null && pinned !== "") {
        var shortSha = String(pinned).slice(0, 7);
        parentRevNote.textContent =
          "Parent pinned at commit " + shortSha + " (historical parent body not loaded in v1).";
        parentRevNote.hidden = false;
      } else {
        parentRevNote.textContent = "";
        parentRevNote.hidden = true;
      }
    }
  }

  function groupCommentThreads(comments) {
    // Sort a copy: API order must not determine roots, replies, or cycle fallback.
    function compare(a, b) {
      var delta = (Date.parse(a.created) || 0) - (Date.parse(b.created) || 0);
      return delta || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
    }
    var rows = (comments || []).slice().sort(compare);
    var byId = new Map();
    rows.forEach(function (row) { byId.set(row.id, row); });
    var rootById = new Map();
    rows.forEach(function (row) {
      var path = [];
      var seen = new Map();
      var current = row;
      var root;
      while (!root) {
        if (rootById.has(current.id)) {
          root = rootById.get(current.id);
          break;
        }
        if (seen.has(current.id)) {
          // Break the cycle at its oldest member, independent of input order.
          root = path.slice(seen.get(current.id)).sort(compare)[0];
          break;
        }
        seen.set(current.id, path.length);
        path.push(current);
        if (!current.parent || !byId.has(current.parent)) {
          root = current;
          break;
        }
        current = byId.get(current.parent);
      }
      path.forEach(function (member) { rootById.set(member.id, root); });
    });
    var threads = new Map();
    rows.forEach(function (row) {
      var root = rootById.get(row.id);
      if (!threads.has(root.id)) threads.set(root.id, { root: root, replies: [] });
      if (row.id !== root.id) threads.get(root.id).replies.push(row);
    });
    return Array.from(threads.values()).sort(function (a, b) { return compare(a.root, b.root); });
  }

  function collectPreservedThreadExtras(container) {
    var map = {};
    if (!container || !container.querySelectorAll) {
      return map;
    }
    var nodes = container.querySelectorAll(".plan-comment-thread[data-comment-id]");
    for (var i = 0; i < nodes.length; i += 1) {
      var el = nodes[i];
      var id = el.getAttribute("data-comment-id");
      if (!id) {
        continue;
      }
      var extras = [];
      var children = el.children;
      for (var c = 0; c < children.length; c += 1) {
        var child = children[c];
        if (child.classList.contains("plan-comment-entry")) {
          continue;
        }
        if (child.classList.contains("plan-comment-replies")) {
          continue;
        }
        if (child.classList.contains("plan-comment-reply-form")) {
          continue;
        }
        if (child.classList.contains("plan-comment-resolve")) {
          continue;
        }
        extras.push(child.cloneNode(true));
      }
      if (extras.length) {
        map[id] = extras;
      }
    }
    return map;
  }

  function mergePreservedThreadExtras(into, from) {
    if (!from) {
      return into;
    }
    Object.keys(from).forEach(function (id) {
      if (!into[id]) {
        into[id] = from[id];
        return;
      }
      into[id] = into[id].concat(from[id]);
    });
    return into;
  }

  function collectReplyDrafts(container) {
    var replyDrafts = {};
    if (!container || !container.querySelectorAll) {
      return replyDrafts;
    }
    var existingThreads = container.querySelectorAll(".plan-comment-thread[data-comment-id]");
    for (var draftIndex = 0; draftIndex < existingThreads.length; draftIndex += 1) {
      var existingId = existingThreads[draftIndex].getAttribute("data-comment-id");
      var existingInput = existingThreads[draftIndex].querySelector(
        ".plan-comment-reply-form textarea"
      );
      if (existingId && existingInput && existingInput.value) {
        replyDrafts[existingId] = existingInput.value;
      }
    }
    return replyDrafts;
  }

  function mergeReplyDrafts(into, from) {
    if (!from) {
      return into;
    }
    Object.keys(from).forEach(function (id) {
      if (!into[id]) {
        into[id] = from[id];
      }
    });
    return into;
  }

  function clearManagedInlineThreadContainers(bodyEl) {
    if (!bodyEl || !bodyEl.querySelectorAll) {
      return;
    }
    var containers = bodyEl.querySelectorAll(".plan-inline-threads");
    for (var i = 0; i < containers.length; i += 1) {
      containers[i].remove();
    }
  }

  function blockLinesPresentInBody(bodyEl) {
    var map = {};
    if (!bodyEl || !bodyEl.querySelectorAll) {
      return map;
    }
    var blocks = bodyEl.querySelectorAll("[data-src-line]");
    for (var i = 0; i < blocks.length; i += 1) {
      var line = blocks[i].getAttribute("data-src-line");
      if (line != null && line !== "") {
        map[String(line)] = true;
      }
    }
    return map;
  }

  function placementsForRoots(roots, docBody, docSha) {
    var byId = {};
    var outdated = {};
    (roots || []).forEach(function (root) {
      if (root.line_start == null) {
        byId[root.id] = null;
        return;
      }
      var placement = placementForRootThread(root, docBody, docSha);
      byId[root.id] = placement;
      if (placement.outdated) {
        outdated[root.id] = true;
      }
    });
    return { byId: byId, outdated: outdated };
  }

  function partitionRootThreads(threads, docBody, docSha, availableBlockLines) {
    var inlineByBlock = {};
    var trayThreads = [];
    var roots = (threads || []).map(function (thread) {
      return thread.root;
    });
    var placementInfo = placementsForRoots(roots, docBody, docSha);
    (threads || []).forEach(function (thread) {
      var root = thread.root;
      var placement = placementInfo.byId[root.id];
      if (root.line_start != null && placement) {
        var blockLine = blockStartLineForSourceLine(docBody, placement.gutterLine);
        var key = String(blockLine);
        if (availableBlockLines && availableBlockLines[key]) {
          if (!inlineByBlock[key]) {
            inlineByBlock[key] = [];
          }
          inlineByBlock[key].push(thread);
          return;
        }
      }
      trayThreads.push(thread);
    });
    return {
      inlineByBlock: inlineByBlock,
      trayThreads: trayThreads,
      placementInfo: placementInfo,
    };
  }

  function clearPlanThreadGutters(bodyEl) {
    if (!bodyEl || !bodyEl.querySelectorAll) {
      return;
    }
    var markers = bodyEl.querySelectorAll(".plan-gutter-thread");
    for (var i = 0; i < markers.length; i += 1) {
      markers[i].remove();
    }
  }

  function applyPlanThreadGutters(bodyEl, body, roots, placementsById) {
    if (!bodyEl || !bodyEl.querySelectorAll) {
      return;
    }
    clearPlanThreadGutters(bodyEl);
    (roots || []).forEach(function (root) {
      var placement = placementsById && placementsById[root.id];
      if (!placement) {
        return;
      }
      var blockLine = blockStartLineForSourceLine(body, placement.gutterLine);
      var block = bodyEl.querySelector('[data-src-line="' + blockLine + '"]');
      if (!block) {
        return;
      }
      var marker = document.createElement("a");
      marker.className = "plan-gutter-thread";
      marker.setAttribute("data-comment-id", root.id);
      marker.href = "#plan-thread-" + encodeURIComponent(root.id);
      marker.setAttribute(
        "aria-label",
        placement.outdated ? "Open outdated review thread" : "Open review thread"
      );
      if (placement.outdated) {
        marker.classList.add("outdated");
      }
      marker.textContent = "●";
      block.appendChild(marker);
    });
  }

  function installPlanGutters(bodyEl, onAdd) {
    if (!bodyEl || !bodyEl.querySelectorAll) {
      return;
    }
    var blocks = bodyEl.querySelectorAll("[data-src-line]");
    for (var i = 0; i < blocks.length; i += 1) {
      var block = blocks[i];
      if (block.querySelector(".plan-gutter-add")) {
        continue;
      }
      var line = parseInt(block.getAttribute("data-src-line"), 10);
      if (!Number.isFinite(line)) {
        continue;
      }
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "plan-gutter-add";
      btn.textContent = "+";
      btn.setAttribute("aria-label", "Comment on source line " + line);
      btn.addEventListener("click", function (lineNum) {
        return function (ev) {
          ev.preventDefault();
          ev.stopPropagation();
          onAdd(lineNum);
        };
      }(line));
      block.insertBefore(btn, block.firstChild);
    }
  }

  function initPlanComments(workId, tier, options) {
    options = options || {};
    if (tier === "task") {
      if (options.testHooks) {
        return { skipped: true };
      }
      return;
    }
    var docBody = options.docBody != null ? String(options.docBody) : "";
    var docSha = options.docSha != null ? String(options.docSha) : "";
    var bodyEl = options.bodyEl || document.getElementById("plan-body");

    var panel = document.getElementById("plan-comments");
    var threadEl = document.getElementById("plan-comment-threads");
    var compose = document.getElementById("plan-comment-compose");
    var bodyInput = document.getElementById("plan-comment-body");
    var blockingInput = document.getElementById("plan-comment-blocking");
    var statusEl = document.getElementById("plan-comment-status");
    var composeHint = document.getElementById("plan-comment-compose-hint");
    var selectionBar = document.getElementById("plan-comment-selection-bar");
    var selectionBtn = document.getElementById("plan-comment-on-selection");
    if (!panel || !threadEl || !compose || !bodyInput) {
      return;
    }

    var selectionDraft = null;
    var activeInlineCompose = null;
    var lastCommentsSignature = null;

    function setCommentStatus(msg, isError) {
      if (!statusEl) return;
      statusEl.textContent = msg || "";
      statusEl.classList.toggle("error", !!isError);
    }

    function insertAfter(reference, node) {
      if (!reference || !reference.parentNode) return;
      reference.parentNode.insertBefore(node, reference.nextSibling);
    }

    function blockForSourceLine(line) {
      if (!bodyEl) return null;
      var blockLine = blockStartLineForSourceLine(docBody, line);
      return bodyEl.querySelector('[data-src-line="' + blockLine + '"]');
    }

    function removeInlineCompose(preserveViewport) {
      if (!activeInlineCompose) return;
      var x = window.scrollX || window.pageXOffset || 0;
      var y = window.scrollY || window.pageYOffset || 0;
      activeInlineCompose.remove();
      activeInlineCompose = null;
      if (preserveViewport && typeof window.scrollTo === "function") {
        window.scrollTo(x, y);
      }
    }

    function showInlineCompose(target) {
      var anchorBlock = target.anchorBlock || blockForSourceLine(target.line_start);
      if (!anchorBlock) return;
      removeInlineCompose(true);

      var form = document.createElement("form");
      form.className = "plan-comment-compose plan-inline-comment-compose";
      form.setAttribute("aria-label", "Comment on selected plan lines");

      var hint = document.createElement("p");
      hint.className = "plan-comment-compose-hint";
      hint.textContent =
        "Section " + target.section + " · lines " + target.line_start + "–" + target.line_end;

      var field = document.createElement("label");
      field.className = "plan-comment-field";
      field.appendChild(document.createTextNode("Comment"));
      var input = document.createElement("textarea");
      input.name = "body";
      input.rows = 4;
      input.required = true;
      input.setAttribute("aria-label", "Comment on lines " + target.line_start + "–" + target.line_end);
      field.appendChild(input);

      var blockingLabel = document.createElement("label");
      blockingLabel.className = "plan-comment-blocking blocking-toggle";
      var inlineBlocking = document.createElement("input");
      inlineBlocking.type = "checkbox";
      inlineBlocking.name = "blocking";
      blockingLabel.appendChild(inlineBlocking);
      blockingLabel.appendChild(document.createTextNode(" Blocking"));

      var actions = document.createElement("div");
      actions.className = "plan-inline-comment-actions";
      var submit = document.createElement("button");
      submit.type = "submit";
      submit.textContent = "Post comment";
      var cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "plan-comment-compose-cancel";
      cancel.textContent = "Cancel";
      actions.appendChild(submit);
      actions.appendChild(cancel);

      var localStatus = document.createElement("p");
      localStatus.className = "plan-inline-comment-status";
      localStatus.setAttribute("role", "status");
      form.appendChild(hint);
      form.appendChild(field);
      form.appendChild(blockingLabel);
      form.appendChild(actions);
      form.appendChild(localStatus);
      insertAfter(anchorBlock, form);
      activeInlineCompose = form;

      cancel.addEventListener("click", function () {
        removeInlineCompose(true);
      });
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var text = input.value.trim();
        if (!text) {
          localStatus.textContent = "Comment is required.";
          localStatus.classList.add("error");
          return;
        }
        submit.disabled = true;
        localStatus.textContent = "Posting…";
        localStatus.classList.remove("error");
        postJsonComment(rootCommentPayload(workId, text, target, docSha, inlineBlocking.checked))
          .then(function (payload) {
            if (!payload || payload.ok !== true || !payload.comment_id) {
              throw new Error("Unexpected post response");
            }
            removeInlineCompose(false);
            return loadComments();
          })
          .catch(function (err) {
            localStatus.textContent = err && err.message ? err.message : "Post failed";
            localStatus.classList.add("error");
            submit.disabled = false;
          });
      });
      try {
        input.focus({ preventScroll: true });
      } catch (_err) {
        input.focus();
      }
      setCommentStatus("", false);
    }

    function beginRootFromLine(lineStart) {
      var lineEnd = lineEndForBlockStart(docBody, lineStart);
      showInlineCompose({
        line_start: lineStart,
        line_end: lineEnd,
        section: sectionForSourceLine(docBody, lineStart),
        anchor: snippetFromLines(docBody, lineStart, lineEnd, 120),
        anchorBlock: blockForSourceLine(lineStart),
      });
    }

    function beginRootFromSelection() {
      if (!selectionDraft) {
        return;
      }
      showInlineCompose(selectionDraft);
      if (selectionBar) {
        selectionBar.hidden = true;
      }
      selectionDraft = null;
    }

    function updateSelectionDraft() {
      if (!bodyEl || !selectionBar || !selectionBtn) {
        return;
      }
      var sel = window.getSelection();
      if (!sel || sel.isCollapsed || !sel.toString().trim()) {
        selectionDraft = null;
        selectionBar.hidden = true;
        return;
      }
      if (!bodyEl.contains(sel.anchorNode) || !bodyEl.contains(sel.focusNode)) {
        selectionDraft = null;
        selectionBar.hidden = true;
        return;
      }
      var startLine = srcLineFromDomNode(sel.anchorNode, bodyEl);
      var endLine = srcLineFromDomNode(sel.focusNode, bodyEl);
      if (startLine == null || endLine == null) {
        selectionDraft = null;
        selectionBar.hidden = true;
        return;
      }
      var lineStart = Math.min(startLine, endLine);
      var lineEnd = Math.max(
        lineEndForBlockStart(docBody, startLine),
        lineEndForBlockStart(docBody, endLine)
      );
      if (lineEnd < lineStart) {
        lineEnd = lineStart;
      }
      var anchor = sel.toString().trim();
      if (anchor.length > 120) {
        anchor = anchor.slice(0, 120);
      }
      selectionDraft = {
        line_start: lineStart,
        line_end: lineEnd,
        section: sectionForSourceLine(docBody, lineStart),
        anchor: anchor,
        anchorBlock: blockForSourceLine(lineStart),
      };
      if (selectionDraft.anchorBlock) {
        insertAfter(selectionDraft.anchorBlock, selectionBar);
      }
      selectionBar.hidden = false;
    }

    var commentNodes = new Map();
    function buildCommentNode(row, threadOutdated) {
      var signature = JSON.stringify([row, !!threadOutdated]);
      var cached = commentNodes.get(row.id);
      if (cached && cached.signature === signature) return cached.node;
      var wrap = document.createElement("div");
      wrap.className = "plan-comment-entry";
      wrap.setAttribute("data-entry-id", row.id);
      if (row.parent) wrap.setAttribute("data-parent-id", row.parent);
      var meta = document.createElement("div");
      meta.className = "plan-comment-meta";
      meta.textContent =
        (row.author || "unknown") +
        " · " +
        (row.section || "") +
        (row.parent ? " · reply to " + row.parent : "") +
        (row.blocking ? " · blocking" : "") +
        (threadOutdated ? " · outdated" : "") +
        (row.state === "resolved" ? " · resolved" : "");
      var body = document.createElement("p");
      body.className = "plan-comment-body-text";
      body.textContent = row.body || "";
      wrap.appendChild(meta);
      wrap.appendChild(body);
      commentNodes.set(row.id, { signature: signature, node: wrap });
      return wrap;
    }

    function buildReplyForm(rootId) {
      var form = document.createElement("form");
      form.className = "plan-comment-reply-form";
      var textarea = document.createElement("textarea");
      textarea.rows = 2;
      textarea.required = true;
      textarea.setAttribute("aria-label", "Reply");
      var submit = document.createElement("button");
      submit.type = "submit";
      submit.textContent = "Reply";
      form.appendChild(textarea);
      form.appendChild(submit);
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var text = textarea.value.trim();
        if (!text) {
          return;
        }
        submit.disabled = true;
        setCommentStatus("Posting reply…", false);
        fetch("/api/comment", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            doc_id: workId,
            body: text,
            parent: rootId,
          }),
        })
          .then(function (resp) {
            return resp.text().then(function (raw) {
              var payload;
              try {
                payload = JSON.parse(raw);
              } catch (_e) {
                payload = { error: raw };
              }
              if (resp.status !== 202 && !resp.ok) {
                var errMsg =
                  payload && payload.error ? payload.error : "Post failed (" + resp.status + ")";
                throw new Error(errMsg);
              }
              return payload;
            });
          })
          .then(function (payload) {
            if (!payload || payload.ok !== true) {
              throw new Error("Unexpected reply response");
            }
            textarea.value = "";
            setCommentStatus("");
            return loadComments();
          })
          .catch(function (err) {
            setCommentStatus(err && err.message ? err.message : "Post failed", true);
          })
          .finally(function () {
            submit.disabled = false;
          });
      });
      return form;
    }

    function buildResolveControl(rootId) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "plan-comment-resolve";
      btn.textContent = "Resolve";
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();
        btn.disabled = true;
        postResolveComment(rootId)
          .then(function () {
            return loadComments();
          })
          .catch(function (err) {
            setCommentStatus(err && err.message ? err.message : "Resolve failed", true);
          })
          .finally(function () {
            btn.disabled = false;
          });
      });
      return btn;
    }

    var threadBlocks = new Map();
    function buildThreadBlock(thread, placementInfo, preserved, replyDrafts) {
      var key = JSON.stringify([thread.root, !!placementInfo.outdated[thread.root.id]]);
      var cached = threadBlocks.get(thread.root.id);
      if (cached && cached.key === key) {
        var oldReplies = cached.block.querySelector(".plan-comment-replies");
        if (oldReplies) oldReplies.remove();
        var replies = document.createElement("div");
        replies.className = "plan-comment-replies";
        thread.replies.forEach(function (reply) { replies.appendChild(buildCommentNode(reply)); });
        cached.block.insertBefore(replies, cached.block.children[1] || null);
        return cached.block;
      }
      var root = thread.root;
      var block = document.createElement("div");
      block.className = "plan-comment-thread";
      if (root.state === "resolved") {
        block.classList.add("resolved");
      }
      if (placementInfo.outdated[root.id]) {
        block.classList.add("outdated");
      }
      block.setAttribute("role", "listitem");
      block.setAttribute("data-comment-id", root.id);
      block.id = "plan-thread-" + root.id;
      block.appendChild(buildCommentNode(root, !!placementInfo.outdated[root.id]));
      var replies = thread.replies;
      if (replies.length) {
        var replyWrap = document.createElement("div");
        replyWrap.className = "plan-comment-replies";
        replies.forEach(function (reply) {
          replyWrap.appendChild(buildCommentNode(reply));
        });
        block.appendChild(replyWrap);
      }
      if (root.state !== "resolved") {
        block.appendChild(buildResolveControl(root.id));
        var replyForm = buildReplyForm(root.id);
        var replyDraft = replyDrafts[root.id];
        if (replyDraft) {
          replyForm.querySelector("textarea").value = replyDraft;
        }
        block.appendChild(replyForm);
      }
      var extras = preserved[root.id];
      if (extras) {
        extras.forEach(function (node) {
          block.appendChild(node);
        });
      }
      threadBlocks.set(root.id, { key: key, block: block });
      return block;
    }

    function renderCommentThreads(comments) {
      var focused = document.activeElement;
      var scrollX = window.scrollX || 0;
      var scrollY = window.scrollY || 0;
      var preserved = collectPreservedThreadExtras(threadEl);
      if (bodyEl) {
        mergePreservedThreadExtras(preserved, collectPreservedThreadExtras(bodyEl));
      }
      var replyDrafts = collectReplyDrafts(threadEl);
      if (bodyEl) {
        mergeReplyDrafts(replyDrafts, collectReplyDrafts(bodyEl));
      }
      threadEl.innerHTML = "";
      if (bodyEl) {
        clearManagedInlineThreadContainers(bodyEl);
      }
      var threads = groupCommentThreads(comments).filter(function (thread) {
        // Typed diagram threads have their own semantic target renderer.  Keep
        // their replies with that root instead of duplicating the thread in the
        // heading/line/global plan-comment tray.
        return !thread.root.semantic_anchor;
      });
      var liveIds = new Set(comments.map(function (row) { return row.id; }));
      commentNodes.forEach(function (_value, id) { if (!liveIds.has(id)) commentNodes.delete(id); });
      var rootIds = new Set(threads.map(function (thread) { return thread.root.id; }));
      threadBlocks.forEach(function (_value, id) { if (!rootIds.has(id)) threadBlocks.delete(id); });
      var roots = threads.map(function (thread) {
        return thread.root;
      });
      var availableBlockLines = blockLinesPresentInBody(bodyEl);
      var partition = partitionRootThreads(threads, docBody, docSha, availableBlockLines);
      var placementInfo = partition.placementInfo;
      if (bodyEl) {
        applyPlanThreadGutters(bodyEl, docBody, roots, placementInfo.byId);
      }
      var renderedThreadIds = {};
      if (bodyEl) {
        var blockNodes = bodyEl.querySelectorAll("[data-src-line]");
        for (var blockIndex = 0; blockIndex < blockNodes.length; blockIndex += 1) {
          var blockNode = blockNodes[blockIndex];
          var lineKey = blockNode.getAttribute("data-src-line");
          var inlineGroup = lineKey != null ? partition.inlineByBlock[String(lineKey)] : null;
          if (!inlineGroup || !inlineGroup.length) {
            continue;
          }
          var inlineContainer = document.createElement("div");
          inlineContainer.className = "plan-inline-threads";
          inlineContainer.setAttribute("role", "list");
          inlineContainer.setAttribute("aria-label", "Review threads for this plan block");
          inlineGroup.forEach(function (thread) {
            if (renderedThreadIds[thread.root.id]) {
              return;
            }
            renderedThreadIds[thread.root.id] = true;
            inlineContainer.appendChild(
              buildThreadBlock(thread, placementInfo, preserved, replyDrafts)
            );
          });
          if (inlineContainer.childNodes.length) {
            insertAfter(blockNode, inlineContainer);
          }
        }
      }
      partition.trayThreads.forEach(function (thread) {
        if (renderedThreadIds[thread.root.id]) {
          return;
        }
        renderedThreadIds[thread.root.id] = true;
        threadEl.appendChild(
          buildThreadBlock(thread, placementInfo, preserved, replyDrafts)
        );
      });
      if (focused && focused.isConnected && typeof focused.focus === "function") {
        focused.focus({ preventScroll: true });
      }
      if (typeof window.scrollTo === "function") window.scrollTo(scrollX, scrollY);
    }

    function postResolveComment(commentId) {
      return fetch("/api/comment/resolve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doc_id: workId, comment_id: commentId }),
      }).then(function (resp) {
        return resp.text().then(function (raw) {
          var payload;
          try {
            payload = JSON.parse(raw);
          } catch (_e) {
            payload = { error: raw };
          }
          if (resp.status !== 202 && !resp.ok) {
            throw new Error(payload && payload.error ? payload.error : "Resolve failed");
          }
          return payload;
        });
      });
    }

    var stopped = false;
    var refreshGeneration = 0;
    var refreshTimer = null;
    var requestTimer = null;
    var inFlight = null;
    var requestController = null;
    var retryDelay = 2000;
    var refreshStarted = false;
    var refreshOnSettle = false;
    var loadErrorShown = false;

    function canRefresh() {
      return !stopped && !document.hidden &&
        (typeof navigator === "undefined" || navigator.onLine !== false);
    }

    function clearRefreshTimer() {
      if (refreshTimer !== null) clearTimeout(refreshTimer);
      refreshTimer = null;
    }

    function scheduleRefresh() {
      clearRefreshTimer();
      if (refreshStarted && canRefresh()) {
        refreshTimer = setTimeout(function () {
          refreshTimer = null;
          loadComments().catch(function () {});
        }, retryDelay);
      }
    }

    function loadComments() {
      if (stopped) return Promise.resolve();
      if (inFlight) return inFlight;
      clearRefreshTimer();
      var generation = refreshGeneration;
      requestController = new AbortController();
      requestTimer = setTimeout(function () { requestController.abort(); }, 10000);
      inFlight = fetch("/api/comments/" + encodeURIComponent(workId), {
        signal: requestController.signal,
      })
        .then(function (resp) {
          if (!resp.ok) throw new Error("Failed to load comments (" + resp.status + ")");
          return resp.json();
        })
        .then(function (data) {
          if (stopped || generation !== refreshGeneration || (options.current && !options.current())) return;
          var firstRead = lastCommentsSignature === null;
          var comments = data.comments || [];
          var signature = JSON.stringify(comments);
          if (signature !== lastCommentsSignature) {
            renderCommentThreads(comments);
            lastCommentsSignature = signature;
          }
          if (options.retryButton) {
            if (document.activeElement === options.retryButton) {
              panel.tabIndex = -1;
              panel.focus({ preventScroll: true });
            }
            options.retryButton.hidden = true;
          }
          if (firstRead && window.location && window.location.hash === "#plan-comments" &&
              document.activeElement === document.body) panel.scrollIntoView();
          retryDelay = 2000;
          if (loadErrorShown) { setCommentStatus("", false); loadErrorShown = false; }
        })
        .catch(function (err) {
          if (stopped || generation !== refreshGeneration || (options.current && !options.current())) return;
          if (options.retryButton || lastCommentsSignature === null) {
            setCommentStatus(lastCommentsSignature === null ? "Could not load comments; retrying…" :
              "Showing previously loaded comments. Retrying…", true);
            if (options.retryButton) options.retryButton.hidden = false;
            loadErrorShown = true;
          }
          retryDelay = Math.min(retryDelay * 2, 30000);
          throw err;
        })
        .finally(function () {
          clearTimeout(requestTimer);
          requestTimer = null;
          requestController = null;
          inFlight = null;
          if (refreshOnSettle && canRefresh()) {
            refreshOnSettle = false;
            loadComments().catch(function () {});
          } else {
            scheduleRefresh();
          }
        });
      return inFlight;
    }

    function resumeRefresh() {
      clearRefreshTimer();
      if (canRefresh()) {
        // A read begun before reconnect/visibility may have an old snapshot.
        // Coalesce wake-ups into one fresh read once that request settles.
        if (inFlight) refreshOnSettle = true;
        else {
          refreshOnSettle = false;
          loadComments().catch(function () {});
        }
      }
    }

    function stopRefresh() {
      stopped = true;
      refreshGeneration += 1;
      refreshOnSettle = false;
      clearRefreshTimer();
      if (requestTimer !== null) clearTimeout(requestTimer);
      if (requestController) requestController.abort();
      document.removeEventListener("visibilitychange", resumeRefresh);
      window.removeEventListener("online", resumeRefresh);
      window.removeEventListener("offline", resumeRefresh);
      window.removeEventListener("pagehide", onPageHide);
    }

    function onPageHide(event) {
      stopRefresh();
      if (event.persisted && !options.current) window.addEventListener("pageshow", startRefresh, { once: true });
    }

    function startRefresh() {
      stopped = false;
      refreshStarted = true;
      document.addEventListener("visibilitychange", resumeRefresh);
      window.addEventListener("online", resumeRefresh);
      window.addEventListener("offline", resumeRefresh);
      window.addEventListener("pagehide", onPageHide);
      resumeRefresh();
    }

    function postJsonComment(payload) {
      return fetch("/api/comment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }).then(function (resp) {
        return resp.text().then(function (raw) {
          var parsed;
          try {
            parsed = JSON.parse(raw);
          } catch (_e) {
            parsed = { error: raw };
          }
          if (resp.status !== 202 && !resp.ok) {
            var errMsg =
              parsed && parsed.error ? parsed.error : "Post failed (" + resp.status + ")";
            throw new Error(errMsg);
          }
          return parsed;
        });
      });
    }

    compose.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var text = bodyInput.value.trim();
      if (!text) {
        setCommentStatus("Comment is required.", true);
        return;
      }
      setCommentStatus("Posting…", false);
      postJsonComment(
        rootCommentPayload(workId, text, null, docSha, blockingInput && blockingInput.checked)
      )
        .then(function (payload) {
          if (!payload || payload.ok !== true || !payload.comment_id) {
            throw new Error("Unexpected post response");
          }
          bodyInput.value = "";
          if (blockingInput) {
            blockingInput.checked = false;
          }
          setCommentStatus("", false);
          return loadComments();
        })
        .catch(function (err) {
          setCommentStatus(err && err.message ? err.message : "Post failed", true);
        });
    });

    if (selectionBtn) {
      selectionBtn.addEventListener("mousedown", function (ev) {
        // Keep the document selection intact until its saved draft is opened.
        ev.preventDefault();
      });
      selectionBtn.addEventListener("click", function () {
        beginRootFromSelection();
      });
    }
    if (bodyEl) {
      bodyEl.addEventListener("mouseup", function (ev) {
        if (selectionBar && selectionBar.contains(ev.target)) return;
        updateSelectionDraft();
      });
      installPlanGutters(bodyEl, beginRootFromLine);
    }

    if (options.testHooks) {
      return {
        renderComments: renderCommentThreads,
        loadComments: loadComments,
        startRefresh: startRefresh,
        stopRefresh: stopRefresh,
        getCommentStatus: function () {
          return statusEl ? statusEl.textContent : "";
        },
      };
    }

    if (options.retryButton) options.retryButton.addEventListener("click", resumeRefresh);
    panel.hidden = false;
    setCommentStatus("Loading comments…", false);
    loadErrorShown = true;
    if (window.location && window.location.hash === "#plan-comments") panel.scrollIntoView();
    startRefresh();
  }

  function sortedDrillChoices(target) {
    var rows = Array.isArray(target && target.drill_choices) ? target.drill_choices.slice() : [];
    // Keep compatibility with review payloads produced before drill_choices was
    // introduced.  New projections always use the validated list.
    if (!rows.length && target && target.drill_view_key && target.drill_level) {
      rows.push({
        view_key: target.drill_view_key,
        level: target.drill_level,
        label: target.drill_view_key + " (" + target.drill_level + ")",
      });
    }
    return rows.filter(function (row) {
      return row && typeof row.view_key === "string" && row.view_key &&
        typeof row.level === "string" && row.level;
    }).sort(function (a, b) {
      var levels = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "codeViews", "dynamicViews", "deploymentViews"];
      var level = levels.indexOf(a.level) - levels.indexOf(b.level);
      return level || a.view_key.localeCompare(b.view_key) ||
        String(a.label || "").localeCompare(String(b.label || ""));
    });
  }

  function preferredDrillChoice(choices, views, sideName) {
    if (choices.length === 1) return choices[0];
    if (!choices.length || choices.some(function (choice) { return choice.level !== choices[0].level; })) return null;
    var destinations = choices.map(function (choice) {
      var view = views.find(function (candidate) {
        return candidate.key === choice.view_key && candidate.level === choice.level;
      });
      var members = view && view[sideName + "_members"];
      if (members) return { choice: choice, targets: new Set(members) };
      var side = view && view[sideName];
      return { choice: choice, targets: side && new Set((side.targets || []).map(function (target) {
        return target.kind + "\u0000" + target.semantic_id;
      })) };
    });
    if (destinations.some(function (item) { return !item.targets || !item.targets.size; })) return null;
    // A verified overview containing every focused alternative is unambiguous.
    // Counts or labels alone cannot establish that one view covers another.
    var overviews = destinations.filter(function (candidate) {
      return destinations.every(function (other) {
        return Array.from(other.targets).every(function (id) { return candidate.targets.has(id); });
      });
    });
    return overviews.length === 1 ? overviews[0].choice : null;
  }

  // Reverse verified ownership links to the nearest available C4 level.
  // History may choose among valid parents, but cannot invent a parent.
  function parentViews(views, current, targets) {
    var levels = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "codeViews"];
    var rank = current ? levels.indexOf(current.level) : -1;
    var candidates = (views || []).filter(function (view) {
      var depth = levels.indexOf(view.level);
      if (view.level === "systemLandscapeViews" || depth < 0 || depth >= rank) return false;
      if ((current.parents || []).some(function (parent) {
        return parent.key === view.key && parent.level === view.level;
      })) return true;
      var rows = targets ? targets.filter(function (target) {
        return (view.target_ids || []).indexOf(target.semantic_id) !== -1;
      }) : [].concat(view.current && view.current.targets || [], view.proposed && view.proposed.targets || []);
      return rows.some(function (target) {
        return target.kind === "element" && sortedDrillChoices(target).some(function (choice) {
          return choice.view_key === current.key && choice.level === current.level &&
            (!choice.scope_id || choice.scope_id === target.semantic_id);
        });
      });
    });
    var nearest = Math.max.apply(null, candidates.map(function (view) { return levels.indexOf(view.level); }));
    return candidates.filter(function (view) { return levels.indexOf(view.level) === nearest; })
      .sort(function (a, b) { return a.key.localeCompare(b.key); });
  }

  function preferredParentView(parents, history) {
    if (parents.length === 1) return parents[0];
    for (var index = (history || []).length - 1; index >= 0; index -= 1) {
      var entry = history[index];
      var origin = parents.find(function (view) {
        return view.key === entry.view_key && view.level === entry.level;
      });
      if (origin) return origin;
    }
    var choices = parents.map(function (view) { return {view_key: view.key, level: view.level}; });
    var overview = preferredDrillChoice(choices, parents, "proposed") ||
      preferredDrillChoice(choices, parents, "current");
    return overview ? parents.find(function (view) {
      return view.key === overview.view_key && view.level === overview.level;
    }) : null;
  }

  var c4Levels = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "codeViews"];

  function c4LevelLabel(level) {
    return {
      systemLandscapeViews: "Project landscape",
      systemContextViews: "L1: System context",
      containerViews: "L2: Containers",
      componentViews: "L3: Components",
      codeViews: "L4: Code",
      dynamicViews: "Dynamic view",
      deploymentViews: "Deployment view",
    }[level] || level;
  }

  function comparisonViews(payload) {
    var views = (payload && payload.views || []).map(function (view) {
      var copy = Object.assign({}, view);
      ["current", "proposed"].forEach(function (side) {
        if (view[side]) copy[side] = Object.assign({}, view[side], {
          targets: (view[side].targets || []).map(function (target) {
            return Object.assign({}, target, { contains_changes: false });
          }),
        });
      });
      return copy;
    });
    var changed = new Set((payload && payload.changed_views || []).map(function (v) { return v[0] + "\u0000" + v[1]; }));
    views.forEach(function (view) {
      view.contains_changes = false;
      if (view.state && view.state !== "unchanged") changed.add(view.key + "\u0000" + view.level);
    });
    var byIdentity = new Map(views.map(function (view) {
      return [view.key + "\u0000" + view.level, view];
    }));
    // Follow verified model links upwards. Never infer containment from labels.
    views.slice().sort(function (a, b) { return c4Levels.indexOf(b.level) - c4Levels.indexOf(a.level); }).forEach(function (view) {
      var rank = c4Levels.indexOf(view.level);
      if (rank < 0) return;
      if (changed.has(view.key + "\u0000" + view.level)) {
        (view.parents || []).forEach(function (ref) {
          var id = ref.key + "\u0000" + ref.level;
          var parent = byIdentity.get(id);
          if (parent && c4Levels.indexOf(parent.level) < rank) {
            parent.contains_changes = true;
            changed.add(id);
          }
        });
      }
      ["current", "proposed"].forEach(function (side) {
        (view[side] && view[side].targets || []).forEach(function (target) {
          if (target.kind !== "element") return;
          target.contains_changes = sortedDrillChoices(target).some(function (choice) {
            return c4Levels.indexOf(choice.level) > rank &&
              (!choice.scope_id || choice.scope_id === target.semantic_id) &&
              changed.has(choice.view_key + "\u0000" + choice.level);
          });
          if (target.contains_changes) {
            view.contains_changes = true;
            changed.add(view.key + "\u0000" + view.level);
          }
        });
      });
    });
    views.forEach(function (view) {
      if (!view.combined) return;
      view.combined = Object.assign({}, view.combined, { targets: view.combined.targets.map(function (target) {
        var source = view[target.source_side];
        var original = source && source.targets.find(function (item) {
          return item.kind === target.kind && item.semantic_id === target.selection_id;
        });
        return Object.assign({}, target, { contains_changes: !!(original && original.contains_changes) });
      }) });
    });
    return views;
  }

  function initialComparisonView(views, payload) {
    var changed = new Set((payload && payload.changed_views || []).map(function (v) { return v[0] + "\u0000" + v[1]; }));
    function affected(view) {
      return view.contains_changes || changed.has(view.key + "\u0000" + view.level) ||
        (view.state && view.state !== "unchanged");
    }
    // Landscape is an optional overview, not a level above system context.
    var contexts = views.filter(function (view) { return view.level === "systemContextViews"; });
    var primary = contexts.length ? contexts : views.filter(function (view) {
      return view.level !== "systemLandscapeViews";
    });
    if (!primary.length) primary = views.slice();
    var choices = primary.filter(affected);
    if (!choices.length) choices = primary;
    return choices.sort(function (a, b) {
      var both = Number(!a.current || !a.proposed) - Number(!b.current || !b.proposed);
      var aLevel = c4Levels.indexOf(a.level), bLevel = c4Levels.indexOf(b.level);
      return both || (aLevel < 0 ? 99 : aLevel) - (bLevel < 0 ? 99 : bLevel) ||
        Number(!a.proposed) - Number(!b.proposed) || a.key.localeCompare(b.key);
    })[0] || null;
  }

  function createPairedNavigation(payload) {
    var views = comparisonViews(payload);

    function findView(viewKey, level) {
      return views.find(function (view) {
        return view.key === viewKey && view.level === level;
      }) || null;
    }

    var initial = initialComparisonView(views, payload);
    var state = initial ? {
      view_key: initial.key,
      level: initial.level,
      selection: null,
      history: [],
    } : { view_key: null, level: null, selection: null, history: [] };

    function snapshot() {
      return {
        view_key: state.view_key,
        level: state.level,
        selection: state.selection ? {
          kind: state.selection.kind,
          semantic_id: state.selection.semantic_id,
          source_side: state.selection.source_side,
        } : null,
      };
    }

    function currentView() {
      return findView(state.view_key, state.level);
    }

    function sideResolution(view, sideName, kind, semanticId) {
      var side = view && view[sideName];
      if (!side) return { state: "absent", side: sideName };
      if (side.interactive === false) {
        return { state: "unsupported", side: sideName, reason: side.error || "Interaction unsupported" };
      }
      var target = (side.targets || []).find(function (item) {
        return item.kind === kind && item.semantic_id === semanticId;
      });
      return target
        ? { state: "present", side: sideName, target: target }
        : { state: "absent", side: sideName };
    }

    function push(next) {
      state.history.push(snapshot());
      state.view_key = next.view_key;
      state.level = next.level;
      state.selection = next.selection || null;
      return snapshot();
    }

    return {
      state: state,
      views: views,
      currentView: currentView,
      resolutions: function () {
        if (!state.selection) return null;
        var view = currentView();
        return {
          current: sideResolution(
            view, "current", state.selection.kind, state.selection.semantic_id
          ),
          proposed: sideResolution(
            view, "proposed", state.selection.kind, state.selection.semantic_id
          ),
        };
      },
      select: function (kind, semanticId, sourceSide) {
        var view = currentView();
        if (!view || (kind !== "element" && kind !== "relationship") ||
            (sourceSide !== "current" && sourceSide !== "proposed")) {
          return { ok: false, error: "Unsupported paired diagram selection" };
        }
        var source = sideResolution(view, sourceSide, kind, semanticId);
        if (source.state !== "present") {
          return { ok: false, error: source.reason || "Target is not present in the selected side" };
        }
        push({
          view_key: view.key,
          level: view.level,
          selection: { kind: kind, semantic_id: semanticId, source_side: sourceSide },
        });
        return { ok: true, state: snapshot(), resolutions: this.resolutions() };
      },
      showView: function (viewKey, level) {
        var view = findView(viewKey, level);
        if (!view) return { ok: false, error: "Unknown paired diagram view" };
        push({ view_key: view.key, level: view.level, selection: null });
        return { ok: true, state: snapshot() };
      },
      drill: function (sourceSide, kind, semanticId) {
        var view = currentView();
        var resolution = sideResolution(view, sourceSide, kind, semanticId);
        var target = resolution.target;
        var choices = sortedDrillChoices(target);
        var requestedView = arguments.length > 3 ? arguments[3] : null;
        var requestedLevel = arguments.length > 4 ? arguments[4] : null;
        if (!choices.length) {
          return { ok: false, error: "No verified drill target is available" };
        }
        var choice = null;
        if (requestedView && requestedLevel) {
          choice = choices.find(function (row) {
            return row.view_key === requestedView && row.level === requestedLevel;
          }) || null;
          if (!choice) return { ok: false, error: "Verified drill choice is unavailable" };
        } else if (choices.length === 1) {
          choice = choices[0];
        } else {
          return {
            ok: false,
            needs_choice: true,
            error: "Choose a verified destination; this target appears in multiple views.",
            choices: choices,
          };
        }
        var destination = findView(choice.view_key, choice.level);
        if (!destination) return { ok: false, error: "Verified drill target is unavailable" };
        push({ view_key: destination.key, level: destination.level, selection: null });
        return { ok: true, state: snapshot() };
      },
      drillChoices: function (sourceSide, kind, semanticId) {
        var resolution = sideResolution(currentView(), sourceSide, kind, semanticId);
        return sortedDrillChoices(resolution.target);
      },
      back: function () {
        if (!state.history.length) return { ok: false, error: "No previous paired view" };
        var previous = state.history.pop();
        state.view_key = previous.view_key;
        state.level = previous.level;
        state.selection = previous.selection;
        return { ok: true, state: snapshot(), resolutions: this.resolutions() };
      },
      updatePayload: function (nextPayload) {
        views = comparisonViews(nextPayload);
        this.views = views;
        var surviving = findView(state.view_key, state.level);
        if (!surviving) {
          surviving = initialComparisonView(views, nextPayload);
          state.view_key = surviving ? surviving.key : null;
          state.level = surviving ? surviving.level : null;
          state.selection = null;
        } else if (state.selection && sideResolution(
          surviving,
          state.selection.source_side,
          state.selection.kind,
          state.selection.semantic_id
        ).state !== "present") {
          state.selection = null;
        }
        state.history = state.history.filter(function (entry) {
          return !!findView(entry.view_key, entry.level);
        });
        return { ok: true, state: snapshot(), resolutions: this.resolutions() };
      },
    };
  }

  function createSemanticThreadModel(payload, navigation, options) {
    options = options || {};
    var state = { threads: [], loading: false, error: null };

    function sideRecord(sideName) {
      return (payload.repositories || []).find(function (row) {
        return row.side === sideName;
      }) || null;
    }

    function repositoryFor(kind, sideName) {
      if (kind === "requirement") {
        var plan = payload.provenance && payload.provenance.plan;
        if (plan && plan.repository_key && plan.revision) return plan;
      }
      return sideRecord(sideName);
    }

    function sourceFor(kind, targetKey, sideName, viewKey, level) {
      if (kind === "requirement") {
        if ((payload.requirements || []).indexOf(targetKey) < 0) return null;
        return payload.diffs && payload.diffs.plan;
      }
      if (kind === "view") {
        var exactView = (payload.views || []).find(function (view) {
          return view.key === targetKey && view.level === level && view[sideName];
        });
        return exactView && exactView[sideName].svg;
      }
      if (kind !== "element" && kind !== "relationship") return null;
      var containing = (payload.views || []).find(function (view) {
        var side = view[sideName];
        return side && (side.targets || []).some(function (target) {
          return target.kind === kind && target.semantic_id === targetKey;
        });
      });
      return containing && containing[sideName].svg;
    }

    function buildAnchor(kind, targetKey, sideName, viewKey, level) {
      var repository = repositoryFor(kind, sideName);
      var source = sourceFor(kind, targetKey, sideName, viewKey, level);
      var diff = payload.diffs && payload.diffs.source;
      if (!repository || !source || typeof diff !== "string" || !diff) {
        return null;
      }
      var anchor = {
        version: 1,
        kind: kind,
        target_key: targetKey,
        view_key: kind === "view" ? targetKey : null,
        level: kind === "view" ? level : null,
        source_side: sideName,
        repository_key: repository.repository_key,
        revision: repository.revision,
        review_unit_id: payload.review_unit_id,
        reviewed_tuple_digest: payload.reviewed_tuple_digest,
        original_source_reference: source,
        original_diff_link: diff,
      };
      if (kind === "requirement") {
        var plan = payload.provenance && payload.provenance.plan;
        if (plan && typeof plan.path === "string" && plan.path) {
          anchor.source_path = plan.path;
          anchor.source_section = targetKey;
        }
      }
      return anchor;
    }

    function reviewedReplacement(anchor) {
      if (anchor.kind !== "element" && anchor.kind !== "relationship") return null;
      var identities = payload.diffs && payload.diffs.model && payload.diffs.model.identities;
      var replacement = (Array.isArray(identities) ? identities : []).find(function (row) {
        return row.kind === anchor.kind &&
          row.previous_semantic_id === anchor.target_key &&
          sourceFor(anchor.kind, row.semantic_id, anchor.source_side, null, null);
      });
      return replacement ? replacement.semantic_id : null;
    }

    function freshnessFor(anchor) {
      var repository = repositoryFor(anchor.kind, anchor.source_side);
      if (!repository) return ["outdated", "source_side_missing"];
      if (repository.repository_key !== anchor.repository_key) {
        return ["outdated", "repository_mismatch"];
      }
      if (repository.revision !== anchor.revision) {
        return ["outdated", "revision_mismatch"];
      }
      if (sourceFor(
        anchor.kind, anchor.target_key, anchor.source_side,
        anchor.view_key, anchor.level
      )) return ["current", null];
      if (reviewedReplacement(anchor)) return ["current", null];
      return ["outdated", "target_missing_or_renamed"];
    }

    function normalize(row, replies) {
      var anchor = row && (row.anchor || row.semantic_anchor);
      if (!anchor || row.parent) return null;
      var resolved = freshnessFor(anchor);
      return {
        id: row.id,
        body: row.body,
        author: row.author,
        state: row.state === "resolved" ? "resolved" : "open",
        blocking: row.blocking === true,
        anchor: anchor,
        freshness: row.freshness === "outdated" ? "outdated" : resolved[0],
        outdated_reason: row.freshness === "outdated" ?
          (row.outdated_reason || resolved[1]) : resolved[1],
        replies: (replies || []).map(function (reply) {
          return {
            id: reply.id,
            body: reply.body,
            author: reply.author,
            created: reply.created,
            state: reply.state === "resolved" ? "resolved" : "open",
          };
        }),
      };
    }

    function load() {
      state.loading = true;
      state.error = null;
      var request;
      if (!payload.owner_work_id || payload.approval_context === null) {
        request = Promise.resolve([]);
      } else if (Array.isArray(payload.semantic_threads)) {
        request = Promise.resolve(payload.semantic_threads);
      } else if (options.loadThreads) {
        request = Promise.resolve(options.loadThreads(payload));
      } else {
        request = fetch("/api/comments/" + encodeURIComponent(payload.owner_work_id), {
          signal: pageLoadSignal(),
        }).then(function (response) {
          if (!response.ok) throw new Error("Failed to load semantic threads (" + response.status + ")");
          return response.json();
        }).then(function (value) { return value.comments || []; });
      }
      return request.then(function (rows) {
        state.threads = groupCommentThreads(rows || []).map(function (thread) {
          return normalize(thread.root, thread.replies);
        }).filter(Boolean);
        state.loading = false;
        return state.threads;
      }).catch(function (error) {
        state.loading = false;
        state.error = error && error.message ? error.message : "Failed to load semantic threads";
        return state.threads;
      });
    }

    function create(anchor, body, blocking) {
      var request = {
        doc_id: payload.owner_work_id,
        section: "semantic-review",
        body: body,
        blocking: blocking === true,
        semantic_anchor: anchor,
      };
      if (options.createThread) return Promise.resolve(options.createThread(request));
      return fetch("/api/comment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
      }).then(function (response) {
        return response.json().then(function (value) {
          if (!response.ok || !value.ok) throw new Error(value.error || "Failed to post semantic thread");
          return value;
        });
      });
    }

    function perform(path, request, hookName) {
      if (typeof options[hookName] === "function") {
        return Promise.resolve(options[hookName](request));
      }
      return postJson(path, request);
    }

    function reply(threadId, body) {
      return perform("/api/comment", {
        doc_id: payload.owner_work_id,
        parent: threadId,
        body: body,
      }, "replyThread");
    }

    function resolve(threadId) {
      return perform("/api/comment/resolve", {
        doc_id: payload.owner_work_id,
        comment_id: threadId,
      }, "resolveThread");
    }

    function reopen(threadId) {
      return perform("/api/comment/reopen", {
        doc_id: payload.owner_work_id,
        comment_id: threadId,
      }, "reopenThread");
    }

    function navigate(thread) {
      if (!thread || thread.freshness !== "current") {
        return { ok: false, error: "Outdated targets retain their original links but cannot be selected." };
      }
      var anchor = thread.anchor;
      if (anchor.kind === "requirement") {
        return { ok: true, requirement: anchor.target_key };
      }
      if (anchor.kind === "view") {
        return navigation.showView(anchor.target_key, anchor.level);
      }
      var navigationTarget = sourceFor(
        anchor.kind, anchor.target_key, anchor.source_side, null, null
      ) ? anchor.target_key : reviewedReplacement(anchor);
      if (!navigationTarget) {
        return { ok: false, error: "Semantic target is no longer available." };
      }
      var location = (payload.views || []).find(function (view) {
        var side = view[anchor.source_side];
        return side && (side.targets || []).some(function (target) {
          return target.kind === anchor.kind && target.semantic_id === navigationTarget;
        });
      });
      if (!location) return { ok: false, error: "Semantic target is no longer available." };
      var moved = navigation.showView(location.key, location.level);
      if (!moved.ok) return moved;
      return navigation.select(anchor.kind, navigationTarget, anchor.source_side);
    }

    return {
      state: state,
      buildAnchor: buildAnchor,
      normalize: normalize,
      load: load,
      create: create,
      reply: reply,
      resolve: resolve,
      reopen: reopen,
      navigate: navigate,
    };
  }

  /**
   * Render one revision-pinned semantic C4 view.
   *
   * Pair coordination deliberately lives outside this primitive so the branch
   * architecture tab can use the same verified SVG binding, target list and
   * viewport behavior without pretending it has a counterpart.
   */
  var pinnedSvgCache = new Map();

  function createSemanticC4Viewer(options) {
    options = options || {};
    var doc = options.document || document;
    var container = options.container;
    var side = options.side;
    var sideName = options.sideName || "view";
    function drillChoices(target) {
      var order = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "codeViews"];
      var choices = sortedDrillChoices(target).filter(function (choice) {
        if (!options.view) return true;
        if (choice.scope_id && choice.scope_id !== (target.selection_id || target.semantic_id)) return false;
        return choice.view_key !== options.view.key &&
          (order.indexOf(choice.level) > order.indexOf(options.view.level));
      });
      if (!options.view) return choices;
      var nearest = Math.min.apply(null, choices.map(function (choice) {
        return order.indexOf(choice.level);
      }));
      return choices.filter(function (choice) { return order.indexOf(choice.level) === nearest; });
    }
    var destroyed = false;
    var svg = null;
    var bound = {};
    var originalViewBox = null;
    var currentViewBox = null;
    var drag = null;

    if (!container) throw new Error("A semantic C4 viewer container is required");

    function element(tag, className, text) {
      var value = doc.createElement(tag);
      value.className = className || "";
      if (text != null) value.textContent = String(text);
      return value;
    }

    function announce(message, isError) {
      if (options.status) {
        options.status.textContent = message || "";
        options.status.classList.toggle("error", !!isError);
      }
    }

    function parseViewBox(value) {
      var parts = String(value || "").trim().split(/[ ,]+/).map(Number);
      return parts.length === 4 && parts.every(Number.isFinite) &&
        parts[2] > 0 && parts[3] > 0 ? parts : null;
    }

    function setViewBox(box) {
      if (!svg || !box) return;
      currentViewBox = box.slice();
      svg.setAttribute("viewBox", currentViewBox.join(" "));
    }

    function fit() {
      if (originalViewBox) setViewBox(originalViewBox);
    }

    function zoom(factor) {
      if (!currentViewBox || !Number.isFinite(factor) || factor <= 0) return;
      var nextWidth = currentViewBox[2] / factor;
      var nextHeight = currentViewBox[3] / factor;
      var next = [
        currentViewBox[0] + (currentViewBox[2] - nextWidth) / 2,
        currentViewBox[1] + (currentViewBox[3] - nextHeight) / 2,
        nextWidth,
        nextHeight,
      ];
      setViewBox(next);
    }

    function targetKey(kind, semanticId) {
      return kind + "\u0000" + semanticId;
    }

    function targetLabel(target) {
      return target.label || target.semantic_id;
    }

    function emitSelection(target, source) {
      var detail = {
        kind: target.kind,
        semantic_id: target.semantic_id,
        side: sideName,
        target: target,
        source: source,
      };
      if (typeof options.onSelect === "function") options.onSelect(detail);
      if (container.dispatchEvent && typeof CustomEvent !== "undefined") {
        container.dispatchEvent(new CustomEvent("cascade:c4-selection", {
          bubbles: true,
          detail: detail,
        }));
      }
    }

    function emitDrill(target) {
      if (typeof options.onDrill === "function") {
        options.onDrill({
          kind: target.kind,
          semantic_id: target.semantic_id,
          side: sideName,
          target: target,
          choices: drillChoices(target),
        });
      }
    }

    function applyTargetState(hit, target) {
      hit.classList.add("semantic-c4-target", "paired-c4-target");
      hit.classList.add("semantic-c4-diff-" + (target.state || "unchanged"));
      hit.classList.toggle("semantic-c4-contains-changes", !!target.contains_changes);
      hit.setAttribute("data-contains-changes", String(!!target.contains_changes));
      hit.setAttribute("data-cascade-diff-state", target.state || "unchanged");
      hit.setAttribute("tabindex", "0");
      hit.setAttribute("role", "button");
      var expandable = target.kind === "element" && drillChoices(target).length > 0;
      hit.classList.toggle("semantic-c4-expandable", expandable);
      hit.setAttribute("aria-description", expandable ? "Open submodules" : "No deeper diagram available");
      if (expandable && doc.createElementNS) {
        var title = doc.createElementNS("http://www.w3.org/2000/svg", "title");
        title.textContent = options.selectOnClick ? "Select to inspect; Explore selected element opens submodules" :
          "▣ Open submodules — click to explore";
        hit.appendChild(title);
      }
      hit.setAttribute("aria-label", target.kind + " " + target.semantic_id);
      hit.setAttribute("aria-description", targetLabel(target) + ", " +
        (target.state || "unchanged") + (target.contains_changes ? ", contains changes in deeper views" : "") + (expandable ? ", open submodules" : ", no deeper diagram available"));
      var selected = options.selection &&
        options.selection.kind === target.kind &&
        options.selection.semantic_id === target.semantic_id;
      if (selected) {
        hit.classList.add("semantic-c4-target-selected", "paired-c4-target-selected");
        hit.setAttribute("aria-pressed", "true");
      } else {
        hit.setAttribute("aria-pressed", "false");
      }
      function choose(event) {
        if (event) event.stopPropagation();
        if (event && event.type === "click" && event.detail > 1) return;
        if (!options.selectOnClick && drillChoices(target).length && typeof options.onDrill === "function") emitDrill(target);
        else emitSelection(target, "svg");
      }
      hit.addEventListener("click", choose);
      hit.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          choose(event);
        }
      });
      if (!options.selectOnClick && drillChoices(target).length) {
        hit.addEventListener("dblclick", function (event) {
          event.preventDefault();
          emitDrill(target);
        });
      }
    }

    function loadSvg() {
      if (!side || typeof side.svg !== "string" || !side.svg.trim()) {
        return Promise.reject(new Error("Pinned diagram SVG is unavailable"));
      }
      if (side.svg.trim().charAt(0) === "<") return Promise.resolve(side.svg);
      var loader = options.loadSvg || function (url) {
        return fetch(url, { signal: pageLoadSignal() }).then(function (response) {
          if (!response.ok) throw new Error("Failed to load pinned diagram (" + response.status + ")");
          return response.text();
        });
      };
      if (options.loadSvg) return Promise.resolve(loader(side.svg));
      var key = side.svg;
      if (!pinnedSvgCache.has(key)) {
        var pending = Promise.resolve().then(function () { return loader(key); });
        pinnedSvgCache.set(key, pending);
        pending.catch(function () { pinnedSvgCache.delete(key); });
        if (pinnedSvgCache.size > 32) pinnedSvgCache.delete(pinnedSvgCache.keys().next().value);
      }
      return pinnedSvgCache.get(key);
    }

    function install(raw) {
      if (destroyed) return;
      var Parser = options.DOMParser ||
        (doc.defaultView && doc.defaultView.DOMParser) ||
        (typeof DOMParser !== "undefined" ? DOMParser : null);
      if (!Parser) throw new Error("SVG parsing is unavailable");
      var parsed = new Parser().parseFromString(raw, "image/svg+xml");
      if (parsed.querySelector("parsererror, script, foreignObject, iframe, object, embed")) {
        throw new Error("Pinned diagram SVG failed safety validation");
      }
      var parsedSvg = parsed.documentElement;
      if (!parsedSvg || String(parsedSvg.localName).toLowerCase() !== "svg") {
        throw new Error("Pinned diagram is not an SVG");
      }
      svg = doc.importNode ? doc.importNode(parsedSvg, true) : parsedSvg;
      // Renderer exports carry pixel sizes for a standalone image. The viewer
      // controls the viewport; retain the viewBox for fit, pan and zoom.
      if (svg.style) {
        svg.style.removeProperty("width");
        svg.style.removeProperty("height");
      }
      svg.classList.add("semantic-c4-svg", "paired-c4-svg");
      svg.setAttribute("role", "group");
      svg.setAttribute("aria-label", sideName + " semantic architecture diagram");
      var annotated = svg.querySelectorAll("[data-cascade-semantic-id]");
      for (var i = 0; i < annotated.length; i += 1) {
        var semanticId = annotated[i].getAttribute("data-cascade-semantic-id");
        var kind = annotated[i].getAttribute("data-cascade-model-kind");
        var key = targetKey(kind, semanticId);
        if (bound[key]) throw new Error("Diagram contains an ambiguous semantic hit target");
        bound[key] = annotated[i];
      }
      (side.targets || []).forEach(function (target) {
        var hit = bound[targetKey(target.kind, target.semantic_id)];
        if (!hit) throw new Error("Diagram is missing a verified semantic hit target");
        applyTargetState(hit, target);
      });
      originalViewBox = parseViewBox(svg.getAttribute("viewBox"));
      if (!originalViewBox) {
        var width = parseFloat(svg.getAttribute("width"));
        var height = parseFloat(svg.getAttribute("height"));
        if (width > 0 && height > 0) originalViewBox = [0, 0, width, height];
      }
      if (originalViewBox) setViewBox(parseViewBox(options.viewBox) || originalViewBox);
      canvas.replaceChildren ? canvas.replaceChildren(svg) : (canvas.innerHTML = "", canvas.appendChild(svg));

      if (doc.createElementNS) {
        svg.querySelectorAll(".semantic-c4-expandable").forEach(function (hit) {
          if (!hit.getBBox) return;
          var box = hit.getBBox();
          var badge = doc.createElementNS("http://www.w3.org/2000/svg", "text");
          badge.setAttribute("x", box.x + box.width - 12);
          badge.setAttribute("y", box.y + 26);
          badge.setAttribute("text-anchor", "end");
          badge.setAttribute("class", "semantic-c4-expand-badge");
          badge.textContent = "⊞ Explore";
          hit.appendChild(badge);
        });
      }

      svg.addEventListener("wheel", function (event) {
        if (!event.ctrlKey && !event.metaKey) return;
        event.preventDefault();
        zoom(event.deltaY < 0 ? 1.2 : 1 / 1.2);
      }, { passive: false });
      svg.addEventListener("pointerdown", function (event) {
        if (!currentViewBox || event.button !== 0 || event.target.closest(".semantic-c4-target")) return;
        drag = { x: event.clientX, y: event.clientY, box: currentViewBox.slice() };
        if (svg.setPointerCapture) svg.setPointerCapture(event.pointerId);
        svg.classList.add("semantic-c4-panning");
      });
      svg.addEventListener("pointermove", function (event) {
        if (!drag || !svg.clientWidth || !svg.clientHeight) return;
        setViewBox([
          drag.box[0] - (event.clientX - drag.x) * drag.box[2] / svg.clientWidth,
          drag.box[1] - (event.clientY - drag.y) * drag.box[3] / svg.clientHeight,
          drag.box[2], drag.box[3],
        ]);
      });
      function endPan() {
        drag = null;
        svg.classList.remove("semantic-c4-panning");
      }
      svg.addEventListener("pointerup", endPan);
      svg.addEventListener("pointercancel", endPan);
      var selected = options.selection && bound[targetKey(
        options.selection.kind, options.selection.semantic_id
      )];
      if (selected && options.selection.source_side === sideName && selected.focus) {
        try { selected.focus({ preventScroll: true }); } catch (_err) { selected.focus(); }
      }
      return api;
    }

    var toolbar = element("div", "semantic-c4-toolbar");
    [["Zoom out", function () { zoom(1 / 1.2); }],
      ["Zoom in", function () { zoom(1.2); }],
      ["Fit", fit]].forEach(function (row) {
      var button = element("button", "semantic-c4-viewport-control", row[0]);
      button.type = "button";
      button.addEventListener("click", row[1]);
      toolbar.appendChild(button);
    });
    toolbar.appendChild(element("span", "semantic-c4-navigation-hint", options.selectOnClick ?
      "Select an element to inspect changes. Use Explore selected element to open its submodules." :
      "Click marked modules to explore deeper diagrams. Use Semantic targets to inspect their details."));
    container.appendChild(toolbar);
    var canvas = element("div", "semantic-c4-canvas paired-c4-canvas");
    canvas.setAttribute("aria-label", sideName + " diagram");
    canvas.appendChild(element("p", "paired-c4-loading", "Loading pinned diagram…"));
    container.appendChild(canvas);

    var semanticList = element("details", "semantic-c4-targets");
    semanticList.appendChild(element("summary", "", "Semantic targets (" +
      ((side && side.targets && side.targets.length) || 0) + ")"));
    var list = element("ul", "semantic-c4-target-list");
    (side && side.targets || []).forEach(function (target) {
      var item = element("li", "semantic-c4-target-row semantic-c4-diff-" +
        (target.state || "unchanged"));
      var select = element("button", "semantic-c4-target-button",
        target.kind + ": " + targetLabel(target) + " · " + (target.state || "unchanged") +
        (target.contains_changes ? " · contains changes" : ""));
      select.type = "button";
      select.addEventListener("click", function () { emitSelection(target, "list"); });
      item.appendChild(select);
      if (target.kind === "relationship" && (target.source || target.destination)) {
        item.appendChild(element("span", "semantic-c4-relationship-details",
          " " + (target.source || "?") + " → " + (target.destination || "?")));
      }
      var choices = drillChoices(target);
      if (choices.length) {
        var drill = element("button", "semantic-c4-drill", choices.length === 1 ?
          "Open " + (choices[0].label || choices[0].view_key) :
          "Choose destination (" + choices.length + ")");
        drill.type = "button";
        drill.title = choices.length === 1 ? "Open the verified containing view" :
          "This target is present in multiple verified views";
        drill.addEventListener("click", function () { emitDrill(target); });
        item.appendChild(drill);
      }
      list.appendChild(item);
    });
    semanticList.appendChild(list);
    container.appendChild(semanticList);

    var api = {
      ready: loadSvg().then(install).catch(function (error) {
        if (destroyed) return api;
        canvas.replaceChildren ? canvas.replaceChildren() : (canvas.innerHTML = "");
        canvas.appendChild(element("p", "paired-c4-unsupported",
          "Interaction unsupported: " + error.message));
        announce("Diagram interaction is unavailable; inspect the source diff below.", true);
        return api;
      }),
      selectTarget: function (kind, semanticId) {
        Object.keys(bound).forEach(function (key) {
          var selected = key === targetKey(kind, semanticId);
          bound[key].classList.toggle("semantic-c4-target-selected", selected);
          bound[key].classList.toggle("paired-c4-target-selected", selected);
          bound[key].setAttribute("aria-pressed", String(selected));
        });
      },
      drillTarget: function (kind, semanticId) {
        var target = (side.targets || []).find(function (item) {
          return item.kind === kind && item.semantic_id === semanticId;
        });
        if (!target || !drillChoices(target).length) return false;
        emitDrill(target);
        return true;
      },
      fit: fit,
      zoomIn: function () { zoom(1.2); },
      zoomOut: function () { zoom(1 / 1.2); },
      focusTarget: function (kind, semanticId) {
        var hit = bound[targetKey(kind, semanticId)];
        if (hit && hit.focus) hit.focus();
        return !!hit;
      },
      getViewBox: function () { return currentViewBox && currentViewBox.slice(); },
      destroy: function () { destroyed = true; drag = null; },
    };
    return api;
  }

  function renderUnifiedDiff(doc, text) {
    var table = doc.createElement("table");
    table.className = "review-document-diff";
    table.setAttribute("aria-label", "Document changes: minus marks removals, plus marks additions");
    var lines = String(text).split("\n");
    var oldLine = 0, newLine = 0;
    var marks = {};
    // Pair replacement lines within a hunk. Highlight the changed characters,
    // retaining their common prefix and suffix for small edits.
    for (var i = 0; i < lines.length; i += 1) {
      if (lines[i][0] !== "-" || lines[i].slice(0, 3) === "---") continue;
      var removed = [], added = [], end = i;
      while (end < lines.length && lines[end][0] === "-") removed.push(end++);
      while (end < lines.length && lines[end][0] === "+") added.push(end++);
      for (var j = 0; j < Math.min(removed.length, added.length); j += 1) {
        var a = lines[removed[j]].slice(1), b = lines[added[j]].slice(1);
        var prefix = 0, suffix = 0;
        while (prefix < a.length && prefix < b.length && a[prefix] === b[prefix]) prefix += 1;
        while (suffix < a.length - prefix && suffix < b.length - prefix &&
            a[a.length - suffix - 1] === b[b.length - suffix - 1]) suffix += 1;
        marks[removed[j]] = [prefix, a.length - suffix];
        marks[added[j]] = [prefix, b.length - suffix];
      }
      i = end - 1;
    }
    lines.forEach(function (line, index) {
      if (index === lines.length - 1 && !line) return;
      var hunk = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(line);
      var header = hunk || /^(---|\+\+\+|\\)/.test(line);
      if (hunk) { oldLine = Number(hunk[1]); newLine = Number(hunk[2]); }
      var kind = header ? "header" : line[0] === "+" ? "added" : line[0] === "-" ? "removed" : "context";
      var row = doc.createElement("tr");
      row.className = "review-diff-" + kind;
      [header || kind === "added" ? "" : oldLine++,
        header || kind === "removed" ? "" : newLine++].forEach(function (number) {
        var cell = doc.createElement("td"); cell.className = "review-diff-line-number";
        cell.textContent = String(number); row.appendChild(cell);
      });
      var content = doc.createElement("td");
      var code = doc.createElement("code");
      var change = marks[index];
      if (change && change[0] !== change[1]) {
        [line.slice(0, change[0] + 1), line.slice(change[0] + 1, change[1] + 1),
          line.slice(change[1] + 1)].forEach(function (part, position) {
          var span = doc.createElement("span"); span.textContent = part;
          if (position === 1) span.className = "review-diff-inline";
          code.appendChild(span);
        });
      } else code.textContent = line;
      content.appendChild(code);
      var before = doc.createElement("td"), after = doc.createElement("td");
      before.className = "review-diff-before";
      after.className = "review-diff-after";
      if (header) { content.colSpan = 2; row.appendChild(content); }
      else {
        if (kind !== "added") before.appendChild(code.cloneNode(true));
        if (kind !== "removed") after.appendChild(code);
        row.appendChild(before); row.appendChild(after);
      }
      table.appendChild(row);
    });
    return table;
  }

  function highlightComparison(body, text, changedLines, className) {
    var starts = blockLineNumbersForBody(text);
    var children = Array.prototype.slice.call(body.children);
    children.forEach(function (child, index) {
      var start = starts[index], end = starts[index + 1] || String(text).split("\n").length + 1;
      if (start && changedLines.some(function (line) { return line >= start && line < end; })) {
        child.classList.add(className);
      }
    });
  }

  function appendChangeNavigation(doc, panel, body, className) {
    var changes = Array.prototype.slice.call(body.querySelectorAll("." + className));
    if (!changes.length) return;
    var controls = doc.createElement("nav");
    controls.className = "review-change-navigation";
    controls.setAttribute("aria-label", "Document changes");
    var status = doc.createElement("span");
    status.setAttribute("aria-live", "polite");
    status.textContent = changes.length + (changes.length === 1 ? " changed block" : " changed blocks");
    var index = -1;
    [-1, 1].forEach(function (direction) {
      var button = doc.createElement("button");
      button.type = "button";
      button.textContent = direction < 0 ? "Previous change" : "Next change";
      button.addEventListener("click", function () {
        if (index >= 0) changes[index].classList.remove("review-change-active");
        index = index < 0 ? (direction > 0 ? 0 : changes.length - 1) :
          (index + direction + changes.length) % changes.length;
        var target = changes[index];
        target.classList.add("review-change-active");
        target.setAttribute("tabindex", "-1");
        target.focus({ preventScroll: true });
        target.scrollIntoView({ block: "center", behavior: "auto" });
        status.textContent = "Change " + (index + 1) + " of " + changes.length;
      });
      controls.appendChild(button);
    });
    controls.appendChild(status);
    panel.insertBefore(controls, body);
  }

  function renderDocumentComparison(doc, comparison, proposedBody) {
    var columns = doc.createElement("div");
    columns.className = "review-rendered-columns";
    ["current", "proposed"].forEach(function (side) {
      var panel = doc.createElement("article");
      panel.className = "plan-body review-rendered-" + (side === "current" ? "before" : "after");
      var heading = doc.createElement("h4");
      heading.textContent = side === "current" ? "Current" : "Proposed";
      panel.appendChild(heading);
      var body = side === "proposed" && proposedBody ? proposedBody : doc.createElement("div");
      body.classList.add("review-rendered-body");
      panel.appendChild(body);
      columns.appendChild(panel);
      var text = comparison[side] || "";
      var changed = comparison[side === "current" ? "removed_lines" : "added_lines"] || [];
      var className = side === "current" ? "review-change-removed" : "review-change-added";
      if (side === "proposed" && proposedBody) {
        highlightComparison(body, text, changed, className);
        appendChangeNavigation(doc, panel, body, className);
      } else if (doc.defaultView && text) {
        renderPlanBody(body, text).then(function () {
          highlightComparison(body, text, changed, className);
          appendChangeNavigation(doc, panel, body, className);
        });
      } else {
        body.textContent = text;
      }
      var descriptor = comparison[side + "_side"];
      if (!text && descriptor && descriptor.present) body.textContent = "Empty document.";
      else if (!text) body.textContent = side === "current" ? "Not present in current revision." : "Removed in proposed revision.";
    });
    return columns;
  }

  // One controller per review. Only verified, finished members survive selection changes.
  function createC4Selection(payload, navigation, options, render) {
    var cache = new Map();
    var active;
    var timer;
    var pair;
    var failure;

    function cancel() {
      clearTimeout(timer);
      if (active) active.controller.abort();
      active = null;
      failure = null;
    }

    function select(retry) {
      var view = navigation.currentView();
      var pins = payload.snapshot_ids;
      if (!view || !pins || !payload.project_comparison) {
        cancel();
        return;
      }
      var identity = JSON.stringify([payload.owner_work_id, pins.current, pins.proposed]);
      if (identity !== pair) {
        cancel();
        cache.clear();
        pair = identity;
      }
      var key = JSON.stringify([view.key, view.level]);
      if (active && active.key === key && !retry) return;
      cancel();
      if (cache.has(key)) return;
      var request = { key: key, controller: new AbortController() };
      active = request;
      function load() {
        if (active !== request || !options.current()) return;
        options.loadDraft({ view: view, pins: pins, retry: retry, signal: request.controller.signal })
          .then(function (result) {
            if (active !== request || !options.current()) return;
            if (result.newer_revision_available) payload.newer_revision_available = true;
            if (result.state === "pending") {
              timer = setTimeout(load, 2000);
              return;
            }
            var detail = result.views && result.views[0];
            if (result.state !== "ready" || !detail || result.views.length !== 1 ||
                detail.key !== view.key || detail.level !== view.level ||
                (!detail.combined && !detail.combined_empty)) {
              throw new Error(result.comparison_render_message || result.summary || "Diagram unavailable.");
            }
            cache.set(key, Object.assign({}, view, detail));
            hydrate();
            render();
          }).catch(function (error) {
            if (active !== request || !options.current()) return;
            failure = error.message || "Diagram unavailable.";
            render();
          });
        retry = false;
      }
      load();
    }

    function hydrate() {
      var pins = payload.snapshot_ids;
      if (pins && pair === JSON.stringify([payload.owner_work_id, pins.current, pins.proposed])) {
        payload.views = payload.views.map(function (entry) {
          return cache.get(JSON.stringify([entry.key, entry.level])) || entry;
        });
      }
      navigation.updatePayload(payload);
    }

    return { select: select, cancel: cancel, hydrate: hydrate, error: function () { return failure; } };
  }

  function initPairedC4Review(payload, options) {
    options = options || {};
    var doc = options.document || document;
    var host = options.host || doc.getElementById("paired-c4-review");
    if (!host || !payload) return null;
    var navigation = createPairedNavigation(payload);
    var linkedView = options.linkedView;
    function restoreView() {
      if (!linkedView || payload.state !== "ready") return;
      navigation.showView(linkedView.key, linkedView.level);
      linkedView = null;
    }
    restoreView();
    var selection = options.current && createC4Selection(payload, navigation, options, render);
    var threadModel = createSemanticThreadModel(payload, navigation, options);
    var selectedDesignPath = null;
    var pendingAnchor = null;
    var pendingDrill = null;
    var pendingThreadDraft = "";
    var pendingThreadBlocking = false;
    var pendingThreadNeedsReview = false;
    var pendingThreadReviewMessage = "";
    var replyDrafts = {};
    var diagramViewers = [];
    var diagramViewports = new Map();
    var documentation = {
      open: false,
      side: null,
      loadingKey: null,
      cache: {},
      errors: {},
      previews: {},
      diffs: {},
    };
    var refreshTimer = null;
    var refreshInFlight = false;
    var stopped = false;
    var tabGeneration = 0;
    var draftRequested = !!payload.project_comparison;
    var latestDraftRequested = false;
    var loadingLatest = false;
    var draftError = null;
    var draftConflict = false;
    host.hidden = false;

    function node(tag, className, text) {
      var el = doc.createElement(tag);
      el.className = className || "";
      if (text != null) el.textContent = String(text);
      return el;
    }

    function clear(element) {
      if (element.replaceChildren) element.replaceChildren();
      else element.innerHTML = "";
    }

    function appendReferences(parent, heading, values) {
      var rows = Array.isArray(values) ? values : [];
      if (!rows.length) return;
      var group = node("div", "paired-c4-reference-group");
      group.appendChild(node("strong", "", heading + ": "));
      rows.forEach(function (value, index) {
        if (index) group.appendChild(node("span", "", ", "));
        var reference = node("span", heading === "Requirements" ?
          "paired-c4-requirement" : "paired-c4-reference", value);
        if (heading === "Requirements") {
          reference.setAttribute("data-requirement-id", value);
          reference.setAttribute("tabindex", "-1");
        }
        group.appendChild(reference);
      });
      parent.appendChild(group);
    }

    function appendDiffs(parent) {
      var diffs = payload.diffs || {};
      if (!["source", "model", "plan"].some(function (key) { return diffs[key] != null; }) &&
          !(Array.isArray(diffs.resources) && diffs.resources.length)) return;
      var details = node("details", "paired-c4-diffs");
      details.appendChild(node("summary", "", "Reviewed diffs"));
      var list = node("dl", "paired-c4-diff-list");
      ["source", "model", "plan"].forEach(function (name) {
        var value = payload.diffs && payload.diffs[name];
        if (value == null) return;
        list.appendChild(node("dt", "", name));
        list.appendChild(node(
          "dd", "paired-c4-diff-value",
          typeof value === "string" ? value : JSON.stringify(value, null, 2)
        ));
      });
      details.appendChild(list);
      var resources = payload.diffs && payload.diffs.resources;
      if (Array.isArray(resources) && resources.length) {
        var links = node("ul", "paired-c4-resource-links");
        resources.forEach(function (resource) {
          if (resource.kind === "design_diff") return;
          var item = node("li", "");
          appendLink(
            item,
            "paired-c4-resource-link",
            "Download source " + (resource.kind || "diff"),
            resource.url
          );
          links.appendChild(item);
        });
        details.appendChild(links);
      }
      parent.appendChild(details);
    }

    function appendResources(parent) {
      if (!Array.isArray(payload.resources) || !payload.resources.length) return;
      var details = node("details", "paired-c4-resources");
      details.appendChild(node("summary", "", "Pinned readable resources"));
      var links = node("ul", "paired-c4-resource-links");
      payload.resources.forEach(function (resource) {
        if (resource.kind === "design_diff") return;
        var item = node("li", "");
        var label = (/_diff$/.test(resource.kind || "") ? "Download source " : "Open ") + (resource.kind || "resource");
        if (resource.side) label += " (" + resource.side + ")";
        if (resource.path) label += " — " + resource.path;
        if (resource.historical) label += " (published version; review is stale)";
        appendLink(item, "paired-c4-resource-link", label, resource.url);
        item.appendChild(node("p", "paired-c4-revision", "Revision: " + resource.revision));
        if (resource.kind === "design") {
          var preview = node("button", "paired-c4-context-preview", "Read published design");
          preview.type = "button";
          preview.addEventListener("click", function () { previewMarkdown(resource.url); });
          item.appendChild(preview);
          appendDocumentationPreview(item, resource.url);
        }
        links.appendChild(item);
      });
      details.appendChild(links);
      details.open = true;
      parent.appendChild(details);
    }

    function appendDesignDiff(parent) {
      if (payload.design_no_change_reason) {
        parent.appendChild(node("p", "paired-c4-summary",
          "Published reason to keep DESIGN.md unchanged. " + payload.design_no_change_reason));
      }
      var comparison = options.comparison;
      if (comparison && comparison.state === "draft") {
        parent.appendChild(node("p", "paired-c4-summary", comparison.message));
        parent.appendChild(node("p", "paired-c4-revision",
          comparison.current_revision + " → " + comparison.proposed_revision));
        if (!comparison.designs.length) parent.appendChild(node("p", "", "No committed DESIGN.md changes against the branch base."));
        var layout = node("div", "review-design-browser");
        var tree = node("nav", "review-design-tree");
        tree.setAttribute("aria-label", "Design document directories");
        tree.appendChild(node("h3", "", "Modules"));
        tree.appendChild(node("p", "review-design-legend", "Green: new · Amber: changed · Red: removed · Gray: unchanged"));
        var detail = node("section", "review-design-changes");
        var items = comparison.design_tree || comparison.designs.map(function (item) {
          return { path: item.path, state: item.state || (!item.current ? "added" : !item.proposed ? "removed" : "changed") };
        });
        var root = { name: ".", children: new Map() };
        items.forEach(function (item) {
          var parts = item.path.split("/").slice(0, -1), branch = root;
          parts.forEach(function (part) {
            if (!branch.children.has(part)) branch.children.set(part, { name: part, children: new Map() });
            branch = branch.children.get(part);
          });
          branch.design = item;
        });
        var buttons = [];
        function select(path) {
          selectedDesignPath = path;
          buttons.forEach(function (button) { button.setAttribute("aria-pressed", String(button.getAttribute("data-design-path") === path)); });
          detail.innerHTML = "";
          var item = comparison.designs.find(function (entry) { return entry.path === path; });
          if (!item) return;
          detail.appendChild(node("h3", "", item.path));
          detail.appendChild(renderDocumentComparison(doc, item));
        }
        function appendBranch(branch, parent) {
          var li = node("li", "");
          var item = branch.design;
          var changed = item && item.state !== "unchanged";
          var label = node(changed ? "button" : "span", "review-design-module", branch.name + (item ? " · " + item.state : ""));
          label.setAttribute("data-design-state", item ? item.state : "unchanged");
          if (item) label.title = item.path;
          if (changed) {
            label.type = "button";
            label.setAttribute("data-design-path", item.path);
            label.addEventListener("click", function () { select(item.path); });
            buttons.push(label);
          }
          li.appendChild(label);
          if (branch.children.size) {
            var children = node("ul", "");
            Array.from(branch.children.values()).sort(function (a, b) { return a.name.localeCompare(b.name); }).forEach(function (child) { appendBranch(child, children); });
            li.appendChild(children);
          }
          parent.appendChild(li);
        }
        var list = node("ul", "");
        appendBranch(root, list);
        tree.appendChild(list);
        layout.appendChild(tree); layout.appendChild(detail); parent.appendChild(layout);
        var initial = comparison.designs.find(function (item) { return item.path === selectedDesignPath; }) || comparison.designs[0];
        if (initial) select(initial.path);
        return;
      }
      var resource = (payload.resources || []).find(function (row) { return row.kind === "design_diff"; });
      if (!resource) { parent.appendChild(node("p", "", "No published DESIGN.md comparison is available for this review.")); return; }
      var url = safeUrl(resource.url);
      if (!url) return;
      var section = node("section", "review-design-changes");
      section.appendChild(node("h3", "", "Design document changes"));
      section.appendChild(node("p", "paired-c4-revision", resource.path + " · " +
        (resource.before_revision || "empty file") + " → " + resource.revision));
      if (resource.baseline_kind === "proposal_parent") {
        section.appendChild(node("p", "", "Compared with the proposal commit’s parent; no accepted design baseline is recorded."));
      }
      if (resource.historical) section.appendChild(node("p", "", "Published proposal — this review needs republication."));
      var result = documentation.diffs[url];
      if (!result) {
        documentation.diffs[url] = { loading: true };
        Promise.resolve().then(function () {
          return typeof options.loadDocumentationMarkdown === "function" ?
            options.loadDocumentationMarkdown(url) :
            fetch(url, { signal: pageLoadSignal() }).then(function (response) {
              if (!response.ok) throw new Error("Unable to load document changes (" + response.status + ")");
              return response.text();
            });
        }).then(function (text) {
          documentation.diffs[url] = { text: String(text) };
        }).catch(function (error) {
          documentation.diffs[url] = { error: error.message || "Unable to load document changes." };
        }).finally(function () { if (!stopped) render(); });
        result = documentation.diffs[url];
      }
      if (result.loading) section.appendChild(node("p", "", "Loading document changes…"));
      else if (result.error) section.appendChild(node("p", "paired-c4-context-error", result.error));
      else if (!result.text.trim()) section.appendChild(node("p", "", "No changes to this design document."));
      else {
        var scroll = node("div", "review-diff-scroll");
        scroll.setAttribute("tabindex", "0");
        var columns = node("div", "review-rendered-columns");
        ["before", "after"].forEach(function (side) {
          var lines = result.text.split("\n").filter(function (line) {
            return !/^(---|\+\+\+|@@|\\)/.test(line) &&
              (line[0] === " " || line[0] === (side === "before" ? "-" : "+"));
          }).map(function (line) { return line.slice(1); });
          var panel = node("article", "plan-body review-rendered-" + side);
          panel.appendChild(node("h4", "", side === "before" ? "Before" : "After"));
          var body = node("div", "review-rendered-body");
          body.innerHTML = markdownToHtml(lines.join("\n"));
          if (doc.defaultView) setTimeout(function () { renderPlanBody(body, lines.join("\n")); }, 0);
          panel.appendChild(body);
          columns.appendChild(panel);
        });
        scroll.appendChild(columns);
        var source = node("details", "review-source-diff");
        source.appendChild(node("summary", "", "Source changes with highlights"));
        source.appendChild(renderUnifiedDiff(doc, result.text));
        scroll.appendChild(source);
        section.appendChild(scroll);
      }
      parent.appendChild(section);
    }

    function appendLink(parent, className, label, href) {
      var url = safeUrl(href);
      if (!url) {
        parent.appendChild(node("span", className, label + ": " + href));
        return;
      }
      var link = node("a", className, label);
      link.href = url;
      parent.appendChild(link);
    }

    function documentationSelection() {
      var view = navigation.currentView();
      if (!view) return null;
      var selected = navigation.state.selection;
      var side = selected && selected.source_side;
      if (!side || !view[side]) side = documentation.side;
      if (!side || !view[side]) side = view.proposed ? "proposed" : "current";
      if (!view[side]) return null;
      return {
        side: side,
        view_key: view.key,
        level: view.level,
        kind: selected ? selected.kind : "view",
        target: selected ? selected.semantic_id : null,
      };
    }

    function documentationKey(selection) {
      return reviewTupleKey(payload) + "\u0000" + [
        selection.side, selection.view_key, selection.level,
        selection.kind, selection.target || "",
      ].join("\u0000");
    }

    function documentationUrl(selection) {
      var base = safeUrl(payload.documentation_context_url);
      if (!base) return null;
      var separator = base.indexOf("?") === -1 ? "?" : "&";
      var query = [
        ["side", selection.side],
        ["view", selection.view_key],
        ["level", selection.level],
        ["kind", selection.kind],
      ];
      if (selection.target) query.push(["target", selection.target]);
      return base + separator + query.map(function (row) {
        return encodeURIComponent(row[0]) + "=" + encodeURIComponent(row[1]);
      }).join("&");
    }

    function requestDocumentation(selection) {
      var key = documentationKey(selection);
      if (documentation.cache[key] || documentation.loadingKey === key) return;
      var url = documentationUrl(selection);
      if (!url) {
        documentation.errors[key] = "Pinned documentation context is unavailable.";
        return;
      }
      documentation.loadingKey = key;
      delete documentation.errors[key];
      var request = typeof options.loadDocumentationContext === "function" ?
        options.loadDocumentationContext(selection, url, payload) :
        fetch(url, { signal: pageLoadSignal() }).then(function (response) {
          if (!response.ok) {
            throw new Error("Failed to load documentation context (" + response.status + ")");
          }
          return response.json();
        });
      Promise.resolve(request).then(function (value) {
        documentation.cache[key] = value;
      }).catch(function (error) {
        documentation.errors[key] = error && error.message ? error.message :
          "Failed to load documentation context";
      }).finally(function () {
        if (documentation.loadingKey === key) documentation.loadingKey = null;
        var active = documentationSelection();
        if (!stopped && documentation.open && active && documentationKey(active) === key) render();
      });
    }

    function previewMarkdown(url) {
      var safe = safeUrl(url);
      if (!safe || documentation.previews[safe]) return;
      documentation.previews[safe] = { loading: true };
      var request = typeof options.loadDocumentationMarkdown === "function" ?
        options.loadDocumentationMarkdown(safe) :
        fetch(safe, { signal: pageLoadSignal() }).then(function (response) {
          if (!response.ok) throw new Error("Failed to load source (" + response.status + ")");
          return response.text();
        });
      Promise.resolve(request).then(function (text) {
        documentation.previews[safe] = { text: String(text) };
      }).catch(function (error) {
        documentation.previews[safe] = {
          error: error && error.message ? error.message : "Failed to load source",
        };
      }).finally(function () { if (!stopped) render(); });
    }

    function appendDocumentationPreview(parent, url) {
      var preview = documentation.previews[safeUrl(url)];
      if (!preview) return;
      if (preview.loading) {
        parent.appendChild(node("p", "paired-c4-context-loading", "Loading source section…"));
        return;
      }
      if (preview.error) {
        parent.appendChild(node("p", "paired-c4-context-error", preview.error));
        return;
      }
      var content = node("div", "paired-c4-context-markdown");
      var rendered = markdownToHtml(preview.text);
      if (rendered == null) content.textContent = preview.text;
      else content.innerHTML = rendered;
      parent.appendChild(content);
    }

    function appendContextDocument(parent, row, selection) {
      var item = node("article", "paired-c4-context-document paired-c4-context-" +
        (row.state || "missing"));
      item.setAttribute("data-document-id", row.document_id || "");
      item.appendChild(node(
        "h5", "paired-c4-context-document-title",
        (row.document_id || "Unknown") + " · " + (row.kind || "document")
      ));
      if (row.title && row.title !== row.document_id) {
        item.appendChild(node("p", "paired-c4-context-document-name", row.title));
      }
      var stateText = row.state || "missing";
      if (row.reason) stateText += " · " + row.reason;
      item.appendChild(node("p", "paired-c4-context-state", stateText));
      if (row.source) {
        item.appendChild(node(
          "p", "paired-c4-context-source",
          row.source.repository_key + " @ " + row.source.revision + " · " +
            row.source.path + (row.source.section ? " · § " + row.source.section : "")
        ));
      }
      var evidence = (row.provenance || []).map(function (entry) {
        return entry.relation + " · " + entry.evidence_id;
      });
      if (evidence.length) {
        item.appendChild(node(
          "p", "paired-c4-context-evidence", "Verified by " + evidence.join(", ")
        ));
      }
      var resources = row.resources || {};
      var actions = node("div", "paired-c4-context-actions");
      [
        ["section_url", "Open source section"],
        ["current_url", "Open current document"],
        ["proposed_url", "Open proposed document"],
        ["document_url", "Open full document"],
        ["diff_url", "Open current/proposed diff"],
      ].forEach(function (entry) {
        if (resources[entry[0]]) appendLink(
          actions, "paired-c4-context-link", entry[1], resources[entry[0]]
        );
      });
      if (resources.section_url && row.state !== "missing") {
        var preview = node("button", "paired-c4-context-preview", "Preview source section");
        preview.type = "button";
        preview.addEventListener("click", function () { previewMarkdown(resources.section_url); });
        actions.appendChild(preview);
      }
      if (row.kind === "requirement" && row.state === "available") {
        var anchor = threadModel.buildAnchor(
          "requirement", row.document_id, selection.side, null, null
        );
        anchorButton(actions, "Comment on requirement", anchor);
      }
      if (actions.children.length) item.appendChild(actions);
      appendDocumentationPreview(item, resources.section_url);
      parent.appendChild(item);
    }

    function appendContextCollection(parent, heading, rows, selection, emptyText) {
      var section = node("section", "paired-c4-context-group");
      section.appendChild(node("h4", "paired-c4-context-group-heading", heading));
      if (!Array.isArray(rows) || !rows.length) {
        section.appendChild(node("p", "paired-c4-context-empty", emptyText));
      } else {
        rows.forEach(function (row) { appendContextDocument(section, row, selection); });
      }
      parent.appendChild(section);
    }

    function appendDesignCollection(parent, heading, rows, emptyText) {
      var section = node("section", "paired-c4-context-group");
      section.appendChild(node("h4", "paired-c4-context-group-heading", heading));
      if (!Array.isArray(rows) || !rows.length) {
        section.appendChild(node("p", "paired-c4-context-empty", emptyText));
      } else {
        rows.forEach(function (row) {
          var design = node("article", "paired-c4-context-design paired-c4-context-" +
            (row.state || "missing"));
          design.appendChild(node(
            "p", "paired-c4-context-design-path",
            (row.design_owner_directory || ".") + "/DESIGN.md · owns " +
              (row.code_directory || ".")
          ));
          design.appendChild(node(
            "p", "paired-c4-context-state",
            (row.state || "missing") + (row.reason ? " · " + row.reason : "")
          ));
          if (row.document_url) appendLink(
            design, "paired-c4-context-link", "Open owning design", row.document_url
          );
          section.appendChild(design);
        });
      }
      parent.appendChild(section);
    }

    function renderDocumentationPanel(parent) {
      var panel = node("aside", "paired-c4-context");
      panel.setAttribute("aria-label", "Requirements and decisions");
      var heading = node("div", "paired-c4-context-heading");
      heading.appendChild(node("h3", "", "Requirements & decisions"));
      var toggle = node(
        "button", "paired-c4-context-toggle", documentation.open ? "Hide" : "Load context"
      );
      toggle.type = "button";
      toggle.setAttribute("aria-expanded", documentation.open ? "true" : "false");
      toggle.addEventListener("click", function () {
        documentation.open = !documentation.open;
        render();
      });
      heading.appendChild(toggle);
      panel.appendChild(heading);
      if (!documentation.open) {
        panel.appendChild(node(
          "p", "paired-c4-context-lazy",
          "Pinned document metadata and Markdown load only when requested."
        ));
        parent.appendChild(panel);
        return;
      }
      var selection = documentationSelection();
      if (!selection) {
        panel.appendChild(node("p", "paired-c4-context-error", "No reviewed side is available."));
        parent.appendChild(panel);
        return;
      }
      documentation.side = selection.side;
      var sides = node("div", "paired-c4-context-sides");
      ["current", "proposed"].forEach(function (sideName) {
        var view = navigation.currentView();
        if (!view || !view[sideName]) return;
        var resolution = navigation.resolutions();
        if (navigation.state.selection && resolution &&
            resolution[sideName].state !== "present") return;
        var button = node("button", "paired-c4-context-side", sideName);
        button.type = "button";
        button.disabled = sideName === selection.side;
        button.addEventListener("click", function () {
          documentation.side = sideName;
          if (navigation.state.selection) navigation.state.selection.source_side = sideName;
          render();
        });
        sides.appendChild(button);
      });
      panel.appendChild(sides);
      panel.appendChild(node(
        "p", "paired-c4-context-selection",
        selection.side + " · " + selection.view_key + " · " + selection.level + " · " +
          selection.kind + (selection.target ? " " + selection.target : "")
      ));
      var key = documentationKey(selection);
      var value = documentation.cache[key];
      if (!value && !documentation.errors[key]) requestDocumentation(selection);
      if (!value) {
        panel.appendChild(node(
          "p",
          documentation.errors[key] ? "paired-c4-context-error" : "paired-c4-context-loading",
          documentation.errors[key] || "Loading pinned context…"
        ));
        if (documentation.errors[key]) {
          var retryContext = node("button", "paired-c4-context-retry", "Retry context");
          retryContext.type = "button";
          retryContext.onclick = function () {
            delete documentation.errors[key];
            render();
          };
          panel.appendChild(retryContext);
        }
        parent.appendChild(panel);
        return;
      }
      var targetSelected = selection.kind !== "view";
      if (targetSelected && value.mapping_state === "unmapped") {
        panel.appendChild(node(
          "p", "paired-c4-context-unmapped",
          "Unmapped target: no verified explicit requirement or decision link."
        ));
      }
      if (targetSelected) appendContextCollection(
        panel, "Explicit target links", value.explicit_target_links, selection,
        "No explicit target coverage. View and ownership context remain separate."
      );
      appendContextCollection(
        panel, "View links", value.view_links, selection,
        "No verified documents are linked to this view."
      );
      appendDesignCollection(
        panel, "Owning designs (context, not coverage)", value.owner_context,
        "No owning design context is available."
      );
      if (!targetSelected || (value.broader_index || []).length) appendDesignCollection(
        panel, "Broader context index", value.broader_index,
        "No broader context is available in this bounded result."
      );
      parent.appendChild(panel);
    }

    function beginThread(anchor) {
      reviewTab = "c4";
      pendingAnchor = anchor;
      pendingThreadNeedsReview = false;
      pendingThreadReviewMessage = "";
      render();
    }

    function reviewTupleKey(value) {
      return String(value && value.review_unit_id || "") + "\u0000" +
        String(value && value.reviewed_tuple_digest || "");
    }

    function refreshPendingAnchor() {
      if (!pendingAnchor) return false;
      var updated = threadModel.buildAnchor(
        pendingAnchor.kind,
        pendingAnchor.target_key,
        pendingAnchor.source_side,
        pendingAnchor.view_key,
        pendingAnchor.level
      );
      if (!updated) {
        pendingThreadReviewMessage =
          "This target is not present in the updated review. Cancel and select a current target.";
        return false;
      }
      pendingAnchor = updated;
      pendingThreadNeedsReview = false;
      pendingThreadReviewMessage = "Target reviewed against the updated tuple.";
      return true;
    }

    function runThreadAction(action, threadId, body) {
      threadModel.state.error = null;
      return threadModel[action](threadId, body).then(function () {
        if (action === "reply") replyDrafts[threadId] = "";
        return threadModel.load();
      }).then(render).catch(function (error) {
        threadModel.state.error = error && error.message ? error.message :
          "Failed to update semantic thread";
        render();
      });
    }

    function anchorButton(parent, label, anchor) {
      if (!anchor) return;
      var button = node("button", "paired-c4-comment-target", label);
      button.type = "button";
      button.addEventListener("click", function () { beginThread(anchor); });
      parent.appendChild(button);
    }

    function renderThreadPanel() {
      if (payload.approval_context === null) return;
      var panel = node("section", "paired-c4-threads");
      panel.appendChild(node("h3", "paired-c4-threads-heading", "Semantic review threads"));

      var shortcuts = node("div", "paired-c4-thread-shortcuts");
      var view = navigation.currentView();
      (payload.requirements || []).forEach(function (requirement) {
        ["current", "proposed"].forEach(function (sideName) {
          var anchor = threadModel.buildAnchor("requirement", requirement, sideName, null, null);
          anchorButton(shortcuts, "Comment on " + requirement + " (" + sideName + ")", anchor);
        });
      });
      if (view) {
        ["current", "proposed"].forEach(function (sideName) {
          anchorButton(
            shortcuts,
            "Comment on " + sideName + " view",
            threadModel.buildAnchor("view", view.key, sideName, view.key, view.level)
          );
        });
      }
      var selection = navigation.state.selection;
      if (selection) {
        anchorButton(
          shortcuts,
          "Comment on selected " + selection.kind,
          threadModel.buildAnchor(
            selection.kind, selection.semantic_id, selection.source_side, null, null
          )
        );
      }
      panel.appendChild(shortcuts);

      if (pendingAnchor) {
        var form = node("form", "paired-c4-thread-compose");
        form.appendChild(node(
          "p", "paired-c4-thread-target",
          pendingAnchor.kind + " " + pendingAnchor.target_key + " · " +
            pendingAnchor.source_side + " · " +
            pendingAnchor.repository_key + " @ " + pendingAnchor.revision
        ));
        form.appendChild(node(
          "p", "paired-c4-thread-tuple",
          "Review tuple " + pendingAnchor.review_unit_id + " · " +
            pendingAnchor.reviewed_tuple_digest
        ));
        if (pendingThreadNeedsReview) {
          var staleDraft = node(
            "p", "paired-c4-thread-draft-review",
            "The displayed review tuple changed. Review this target before posting the preserved draft."
          );
          staleDraft.setAttribute("role", "alert");
          form.appendChild(staleDraft);
          var reviewTarget = node("button", "paired-c4-thread-review-target", "Review updated target");
          reviewTarget.type = "button";
          reviewTarget.addEventListener("click", function () {
            refreshPendingAnchor();
            render();
          });
          form.appendChild(reviewTarget);
        }
        if (pendingThreadReviewMessage) {
          form.appendChild(node(
            "p", "paired-c4-thread-review-message", pendingThreadReviewMessage
          ));
        }
        var body = node("textarea", "paired-c4-thread-body");
        body.rows = 3;
        body.required = true;
        body.value = pendingThreadDraft;
        body.setAttribute("aria-label", "Semantic comment");
        body.addEventListener("input", function () { pendingThreadDraft = body.value; });
        form.appendChild(body);
        var blockingLabel = node("label", "paired-c4-thread-blocking", " Blocking");
        var blocking = node("input", "");
        blocking.type = "checkbox";
        blocking.checked = pendingThreadBlocking;
        blocking.addEventListener("change", function () {
          pendingThreadBlocking = blocking.checked;
        });
        blockingLabel.insertBefore(blocking, blockingLabel.children[0] || null);
        form.appendChild(blockingLabel);
        var send = node("button", "paired-c4-thread-send", "Post thread");
        send.type = "submit";
        send.disabled = pendingThreadNeedsReview;
        form.appendChild(send);
        var cancel = node("button", "", "Cancel");
        cancel.type = "button";
        cancel.addEventListener("click", function () {
          pendingAnchor = null;
          pendingThreadDraft = "";
          pendingThreadBlocking = false;
          pendingThreadNeedsReview = false;
          pendingThreadReviewMessage = "";
          render();
        });
        form.appendChild(cancel);
        form.addEventListener("submit", function (event) {
          event.preventDefault();
          if (pendingThreadNeedsReview) return;
          var text = String(body.value || "").trim();
          if (!text) return;
          send.disabled = true;
          threadModel.create(pendingAnchor, text, blocking.checked).then(function () {
            pendingAnchor = null;
            pendingThreadDraft = "";
            pendingThreadBlocking = false;
            pendingThreadNeedsReview = false;
            pendingThreadReviewMessage = "";
            return threadModel.load();
          }).then(render).catch(function (error) {
            send.disabled = false;
            threadModel.state.error = error.message || "Failed to post semantic thread";
            render();
          });
        });
        panel.appendChild(form);
      }

      if (threadModel.state.error) {
        panel.appendChild(node("p", "paired-c4-thread-error", threadModel.state.error));
      }
      var list = node("div", "paired-c4-thread-list");
      threadModel.state.threads.forEach(function (thread) {
        var item = node("article", "paired-c4-thread paired-c4-thread-" + thread.freshness);
        item.setAttribute("data-thread-id", thread.id || "");
        var anchor = thread.anchor;
        item.appendChild(node(
          "h4", "paired-c4-thread-title",
          anchor.kind + " " + anchor.target_key
        ));
        item.appendChild(node(
          "p", "paired-c4-thread-state",
          thread.state + (thread.blocking ? " · blocking" : " · non-blocking") +
            " · " + thread.freshness
        ));
        if (thread.freshness === "outdated") {
          item.appendChild(node(
            "p", "paired-c4-thread-outdated",
            "Outdated: " + (thread.outdated_reason || "target is no longer current")
          ));
          if (thread.blocking && thread.state !== "resolved") {
            item.appendChild(node(
              "p", "paired-c4-thread-outdated-blocking",
              "This outdated thread remains blocking until it is resolved."
            ));
          }
        }
        item.appendChild(node("p", "paired-c4-thread-body-text", thread.body));
        var replies = node("div", "paired-c4-thread-replies");
        (thread.replies || []).forEach(function (reply) {
          var entry = node("article", "paired-c4-thread-reply");
          entry.setAttribute("data-reply-id", reply.id || "");
          entry.appendChild(node(
            "p", "paired-c4-thread-reply-meta", (reply.author || "unknown") + " replied"
          ));
          entry.appendChild(node("p", "paired-c4-thread-reply-body", reply.body));
          replies.appendChild(entry);
        });
        item.appendChild(replies);
        item.appendChild(node(
          "p", "paired-c4-thread-revision",
          anchor.source_side + " · " + anchor.repository_key + " @ " + anchor.revision
        ));
        var links = node("p", "paired-c4-thread-links");
        appendLink(links, "paired-c4-thread-source", "Original source", anchor.original_source_reference);
        links.appendChild(node("span", "", " · "));
        appendLink(links, "paired-c4-thread-diff", "Original diff", anchor.original_diff_link);
        item.appendChild(links);
        if (thread.freshness === "current") {
          var open = node("button", "paired-c4-thread-open", "Open target");
          open.type = "button";
          open.addEventListener("click", function () {
            var result = threadModel.navigate(thread);
            if (result.ok) {
              render();
              if (result.requirement && host.querySelectorAll) {
                var requirement = Array.prototype.find.call(
                  host.querySelectorAll("[data-requirement-id]"),
                  function (item) {
                    return item.getAttribute("data-requirement-id") === result.requirement;
                  }
                );
                if (requirement) {
                  requirement.classList.add("paired-c4-requirement-selected");
                  if (requirement.focus) requirement.focus();
                }
              }
            }
          });
          item.appendChild(open);
        }
        if (thread.state === "open") {
          var replyForm = node("form", "paired-c4-thread-reply-form");
          var replyBody = node("textarea", "paired-c4-thread-reply-body-input");
          replyBody.rows = 2;
          replyBody.required = true;
          replyBody.value = replyDrafts[thread.id] || "";
          replyBody.setAttribute("aria-label", "Reply to semantic thread");
          replyBody.addEventListener("input", function () {
            replyDrafts[thread.id] = replyBody.value;
          });
          replyForm.appendChild(replyBody);
          var replySend = node("button", "paired-c4-thread-reply-send", "Reply");
          replySend.type = "submit";
          replyForm.appendChild(replySend);
          replyForm.addEventListener("submit", function (event) {
            event.preventDefault();
            var replyText = String(replyBody.value || "").trim();
            if (!replyText) return;
            replySend.disabled = true;
            runThreadAction("reply", thread.id, replyText);
          });
          item.appendChild(replyForm);
          var resolve = node("button", "paired-c4-thread-resolve", "Resolve");
          resolve.type = "button";
          resolve.addEventListener("click", function () {
            resolve.disabled = true;
            runThreadAction("resolve", thread.id);
          });
          item.appendChild(resolve);
        } else {
          var reopen = node("button", "paired-c4-thread-reopen", "Reopen");
          reopen.type = "button";
          reopen.addEventListener("click", function () {
            reopen.disabled = true;
            runThreadAction("reopen", thread.id);
          });
          item.appendChild(reopen);
        }
        list.appendChild(item);
      });
      if (!threadModel.state.loading && !threadModel.state.error && !threadModel.state.threads.length) {
        list.appendChild(node("p", "paired-c4-thread-empty", "No semantic threads yet."));
      }
      panel.appendChild(list);
      host.appendChild(panel);
    }

    function renderComparison(parent, view, status) {
      var side = view.combined;
      var sideName = "combined";
      var card = node("section", "paired-c4-side paired-c4-side-combined");
      card.setAttribute("data-side", sideName);
      card.appendChild(node("h3", "paired-c4-side-heading", "Architecture changes"));
      if (selection && payload.project_comparison) {
        card.appendChild(node("p", "paired-c4-revision", view.key));
      }
      ["current", "proposed"].forEach(function (name) {
        if (view[name]) card.appendChild(node("p", "paired-c4-revision",
          name + ": " + view[name].repository_key + " @ " + view[name].revision));
      });
      if (view.combined_empty) {
        card.appendChild(node("p", "paired-c4-empty", "No elements in this view in either revision."));
        parent.appendChild(card);
        return;
      }
      if (!side && selection && payload.project_comparison) {
        status.textContent = selection.error() || "Loading diagram " + view.key + "…";
        if (selection.error()) {
          var retry = node("button", "paired-c4-retry", "Retry diagram");
          retry.type = "button";
          retry.addEventListener("click", function () {
            selection.select(true);
            render();
          });
          card.appendChild(retry);
        }
        parent.appendChild(card);
        return;
      }
      if (!side) {
        card.appendChild(node("p", "paired-c4-loading", payload.comparison_render_message ||
          payload.summary || "Preparing the combined architecture changes…"));
        parent.appendChild(card);
        return;
      }
      var viewerHost = node("div", "semantic-c4-viewer");
      card.appendChild(viewerHost);
      parent.appendChild(card);
      // Viewports belong to one immutable diagram, independently on each side.
      var viewportKey = JSON.stringify([
        sideName, view.key, view.level, side.repository_key, side.revision, side.svg,
      ]);
      var viewer = createSemanticC4Viewer({
        viewBox: diagramViewports.get(viewportKey),
        document: doc,
        container: viewerHost,
        side: side,
        view: view,
        sideName: sideName,
        selection: navigation.state.selection && (function () {
          var selected = side.targets.find(function (target) {
            return target.kind === navigation.state.selection.kind &&
              target.selection_id === navigation.state.selection.semantic_id &&
              target.source_side === navigation.state.selection.source_side;
          });
          return selected && { kind: selected.kind, semantic_id: selected.semantic_id };
        })(),
        status: status,
        loadSvg: options.loadSvg,
        DOMParser: options.DOMParser,
        onSelect: function (detail) {
          var result = navigation.select(detail.kind, detail.target.selection_id, detail.target.source_side);
          if (!result.ok) {
            status.textContent = result.error;
            status.classList.add("error");
            return;
          }
          pendingDrill = null;
          if (typeof options.onSelection === "function") {
            options.onSelection(detail, result);
          }
          render();
        },
        onDrill: function (detail) {
          var choice = preferredDrillChoice(detail.choices, navigation.views, detail.target.source_side);
          if (choice) {
            var moved = navigation.drill(
              detail.target.source_side, detail.kind, detail.target.selection_id, choice.view_key, choice.level
            );
            if (moved.ok) {
              pendingDrill = null;
              render();
            }
            return;
          }
          pendingDrill = Object.assign({}, detail, {
            side: detail.target.source_side, semantic_id: detail.target.selection_id,
          });
          render();
          var drillRequest = pendingDrill;
          var revealChoices = function () {
            if (pendingDrill !== drillRequest || reviewTab !== "c4") return;
            var chooser = host.querySelector(".paired-c4-drill-choices");
            if (!chooser) return;
            if (chooser.scrollIntoView) chooser.scrollIntoView({ block: "center" });
            var first = chooser.querySelector(".paired-c4-drill-choice");
            if (first && first.focus) first.focus({ preventScroll: true });
          };
          if (doc.defaultView && doc.defaultView.requestAnimationFrame) doc.defaultView.requestAnimationFrame(revealChoices);
          else revealChoices();
        },
      });
      diagramViewers.push({ key: viewportKey, viewer: viewer });
    }

    function preserveDiagramViewports() {
      diagramViewers.forEach(function (entry) {
        var box = entry.viewer.getViewBox();
        if (box) diagramViewports.set(entry.key, box);
        entry.viewer.destroy();
      });
      diagramViewers = [];
      // Bound history across navigation and revision changes.
      while (diagramViewports.size > 32) {
        diagramViewports.delete(diagramViewports.keys().next().value);
      }
    }

    function renderContents() {
      preserveDiagramViewports();
      clear(host);
      var heading = node("div", "paired-c4-heading");
      var title = node("div", "");
      title.appendChild(node("h2", "", payload.publishedComparison ?
        "Published architecture review" : "Project architecture comparison"));
      var noDiagramChange = payload.architecture_impact === "no_diagram_change" ||
        payload.state === "no_diagram_change";
      var awaitingProject = typeof options.loadDraft === "function" && !payload.project_comparison;
      title.appendChild(node("p", "paired-c4-summary", awaitingProject ?
        "Comparing the current project with its proposed architecture." : noDiagramChange ?
        "No C4 diagram changes proposed." : payload.state === "stale_revision" ?
          "Architecture review needs republication." : payload.summary || "No semantic summary supplied."));
      heading.appendChild(title);
      host.appendChild(heading);
      if (payload.publishedComparison) host.appendChild(node("p", "paired-c4-summary",
        "Showing the published review. A draft comparison is unavailable."));
      if (draftError) host.appendChild(node("p", "paired-c4-error", draftError));
      var status = node("p", "paired-c4-status");
      status.setAttribute("role", "status");
      host.appendChild(status);
      if (awaitingProject) {
        if (draftConflict || draftError) {
          status.textContent = draftConflict
            ? "Reconcile the proposal with the current project, then retry the comparison."
            : "Project architecture comparison could not be loaded. Retrying shortly.";
          var retry = node("button", "paired-c4-retry", "Retry comparison");
          retry.type = "button";
          retry.addEventListener("click", function () {
            retry.disabled = true;
            refresh();
          });
          host.appendChild(retry);
        } else {
          status.textContent = "Loading the current project and its projected architecture…";
        }
        return;
      }
      if (payload.project_revisions) {
        host.appendChild(node("p", "paired-c4-project-baseline",
          "Current: " + (payload.project_revisions.current_branch || "project integration branch") +
          ". Proposed: the current project with this work's committed architecture proposal applied."));
      }
      if (payload.newer_revision_available) {
        var outdated = node("p", "paired-c4-status", "The project or proposal has advanced. This comparison is pinned to an older revision pair.");
        if (typeof options.loadDraft === "function") {
          var latest = node("button", "paired-c4-refresh-latest", "Compare latest revisions");
          latest.type = "button";
          latest.disabled = latestDraftRequested;
          latest.addEventListener("click", function () {
            latest.disabled = true;
            if (selection) selection.cancel();
            latestDraftRequested = true;
            draftRequested = true;
            draftConflict = false;
            refresh();
          });
          outdated.appendChild(latest);
        }
        host.appendChild(outdated);
      }
      if (draftConflict) {
        status.textContent = "Reconcile the proposal with the current project, then retry the comparison.";
      } else if (payload.comparison_render_message) {
        status.textContent = payload.comparison_render_message;
      } else if (payload.state === "pending") {
        status.textContent = payload.summary || "Preparing pinned architecture diagrams…";
      }

      if (selection && draftRequested && (draftError || ["render_failed", "render_unavailable"].includes(payload.state))) {
        var retryInventory = node("button", "paired-c4-retry", "Retry inventory");
        retryInventory.addEventListener("click", function () {
          retryInventory.disabled = true;
          refresh();
        });
        host.appendChild(retryInventory);
      }
      if (payload.state === "error") {
        host.appendChild(node("p", "paired-c4-error", payload.error || "Paired diagram review is unavailable."));
        appendDiffs(host);
        appendResources(host);

        renderThreadPanel();
        return;
      }
      if (!navigation.views.length) {
        var emptyMessage = payload.state === "unchanged" ?
          "No diagram changes." :
          (payload.reason || payload.message ||
            "No paired diagram views are available (" + payload.state + ").");
        if (payload.state === "partial_acceptance") {
          emptyMessage = "Partial acceptance remains pending. " +
            (payload.summary || "Code and documentation have not both landed.");
        }
        if (payload.state === "stale_revision") {
          emptyMessage = "This review must be republished against the current plan. " +
            "Any published design below is historical evidence, not an approved current design.";
        } else if (noDiagramChange) {
          emptyMessage = "";
        }
        if (emptyMessage === (payload.summary || "")) emptyMessage = "";
        if (emptyMessage) {
          host.appendChild(node(
            "p", "paired-c4-empty",
            emptyMessage
          ));
        }
        if (noDiagramChange) {
          host.appendChild(node("p", "paired-c4-impact", payload.impact_reason ||
            payload.reason || "The proposal updates documentation without changing the C4 model."));
        }

        appendResources(host);
        appendDiffs(host);
        renderThreadPanel();
        return;
      }

      var controls = node("div", "paired-c4-controls");
      var parents = parentViews(navigation.views, navigation.currentView());
      var up = node("button", "paired-c4-up", "↑ Level up");
      up.type = "button";
      up.disabled = !parents.length;
      up.addEventListener("click", function () {
        var parent = preferredParentView(parents, navigation.state.history);
        if (parent) {
          pendingDrill = null;
          navigation.showView(parent.key, parent.level);
          render();
          return;
        }
        var existing = controls.querySelector(".paired-c4-parent-choices");
        if (existing) {
          existing.remove();
          up.setAttribute("aria-expanded", "false");
          return;
        }
        var group = node("div", "paired-c4-parent-choices");
        group.setAttribute("role", "group");
        group.setAttribute("aria-label", "Choose a parent diagram");
        group.appendChild(node("span", "", "Choose a parent diagram:"));
        parents.forEach(function (candidate) {
          var choice = node("button", "paired-c4-parent-choice", candidate.key);
          choice.type = "button";
          choice.addEventListener("click", function () {
            pendingDrill = null;
            navigation.showView(candidate.key, candidate.level);
            render();
          });
          group.appendChild(choice);
        });
        group.addEventListener("keydown", function (event) {
          if (event.key === "Escape") {
            event.preventDefault();
            group.remove();
            up.setAttribute("aria-expanded", "false");
            if (up.focus) up.focus();
          }
        });
        controls.appendChild(group);
        up.setAttribute("aria-expanded", "true");
        if (group.scrollIntoView) group.scrollIntoView({block: "nearest"});
        var first = group.querySelector("button");
        if (first && first.focus) first.focus({preventScroll: true});
      });
      controls.appendChild(up);
      var label = node("label", "paired-c4-view-label", "View ");
      var select = node("select", "paired-c4-view-select");
      navigation.views.forEach(function (view) {
        var option = node("option", "", view.key + " · " + c4LevelLabel(view.level) + " · " + view.state + (view.contains_changes ? " · changes below" : ""));
        option.value = view.key + "\u0000" + view.level;
        option.setAttribute("data-view-state", view.state || "unchanged");
        option.setAttribute("data-changed", view.state !== "unchanged" ? "true" : "false");
        option.selected = view.key === navigation.state.view_key && view.level === navigation.state.level;
        select.appendChild(option);
      });
      select.addEventListener("change", function () {
        var parts = select.value.split("\u0000");
        if (navigation.showView(parts[0], parts[1]).ok) render();
      });
      label.appendChild(select);
      controls.appendChild(label);
      host.appendChild(controls);

      if (pendingDrill) {
        var chooser = node("div", "paired-c4-drill-choices");
        var targetName = pendingDrill.target && pendingDrill.target.label || pendingDrill.semantic_id;
        chooser.setAttribute("role", "region");
        chooser.setAttribute("aria-label", "Choose a view for " + targetName);
        chooser.addEventListener("keydown", function (event) {
          if (event.key === "Escape") {
            event.preventDefault();
            pendingDrill = null;
            render();
            var viewSelect = host.querySelector(".paired-c4-view-select");
            if (viewSelect && viewSelect.focus) viewSelect.focus();
          }
        });
        chooser.appendChild(node(
          "p", "paired-c4-drill-explanation",
          targetName + " has multiple detailed views. Choose one to continue."
        ));
        pendingDrill.choices.forEach(function (choice) {
          var choiceButton = node(
            "button", "paired-c4-drill-choice",
            choice.label || choice.view_key + " (" + choice.level + ")"
          );
          choiceButton.type = "button";
          choiceButton.addEventListener("click", function () {
            var result = navigation.drill(
              pendingDrill.side,
              pendingDrill.kind,
              pendingDrill.semantic_id,
              choice.view_key,
              choice.level
            );
            if (result.ok) {
              pendingDrill = null;
              render();
            }
          });
          chooser.appendChild(choiceButton);
        });
        var cancelDrill = node("button", "paired-c4-drill-cancel", "Cancel");
        cancelDrill.type = "button";
        cancelDrill.addEventListener("click", function () { pendingDrill = null; render(); });
        chooser.appendChild(cancelDrill);
        host.appendChild(chooser);
      }

      var view = navigation.currentView();
      var workspace = node("div", "paired-c4-workspace");
      var diagrams = node("div", "paired-c4-diagrams");
      diagrams.classList.add("c4-single-diagram");
      renderComparison(diagrams, view, status);
      workspace.appendChild(diagrams);
      workspace.classList.add("paired-c4-full-width");
      host.appendChild(workspace);

      var resolutions = navigation.resolutions();
      if (resolutions) {
        var inspected = navigation.state.selection;
        var displayed = view.combined && view.combined.targets.find(function (target) {
          return target.kind === inspected.kind && target.selection_id === inspected.semantic_id &&
            target.source_side === inspected.source_side;
        });
        if (displayed) resolutions = {
          current: { state: displayed.before ? "present" : "absent" },
          proposed: { state: displayed.after ? "present" : "absent" },
        };
        status.textContent = inspected.kind + " " + inspected.semantic_id +
          " — current: " + resolutions.current.state +
          ", proposed: " + resolutions.proposed.state;
        status.classList.toggle(
          "paired-c4-status-absent",
          resolutions.current.state === "absent" || resolutions.proposed.state === "absent"
        );
      }
      if (navigation.state.selection && view.combined) {
        var selected = view.combined.targets.find(function (target) {
          return target.kind === navigation.state.selection.kind &&
            target.selection_id === navigation.state.selection.semantic_id &&
            target.source_side === navigation.state.selection.source_side;
        });
        if (selected) {
          var details = node("section", "c4-change-details");
          details.appendChild(node("h3", "", (selected.label || selected.semantic_id) + " · " + selected.state));
          var canExplore = selected.kind === "element" && sortedDrillChoices(selected).some(function (choice) {
            return choice.view_key !== view.key && c4Levels.indexOf(choice.level) > c4Levels.indexOf(view.level) &&
              (!choice.scope_id || choice.scope_id === selected.selection_id);
          });
          if (canExplore) {
            var explore = node("button", "c4-explore-selection", "Explore selected element");
            explore.type = "button";
            explore.addEventListener("click", function () {
              diagramViewers.forEach(function (entry) { entry.viewer.drillTarget(selected.kind, selected.semantic_id); });
            });
            details.appendChild(explore);
          }
          var columns = node("div", "review-rendered-columns");
          ["before", "after"].forEach(function (name) {
            var column = node("article", "c4-change-detail");
            column.appendChild(node("h4", "", name === "before" ? "Before" : "After"));
            var target = selected[name];
            if (!target) column.appendChild(node("p", "", "Not present in this view."));
            else {
              ["label", "semantic_id", "type", "description", "technology", "tags", "url", "parent", "source", "destination", "source_path", "source_symbol", "properties"].forEach(function (field) {
                if (target[field] == null || target[field] === "") return;
                column.appendChild(node("p", "", field.replace(/_/g, " ") + ": " +
                  (typeof target[field] === "object" ? JSON.stringify(target[field]) : target[field])));
              });
            }
            if (target && target.source_path) {
              if (/^\/api\/architecture\/resources\/[A-Za-z0-9_-]+\/[A-Za-z0-9_-]+$/.test(target.source_url)) {
                var source = node("a", "", "Open pinned source");
                source.href = target.source_url;
                source.target = "_blank";
                source.rel = "noopener";
                column.appendChild(source);
              } else column.appendChild(node("p", "", "Pinned source unavailable."));
            }
            columns.appendChild(column);
          });
          details.appendChild(columns);
          host.appendChild(details);
        }
      }
      var meta = node("div", "paired-c4-review-meta");
      appendReferences(meta, "Requirements", payload.requirements);
      appendReferences(meta, "Decisions", payload.decisions);
      var legend = node("ul", "paired-c4-legend");
      (payload.legend || []).forEach(function (item) {
        legend.appendChild(node("li", "paired-c4-legend-" + item.state, item.state + ": " + item.meaning));
      });
      legend.appendChild(node("li", "paired-c4-legend-descendant", "Red = removed, green = added, amber = changed. Unchanged elements provide context. Dashed amber = changes in a deeper view. Select a target to inspect before and after."));
      if (legend.children.length) meta.appendChild(legend);
      appendResources(meta);
      appendDiffs(meta);
      host.appendChild(meta);

      renderThreadPanel();
    }

    var reviewTab = options.initialTab || (host.parentNode ? "work" : "c4");
    var tabBar = node("nav", "review-tabs");
    tabBar.setAttribute("aria-label", "Review sections");
    var designPanel = options.designPanel || node("section", "review-design-panel");
    if (host.parentNode) {
      if (!options.replaceTabs) host.parentNode.insertBefore(tabBar, host);
      if (!options.designPanel) host.parentNode.insertBefore(designPanel, host);
    }
    var contextPanel = designPanel;
    if (options.designPanel) {
      contextPanel = node("div");
      designPanel.appendChild(contextPanel);
    }
    function updateTabs() {
      host.hidden = reviewTab !== "c4";
      designPanel.hidden = reviewTab !== "design";
      var work = doc.getElementById && (doc.getElementById("plan-comparison") || doc.getElementById("plan-body"));
      if (work) work.hidden = reviewTab !== "work";
      Array.prototype.forEach.call(tabBar.children, function (button) {
        button.setAttribute("aria-pressed", String(button.getAttribute("data-review-tab") === reviewTab));
      });
    }
    [["work", "Epic / feature / task"], ["design", "DESIGN.md changes"], ["c4", "C4 diagrams"]].forEach(function (entry) {
      var button = node("button", "", entry[1]);
      button.type = "button";
      button.setAttribute("data-review-tab", entry[0]);
      button.addEventListener("click", function () {
        if (reviewTab === entry[0]) return;
        reviewTab = entry[0];
        tabGeneration++;
        if (options.onTab) options.onTab(reviewTab);
        if (options.initialTab) scheduleRefresh();
        if (reviewTab === "c4" && typeof options.loadDraft === "function" &&
            (!draftRequested || !selection || !navigation.views.length)) {
          draftRequested = true;
          refresh();
        }
        render();
      });
      tabBar.appendChild(button);
    });
    function render() {
      if (stopped) return;
      if (reviewTab === "c4") {
        var focused = host.contains && host.contains(doc.activeElement) && doc.activeElement.className;
        if (selection && !latestDraftRequested && !loadingLatest) selection.select(false);
        if (options.saveView && navigation.currentView() && payload.snapshot_ids && !loadingLatest) {
          options.saveView(navigation.currentView(), payload.snapshot_ids);
        }
        renderContents();
        if (focused && /^(paired-c4-view-select|paired-c4-retry|paired-c4-refresh-latest)$/.test(focused)) {
          var control = host.querySelector("." + focused) || host.querySelector(".paired-c4-view-select");
          if (control && control.focus) control.focus({ preventScroll: true });
        }
      } else if (selection) selection.cancel();
      clear(contextPanel);
      if (reviewTab === "design") {
        if (!options.designPanel) appendDesignDiff(designPanel);
        if (!payload.draft) renderDocumentationPanel(contextPanel);
      }
      updateTabs();
    }

    if (options.replaceTabs) {
      var restoreFocus = options.replaceTabs.contains(doc.activeElement);
      options.replaceTabs.replaceWith(tabBar);
      if (restoreFocus) tabBar.querySelector('[data-review-tab="' + reviewTab + '"]').focus();
    }
    if (reviewTab === "c4" && options.initialTab && options.loadDraft && !payload.project_comparison) {
      draftRequested = true;
      refresh();
    }
    render();
    threadModel.load().then(render);
    function scheduleRefresh() {
      if (refreshTimer !== null) clearTimeout(refreshTimer);
      refreshTimer = null;
      if (draftConflict || (selection && draftRequested && payload.state !== "pending" &&
          (payload.state !== "ready" || payload.newer_revision_available))) return;
      if (stopped || (options.initialTab && reviewTab !== "c4")) return;
      if (typeof options.refreshPayload !== "function" && typeof options.loadDraft !== "function") return;
      refreshTimer = setTimeout(refresh, Math.max(5000, options.refreshIntervalMs || 15000));
    }
    function refresh() {
      var loader = draftRequested ? options.loadDraft : options.refreshPayload;
      if (stopped || refreshInFlight || typeof loader !== "function") {
        scheduleRefresh();
        return Promise.resolve(null);
      }
      if (doc.hidden === true) {
        scheduleRefresh();
        return Promise.resolve(null);
      }
      refreshInFlight = true;
      var token = tabGeneration;
      var latest = loader === options.loadDraft && latestDraftRequested;
      loadingLatest = latest;
      if (latest) latestDraftRequested = false;
      return Promise.resolve().then(function () {
        if (latest) return loader({ latest: true });
        if (loader === options.loadDraft && ["render_failed", "render_unavailable"].includes(payload.state)) return loader({ retry: true });
        return loader();
      }).then(function (nextPayload) {
        // A publication request may have started before the user opened C4.
        // Never let that response replace the project comparison.
        if (stopped || token !== tabGeneration) return null;
        if (draftRequested && loader !== options.loadDraft) return options.loadDraft();
        return nextPayload;
      }, function (error) {
        if (stopped || token !== tabGeneration) return null;
        if (draftRequested && loader !== options.loadDraft) return options.loadDraft();
        throw error;
      }).then(function (nextPayload) {
        if (!nextPayload || stopped || token !== tabGeneration) return null;
        if (payload.publishedComparison || nextPayload.publishedComparison) {
          // The split fallback belongs to this viewer, not the publication API.
          nextPayload = Object.assign({}, nextPayload, { publishedComparison: true });
          options.loadDraft = null;
          draftRequested = false;
        }
        draftError = null;
        draftConflict = false;
        // A pinned ready inventory is immutable except for the newer-revision notice.
        if (selection && draftRequested && !latest && payload.state === "ready" &&
            nextPayload.state === "ready" && payload.snapshot_ids && nextPayload.snapshot_ids &&
            payload.snapshot_ids.current === nextPayload.snapshot_ids.current &&
            payload.snapshot_ids.proposed === nextPayload.snapshot_ids.proposed) {
          if (nextPayload.newer_revision_available) {
            payload.newer_revision_available = true;
            render();
          }
          return nextPayload;
        }
        var tupleChanged = reviewTupleKey(payload) !== reviewTupleKey(nextPayload);
        // Preserve the object identity captured by the semantic-thread model.
        Object.keys(payload).forEach(function (key) { delete payload[key]; });
        Object.keys(nextPayload).forEach(function (key) { payload[key] = nextPayload[key]; });
        loadingLatest = false;
        if (selection) selection.hydrate();
        else navigation.updatePayload(payload);
        restoreView();
        if (tupleChanged && pendingAnchor) {
          pendingThreadNeedsReview = true;
          pendingThreadReviewMessage = "";
        }
        return threadModel.load().then(function () {
          render();
          return nextPayload;
        });
      }).catch(function (error) {
        if (stopped || token !== tabGeneration) return null;
        // Keep the last verified page usable while exposing the refresh failure.
        threadModel.state.error = error && error.message ? error.message :
          "Failed to refresh architecture review";
        if (draftRequested) {
          draftError = threadModel.state.error;
          draftConflict = Boolean(error && error.status === 409);
        }
        loadingLatest = false;
        render();
        return null;
      }).finally(function () {
        loadingLatest = false;
        refreshInFlight = false;
        if (!stopped && (latestDraftRequested || (token !== tabGeneration && reviewTab === "c4"))) refresh();
        else scheduleRefresh();
      });
    }
    function stopRefresh() {
      stopped = true;
      if (selection) selection.cancel();
      preserveDiagramViewports();
      if (refreshTimer !== null) clearTimeout(refreshTimer);
      refreshTimer = null;
    }
    scheduleRefresh();
    return {
      navigation: navigation,
      threads: threadModel,
      render: render,
      refresh: refresh,
      stopRefresh: stopRefresh,
      selection: function () { return navigation.state.selection; },
      draftState: function () {
        return {
          anchor: pendingAnchor,
          body: pendingThreadDraft,
          blocking: pendingThreadBlocking,
          needs_review: pendingThreadNeedsReview,
          replies: Object.assign({}, replyDrafts),
        };
      },
    };
  }

  function loadArchitectureReview(resourceUrl, options) {
    options = options || {};
    var maxPages = options.maxPages || 20;
    var limit = options.limit || 25;
    var pages = 0;
    var projection = null;
    var views = [];

    function pageUrl(cursor) {
      var separator = resourceUrl.indexOf("?") === -1 ? "?" : "&";
      return resourceUrl + separator + "cursor=" + cursor + "&limit=" + limit;
    }

    function load(cursor) {
      if (pages >= maxPages) {
        return Promise.reject(new Error("Architecture review exceeds the bounded page limit"));
      }
      pages += 1;
      return fetch(pageUrl(cursor), { signal: pageLoadSignal() }).then(function (response) {
        if (!response.ok) {
          throw new Error("Failed to load architecture review (" + response.status + ")");
        }
        return response.json();
      }).then(function (page) {
        if (!projection) projection = page;
        if (page.owner_work_id !== projection.owner_work_id ||
            page.review_unit_id !== projection.review_unit_id ||
            page.reviewed_tuple_digest !== projection.reviewed_tuple_digest) {
          throw new Error("Review changed during pagination. Retry architecture.");
        }
        views = views.concat(Array.isArray(page.views) ? page.views : []);
        var next = page.pagination && page.pagination.next_cursor;
        return next == null ? projection : load(next);
      });
    }

    return load(0).then(function () {
      projection.views = views;
      return projection;
    });
  }

  function readPlanResource(workId, sha, resource, params) {
    var url = "/api/plan/" + encodeURIComponent(workId) + "/" + resource +
      "?document_sha=" + encodeURIComponent(sha);
    Object.keys(params || {}).forEach(function (key) {
      if (params[key]) url += "&" + key + "=" + encodeURIComponent(params[key]);
    });
    return fetch(url, { cache: "no-store", signal: pageLoadSignal(PLAN_DOCUMENT_MS) })
      .then(function (response) {
        if (response.status === 409) throw new Error("Plan changed. Reload the plan.");
        if (!response.ok) throw new Error("Read failed (" + response.status + ").");
        return response.json();
      }).then(function (value) {
        if (value.work_id !== workId || value.document_sha !== sha || value.state === "stale") {
          throw new Error("Stale evidence. Reload the plan.");
        }
        return value;
      });
  }

  function mountBriefComparison(readBrief, body, current, pinComparison) {
    var wrapper = document.getElementById("plan-comparison");
    var toggle = document.getElementById("brief-toggle");
    var status = document.getElementById("brief-status");
    var generation = 0;
    var columns;
    var revisions;
    var heading;

    function showPair(show) {
      wrapper.classList.toggle("plan-comparison-single", !show);
      toggle.textContent = show ? "Show plan only" : "Compare with original brief";
      toggle.setAttribute("aria-pressed", String(show));
      revisions.hidden = !show;
      heading.textContent = show ? "Proposed" : "Plan";
    }

    toggle.addEventListener("click", function () {
      if (!current() || toggle.getAttribute("aria-disabled") === "true") return;
      if (columns) {
        showPair(revisions.hidden);
        return;
      }
      toggle.setAttribute("aria-disabled", "true");
      status.textContent = "Loading original brief…";
      var token = generation;
      readBrief().then(function (comparison) {
        if (!current() || token !== generation) return;
        if (comparison.state !== "draft" || !comparison.plan || !comparison.plan.current.trim()) {
          throw new Error(comparison.message || "No original brief available.");
        }
        pinComparison(comparison);
        revisions = document.createElement("p");
        revisions.className = "paired-c4-revision";
        revisions.textContent = comparison.current_revision + " → " + comparison.proposed_revision;
        wrapper.appendChild(revisions);
        columns = renderDocumentComparison(document, comparison.plan, body);
        heading = columns.children[1].querySelector("h4");
        wrapper.appendChild(columns);
        status.textContent = "";
        showPair(true);
      }).catch(function (error) {
        if (!current() || token !== generation) return;
        status.textContent = error.message;
        toggle.textContent = "Retry original brief";
      }).finally(function () {
        if (current() && token === generation) toggle.removeAttribute("aria-disabled");
      });
    });

    return function resetBrief() {
      generation++;
      if (columns) {
        showPair(false);
        wrapper.insertBefore(body, revisions);
        body.classList.remove("review-rendered-body");
        body.querySelectorAll(".review-change-added").forEach(function (block) {
          block.classList.remove("review-change-added");
        });
        columns.remove();
        revisions.remove();
        columns = revisions = heading = null;
      }
      toggle.removeAttribute("aria-disabled");
      toggle.textContent = "Compare with original brief";
      status.textContent = "";
    };
  }

  function mountDesignBrowser(panel, workId, sha, current, comparisonSession) {
    var generation = 0;
    var pin = "";
    var loaded = false;
    var loading = false;
    var notice = document.createElement("span");
    var refresh = document.createElement("button");
    refresh.textContent = "Refresh designs";
    refresh.onclick = function () {
      comparisonSession.reset();
      inventory("");
    };
    var content = document.createElement("div");
    notice.setAttribute("role", "status");
    panel.append(notice, refresh, content);

    function announce(value) {
      if (value.newer_revision_available) notice.textContent = "Newer revision available. ";
    }

    function inventory(pair) {
      var token = ++generation;
      loaded = false;
      loading = true;
      pin = pair;
      notice.textContent = "";
      content.setAttribute("role", "status");
      content.textContent = "Loading design inventory…";
      readPlanResource(workId, sha, "design-inventory", { comparison_id: pair }).then(function (value) {
        if (!current() || token !== generation) return;
        if (!pair && value.comparison_id) pin = value.comparison_id;
        if (pair && value.comparison_id !== pair) throw new Error("Comparison changed. Refresh designs.");
        announce(value);
        if (value.state !== "ready" || !value.comparison_id || !Array.isArray(value.entries)) {
          throw new Error(value.message || "Design inventory unavailable.");
        }
        pin = value.comparison_id;
        comparisonSession.pin(value);
        renderInventory(value);
        loaded = true;
        loading = false;
      }).catch(function (error) {
        if (!current() || token !== generation) return;
        loading = false;
        content.textContent = error.message + " ";
        var retry = document.createElement("button");
        retry.textContent = "Retry inventory";
        retry.onclick = function () {
          refresh.focus();
          inventory(pin);
        };
        content.appendChild(retry);
      });
    }

    function renderInventory(value) {
      content.removeAttribute("role");
      content.textContent = "Current " + value.current_documentation_revision +
        " → Proposed " + value.proposed_documentation_revision;
      var layout = document.createElement("div");
      layout.className = "review-design-browser";
      var tree = document.createElement("nav");
      tree.className = "review-design-tree";
      tree.setAttribute("aria-label", "Design paths");
      var detail = document.createElement("section");
      detail.className = "review-design-changes";
      detail.textContent = value.entries.length ? "Select a design document." : "No design documents.";
      layout.append(tree, detail);
      content.appendChild(layout);
      var selected;
      var displayed;
      var directories = new Map([["", tree]]);
      value.entries.forEach(function (entry) {
        var parent = tree;
        var prefix = "";
        entry.path.split("/").slice(0, -1).forEach(function (part) {
          prefix += part + "/";
          if (!directories.has(prefix)) {
            var group = document.createElement("div");
            group.className = "review-design-directory";
            group.textContent = part + "/";
            parent.appendChild(group);
            directories.set(prefix, group);
          }
          parent = directories.get(prefix);
        });
        var path = entry.status === "moved" ? entry.current.path + " → " + entry.path : entry.path;
        var button = document.createElement(entry.selectable ? "button" : "span");
        button.className = "review-design-module";
        button.dataset.designState = entry.status;
        button.dataset.designPath = entry.path;
        button.title = path;
        var leaf = entry.status === "moved" ? path : entry.path.slice(prefix.length);
        button.textContent = leaf + " · " + entry.status;
        parent.appendChild(button);
        if (!entry.selectable) {
          button.textContent += " · " + entry.message;
          return;
        }
        button.setAttribute("aria-label", path + " · " + entry.status);
        button.setAttribute("aria-pressed", "false");
        button.onclick = function () {
          if (displayed === button) return;
          if (selected) selected.setAttribute("aria-pressed", "false");
          displayed = null;
          selected = button;
          selected.setAttribute("aria-pressed", "true");
          var heading = document.createElement("h3");
          heading.textContent = path + " · " + entry.status;
          var status = document.createElement("p");
          status.setAttribute("role", "status");
          status.textContent = "Loading comparison…";
          detail.classList.remove("plan-comparison-single");
          detail.replaceChildren(heading, status);
          var token = ++generation;
          var request = readPlanResource(workId, sha, "design-comparison", {
            comparison_id: value.comparison_id, entry_id: entry.entry_id,
          });
          request.then(function (result) {
            if (!current() || token !== generation) return;
            if (result.comparison_id !== value.comparison_id || result.entry_id !== entry.entry_id) {
              throw new Error("Comparison changed. Refresh designs.");
            }
            announce(result);
            if (result.state !== "ready") throw new Error(result.message || "Comparison unavailable.");
            var columns = renderDocumentComparison(document, result);
            var toggle = document.createElement("button");
            toggle.textContent = "Show proposed only";
            toggle.onclick = function () {
              var single = detail.classList.toggle("plan-comparison-single");
              toggle.textContent = single ? "Show both revisions" : "Show proposed only";
            };
            status.textContent = "Comparison loaded.";
            detail.append(toggle, columns);
            displayed = button;
          }).catch(function (error) {
            if (!current() || token !== generation) return;
            status.textContent = error.message + " ";
            var retry = document.createElement("button");
            retry.textContent = "Retry comparison";
            retry.onclick = function () {
              button.focus();
              button.click();
            };
            status.appendChild(retry);
          });
        };
      });
    }

    return function (visible) {
      panel.hidden = !visible;
      if (visible && !loaded && !loading) inventory(pin);
      if (!visible && loading) {
        generation++;
        loading = false;
      }
    };
  }

  function mountReviewTabs(workId, tier, sha, current, comparisonSession) {
    var design = document.createElement("section");
    design.className = "review-design-panel";
    design.hidden = true;
    document.getElementById("paired-c4-review").before(design);
    var showDesign = mountDesignBrowser(design, workId, sha, current, comparisonSession);
    var tabs = document.getElementById("review-tabs");
    var status = document.getElementById("architecture-status");
    var retry = document.getElementById("architecture-retry");
    var work = document.getElementById("plan-comparison");
    var selected = "work";
    var generation = 0;
    var url = new URL(window.location.href);
    var link = url.searchParams;
    var linkedView = link.get("c4") && link.get("c4Level") && link.get("c4Current") && link.get("c4Proposed")
      ? { key: link.get("c4"), level: link.get("c4Level") } : null;
    var snapshots = linkedView && { current: link.get("c4Current"), proposed: link.get("c4Proposed") };

    function saveView(view, pins) {
      var next = new URL(window.location.href);
      next.searchParams.set("c4", view.key);
      next.searchParams.set("c4Level", view.level);
      next.searchParams.set("c4Current", pins.current);
      next.searchParams.set("c4Proposed", pins.proposed);
      if (next.href !== window.location.href) window.history.replaceState(window.history.state, "", next);
    }
    var inventoryController;
    var viewer;

    var usePublication = false;
    function published() {
      if (usePublication) {
        return postJson("/api/architecture/plan-preview", {
          work_id: workId, resource: "publication"
        }, 65000, pageLoadSignal()).then(function (review) {
          if (review.owner_work_id !== workId) throw new Error("Architecture owner changed");
          return Object.assign({}, review, { publishedComparison: true });
        });
      }
      return loadArchitectureReview("/api/architecture/reviews/" + encodeURIComponent(workId))
        .then(function (publishedReview) {
          if (publishedReview.owner_work_id !== workId) throw new Error("Architecture owner changed");
          return publishedReview;
        });
    }

    function loadDraft(options) {
      if (!current() || selected !== "c4") return Promise.reject(new Error("Preview closed"));
      var token = generation;
      var view = options && options.view;
      if (!view) {
        if (inventoryController) inventoryController.abort();
        inventoryController = new AbortController();
      }
      var request = { work_id: workId, resource: view ? "view" : "inventory" };
      if (view) {
        request.view_key = view.key;
        request.level = view.level;
        request.snapshot_ids = options.pins;
      } else if (snapshots && !(options && options.latest)) request.snapshot_ids = snapshots;
      if (options && options.retry && request.snapshot_ids) request.retry = true;
      var signal = view ? options.signal : inventoryController.signal;
      return postJson("/api/architecture/plan-preview", request, 65000, signal).then(function (value) {
        if (!current() || token !== generation || value.owner_work_id !== workId) {
          throw new Error("Stale preview");
        }
        if (request.snapshot_ids && (!value.snapshot_ids ||
            value.snapshot_ids.current !== request.snapshot_ids.current ||
            value.snapshot_ids.proposed !== request.snapshot_ids.proposed)) {
          throw new Error("Preview pair changed. Reload the plan.");
        }
        if (value.state === "ready" && (!value.snapshot_ids || !value.snapshot_ids.current ||
            !value.snapshot_ids.proposed)) throw new Error("Missing comparison snapshots.");
        if (view && (value.view_key !== view.key || value.level !== view.level)) {
          throw new Error("Unexpected diagram selection.");
        }
        if (!view && value.snapshot_ids) snapshots = value.snapshot_ids;
        return value;
      }).catch(function (error) {
        if (view || !current() || token !== generation || tier === "task" ||
            !/split architecture repositories|No registered planning branch/.test(error.message)) throw error;
        usePublication = true;
        return published();
      });
    }

    function activate(tab, retryingInventory) {
      selected = tab;
      if (tab !== "c4" && new URL(window.location.href).searchParams.has("c4")) {
        var next = new URL(window.location.href);
        ["c4", "c4Level", "c4Current", "c4Proposed"].forEach(function (name) { next.searchParams.delete(name); });
        window.history.replaceState(window.history.state, "", next);
        linkedView = null;
      }
      if (inventoryController) inventoryController.abort();
      var token = ++generation;
      work.hidden = tab !== "work";
      retry.hidden = true;
      status.hidden = tab === "work";
      Array.from(tabs.children).forEach(function (button) {
        button.setAttribute("aria-pressed", String(button.dataset.reviewTab === tab));
      });
      showDesign(tab === "design");
      if (viewer || tab === "work" || (tab === "design" && tier === "task")) {
        status.hidden = true;
        return;
      }
      status.textContent = tab === "design" ? "Loading published context…" : "Loading architecture…";
      (tab === "design" ? published() : loadDraft({ retry: retryingInventory })).then(function (payload) {
        if (!current() || generation !== token) return;
        status.hidden = true;
        var settings = {
          onTab: activate,
          initialTab: tab, replaceTabs: tabs, designPanel: design,
          current: current, loadDraft: payload.publishedComparison ? null : loadDraft,
          linkedView: linkedView, saveView: saveView,
          refreshPayload: tier === "task" ? null : published,
        };
        viewer = initPairedC4Review(payload, settings);
        tabs = document.querySelector(".review-tabs");
      }).catch(function (error) {
        if (!current() || generation !== token) return;
        status.textContent = error.message || "Architecture unavailable.";
        retry.hidden = false;
      });
    }
    retry.onclick = function () { activate(selected, true); };
    [["work", "Epic / feature / task"], ["design", "DESIGN.md changes"], ["c4", "C4 diagrams"]]
      .forEach(function (entry) {
        var button = document.createElement("button");
        button.dataset.reviewTab = entry[0];
        button.textContent = entry[1];
        button.setAttribute("aria-pressed", String(entry[0] === selected));
        button.onclick = function () { if (selected !== entry[0]) activate(entry[0]); };
        tabs.appendChild(button);
      });
    if (linkedView && window.location.hash !== "#plan-comments") activate("c4");
    window.addEventListener("pagehide", function () {
      generation++;
      if (inventoryController) inventoryController.abort();
      if (viewer) viewer.stopRefresh();
    }, { once: true });
  }

  function mountPlanResources(workId, tier, sha, body, markdown) {
    var status = document.getElementById("review-status");
    var retry = document.getElementById("review-retry");
    var active = true;
    var observation = 0;
    var pair;
    function current() {
      return active && document.body.getAttribute("data-work-id") === workId &&
        document.getElementById("plan-meta-sha").textContent === (sha || "uncommitted");
    }
    window.addEventListener("pagehide", function () { active = false; }, { once: true });
    window.addEventListener("pageshow", function (event) {
      if (event.persisted) window.location.reload();
    });
    initPlanComments(workId, tier, {
      bodyEl: body, docBody: markdown, docSha: sha, current: current,
      retryButton: document.getElementById("comments-retry"),
    });
    if (!sha) {
      status.textContent = "Uncommitted plan. Approval and comparison require a committed revision.";
      document.getElementById("brief-toggle").disabled = true;
      return;
    }

    function pinComparison(value) {
      if (value && (value.state === "draft" || value.state === "ready")) {
        var key = JSON.stringify([value.owner_work_id, value.current_revision, value.proposed_revision]);
        if (!value.owner_work_id || !value.current_revision || !value.proposed_revision ||
            (pair && key !== pair)) throw new Error("Comparison changed. Reload the plan.");
        pair = key;
      }
      return value;
    }
    var resetBrief = mountBriefComparison(function () {
      return readPlanResource(workId, sha, "brief-comparison");
    }, body, current, pinComparison);
    function resetComparison() {
      pair = null;
      resetBrief();
    }
    mountReviewTabs(workId, tier, sha, current, { pin: pinComparison, reset: resetComparison });

    // Approval and dependency reconciliation share the same request order.
    // A newer observation retires every control built from the preceding one.
    function readReview(onMetadata) {
      if (!current()) return Promise.reject(new Error("Plan closed"));
      var token = ++observation;
      status.textContent = tier === "task" ? "Loading task details…" :
        "Checking review evidence. Approval unavailable.";
      retry.textContent = "Refresh review";
      return readPlanResource(workId, sha, "review-state").then(function (doc) {
        if (!current() || token !== observation || !doc.meta || doc.meta.id !== workId ||
            (doc.meta.tier && doc.meta.tier !== tier)) {
          throw new Error("Stale review");
        }
        if (onMetadata) onMetadata(doc.meta);
        if (doc.state === "pending" || doc.state === "failed") throw new Error("Review evidence is pending.");
        if (doc.plan_readiness && typeof doc.plan_readiness.can_approve_plan !== "boolean") {
          throw new Error("Readiness evidence is incomplete.");
        }
        var evidence = doc.paired_review || {};
        var context = evidence.approval_context;
        if (context && (context.owner_work_id !== workId || context.plan_revision !== sha ||
            !context.review_unit_id || !context.reviewed_tuple_digest || !context.target_repository_key ||
            context.review_unit_id !== evidence.review_unit_id ||
            context.reviewed_tuple_digest !== evidence.reviewed_tuple_digest)) {
          throw new Error("Review scope changed. Reload the plan.");
        }
        if (tier !== "task" && ((!context && (evidence.review_unit_id || !evidence.state)) ||
            ["unavailable", "stale_revision", "stale", "render_failed"].includes(evidence.state) ||
            (evidence.state === "pending" && !context))) {
          throw new Error(evidence.message || "Review evidence is incomplete.");
        }
        status.textContent = "";
        retry.hidden = true;
        return doc;
      }).catch(function (error) {
        if (current() && token === observation) {
          status.textContent = (tier === "task" ? "Task details unavailable. " : "Approval unavailable. ") + error.message;
          retry.textContent = "Retry review";
          retry.hidden = false;
        }
        throw error;
      });
    }

    function refreshReview() {
      if (!current()) return;
      var host = document.getElementById("epic-plan-readiness-host");
      host.replaceChildren();
      host.hidden = true;
      var dependencyHost = document.getElementById("dependency-review-host");
      dependencyHost.replaceChildren();
      dependencyHost.hidden = true;
      var readiness;
      var request = readReview(mountMetadata);
      var mountedAt = observation;
      function mounted() { return current() && mountedAt === observation; }
      function reconcileReview() {
        if (!mounted()) return Promise.reject(new Error("Superseded review"));
        var read = readReview();
        mountedAt = observation;
        return read;
      }
      function mountEpicApproval(doc) {
        readiness = initEpicPlanReadinessChrome(workId, doc.plan_readiness, {
          reviewContext: doc.paired_review && doc.paired_review.approval_context,
          readReview: reconcileReview,
          current: mounted,
        });
      }
      function mountMetadata(meta) {
        fillHeaderElements(meta, sha, workId);
        var decision = document.getElementById("operator-decision");
        if (window.OperatorDecisionUi && !decision.childElementCount) {
          window.OperatorDecisionUi.mountOperatorDecision(decision, meta);
        }
        if (tier === "epic" && meta.software_dependency_status) {
          initDependencyReviewChrome(workId, meta.software_dependency_status, readiness, {
            readReview: function () {
              return reconcileReview().then(function (value) {
                if (!mounted()) throw new Error("Superseded review");
                if (!readiness && value.plan_readiness && !value.meta.plan_approved) {
                  mountEpicApproval(value);
                } else if (readiness && value.plan_readiness && !value.meta.plan_approved) {
                  readiness.setReviewContext(value.paired_review && value.paired_review.approval_context);
                  window.EpicPlanReadinessUi.applyReadinessToPlanBar(
                    readiness.chrome, document, value.plan_readiness, workId
                  );
                }
                return value;
              });
            },
            onPending: function () {
              if (!readiness) return;
              readiness.setReviewContext(null);
              readiness.chrome.approveButton.disabled = true;
            },
          });
        }
      }
      request.then(function (doc) {
        if (!mounted()) return;
        var meta = doc.meta;
        var envelope = doc.paired_review || {};
        if (tier === "task") {
          status.textContent = "";
        } else if (!doc.plan_readiness && !doc.feature_readiness && !meta.plan_approved) {
          status.textContent = "No current approval evidence for this plan.";
        }
        if (tier === "epic" && doc.plan_readiness) {
          mountEpicApproval(doc);
        } else if (tier === "feature" && doc.feature_readiness) {
          initFeaturePlanApprovalChrome(workId, doc.feature_readiness, {
            writtenPlan: envelope.approval_without_context,
            waitReason: envelope.approval_wait_reason,
            reviewContext: envelope.approval_context,
            readReview: reconcileReview,
            current: mounted,
          });
        }
      }).catch(function (error) {
        if (mounted() && !status.textContent) {
          host.replaceChildren();
          status.textContent = "Approval unavailable. " + error.message;
          retry.hidden = false;
        }
      });
    }
    retry.onclick = refreshReview;
    refreshReview();
  }

  function bootstrapPlanViewer() {
    var workId = document.body.getAttribute("data-work-id");
    if (!workId) {
      return;
    }

    var loadingEl = document.getElementById("plan-loading");
    var errorEl = document.getElementById("plan-error");
    var bodyEl = document.getElementById("plan-body");

    function showError(message) {
      var title = document.getElementById("plan-meta-title");
      var id = document.getElementById("plan-meta-id");
      if (title && title.textContent === "Loading…") {
        if (id) id.textContent = workId;
        title.textContent = "Plan unavailable";
        document.title = workId + " — Plan unavailable";
      }
      if (loadingEl) {
        loadingEl.hidden = true;
        loadingEl.removeAttribute("aria-busy");
      }
      if (errorEl) {
        var messageEl = document.getElementById("plan-error-message");
        if (messageEl) {
          messageEl.textContent = message + ". Retry the plan or return to the War Room.";
        } else {
          errorEl.textContent = message;
        }
        errorEl.hidden = false;
      }
    }

    var retryEl = document.getElementById("plan-retry");
    if (retryEl) {
      // Reload the whole read projection so partially mounted review controls,
      // polling and pinned comparison state cannot survive a failed bootstrap.
      retryEl.addEventListener("click", function () { window.location.reload(); });
    }

    var slowPlan = setTimeout(function () {
      if (loadingEl && !loadingEl.hidden) {
        loadingEl.textContent = "Still loading " + workId + "…";
      }
    }, 3000);
    var pendingContent = true;
    window.addEventListener("pagehide", function () {
      pendingContent = false;
      clearTimeout(slowPlan);
    }, { once: true });
    var loadWork = fetch("/api/doc/" + encodeURIComponent(workId) + "?view=content", {
      signal: pageLoadSignal(PLAN_DOCUMENT_MS),
    })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("Failed to load plan (" + resp.status + ")");
        }
        return resp.json();
      })
      .then(function (doc) {
        if (!pendingContent) return;
        if (!doc.meta || doc.meta.id !== workId || document.body.getAttribute("data-work-id") !== workId) {
          throw new Error("Plan identity changed");
        }
        fillHeaderElements(doc.meta, doc.sha, workId);
        renderPlanBody(bodyEl, doc.body);
        loadingEl.hidden = true;
        loadingEl.removeAttribute("aria-busy");
        bodyEl.hidden = false;
        document.getElementById("plan-comparison").hidden = false;
        mountPlanResources(workId, doc.meta.tier, doc.sha, bodyEl, doc.body);
      });
    withDeadline(loadWork, PLAN_DOCUMENT_MS).finally(function () { clearTimeout(slowPlan); }).catch(function (err) {
      if (!pendingContent) return;
      pendingContent = false;
      var timedOut = err && (err.name === "TimeoutError" || err.name === "AbortError");
      showError(timedOut ? "Plan loading timed out after 50s" : err && err.message ? err.message : "Failed to load plan");
    });
  }

  if (typeof document !== "undefined" && document.body) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", bootstrapPlanViewer);
    } else {
      bootstrapPlanViewer();
    }
  }

  return {
    escapeHtml: escapeHtml,
    safeUrl: safeUrl,
    blockLineNumbersForBody: blockLineNumbersForBody,
    blockSourceRangesForBody: blockSourceRangesForBody,
    sectionSlug: sectionSlug,
    sectionForSourceLine: sectionForSourceLine,
    lineRangeForSectionSlug: lineRangeForSectionSlug,
    isSectionThread: isSectionThread,
    findAnchorLineInRange: findAnchorLineInRange,
    placementForRootThread: placementForRootThread,
    blockStartLineForSourceLine: blockStartLineForSourceLine,
    rootCommentPayload: rootCommentPayload,
    groupCommentThreads: groupCommentThreads,
    partitionRootThreads: partitionRootThreads,
    placementsForRoots: placementsForRoots,
    blockLinesPresentInBody: blockLinesPresentInBody,
    clearManagedInlineThreadContainers: clearManagedInlineThreadContainers,
    findMermaidFences: findMermaidFences,
    workIdFromDocHref: workIdFromDocHref,
    planHrefFromRelative: planHrefFromRelative,
    rewriteWorkDocLinks: rewriteWorkDocLinks,
    markdownToHtml: markdownToHtml,
    mermaidNodeHasDiagram: mermaidNodeHasDiagram,
    renderPlanBody: renderPlanBody,
    runMermaidDiagrams: runMermaidDiagrams,
    loadMermaidScript: loadMermaidScript,
    MERMAID_SCRIPT_SRC: MERMAID_SCRIPT_SRC,
    initPlanComments: initPlanComments,
    readPlanResource: readPlanResource,
    initEpicPlanReadinessChrome: initEpicPlanReadinessChrome,
    initFeaturePlanApprovalChrome: initFeaturePlanApprovalChrome,
    initDependencyReviewChrome: initDependencyReviewChrome,
    sortedDrillChoices: sortedDrillChoices,
    preferredDrillChoice: preferredDrillChoice,
    createSemanticC4Viewer: createSemanticC4Viewer,
    loadArchitectureReview: loadArchitectureReview,
    createPairedNavigation: createPairedNavigation,
    comparisonViews: comparisonViews,
    parentViews: parentViews,
    preferredParentView: preferredParentView,
    createSemanticThreadModel: createSemanticThreadModel,
    initPairedC4Review: initPairedC4Review,
    renderUnifiedDiff: renderUnifiedDiff,
    renderDocumentComparison: renderDocumentComparison,
  };
});
