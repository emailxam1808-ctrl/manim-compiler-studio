/**
 * Manim Strict Compiler Studio — Frontend Application Controller
 * Combines features reverse-engineered from animg.app/playground & manim.varunrao.com/editor
 */

(() => {
  const state = {
    templates: [],
    currentTemplateId: "shape_transformation",
    quality: "low",
    selectedScene: "",
    diagnostics: [],
    symbols: [],
    timeline: [],
    stages: [],
    activeBeatIndex: -1,
    activeHighlightLines: new Set(),
    isCompiling: false,
    checkDebounceTimer: null,
  };

  // DOM References
  const el = {
    compilerEngineBadge: document.getElementById("compilerEngineBadge"),
    compilerModeBadge: document.getElementById("compilerModeBadge"),
    templateSelect: document.getElementById("templateSelect"),
    sceneSelect: document.getElementById("sceneSelect"),
    qualityBtns: Array.from(document.querySelectorAll(".quality-btn")),
    btnCheckAst: document.getElementById("btnCheckAst"),
    btnAutoFix: document.getElementById("btnAutoFix"),
    btnCompileRender: document.getElementById("btnCompileRender"),
    compileSpinner: document.getElementById("compileSpinner"),
    compileBtnLabel: document.getElementById("compileBtnLabel"),
    pipelineSummaryText: document.getElementById("pipelineSummaryText"),
    sceneHeaderTitle: document.getElementById("sceneHeaderTitle"),
    formulaBadge: document.getElementById("formulaBadge"),
    chkFollowPlayback: document.getElementById("chkFollowPlayback"),
    btnDownloadPy: document.getElementById("btnDownloadPy"),
    lineGutter: document.getElementById("lineGutter"),
    codeEditor: document.getElementById("codeEditor"),
    cursorPosText: document.getElementById("cursorPosText"),
    astQuickStats: document.getElementById("astQuickStats"),
    renderStatusBadge: document.getElementById("renderStatusBadge"),
    btnCapturePng: document.getElementById("btnCapturePng"),
    btnDownloadMp4: document.getElementById("btnDownloadMp4"),
    manimVideo: document.getElementById("manimVideo"),
    videoEmptyState: document.getElementById("videoEmptyState"),
    videoRenderingOverlay: document.getElementById("videoRenderingOverlay"),
    renderingPhaseTitle: document.getElementById("renderingPhaseTitle"),
    renderingPhaseSubtitle: document.getElementById("renderingPhaseSubtitle"),
    videoErrorOverlay: document.getElementById("videoErrorOverlay"),
    errorOverlayTitle: document.getElementById("errorOverlayTitle"),
    errorOverlayMessage: document.getElementById("errorOverlayMessage"),
    btnOverlayAutoFix: document.getElementById("btnOverlayAutoFix"),
    activeBeatIndicator: document.getElementById("activeBeatIndicator"),
    timelineBeatsBar: document.getElementById("timelineBeatsBar"),
    dockTabs: Array.from(document.querySelectorAll(".dock-tab")),
    dockPanels: {
      diagnostics: document.getElementById("panel-diagnostics"),
      symbols: document.getElementById("panel-symbols"),
      logs: document.getElementById("panel-logs"),
      jobs: document.getElementById("panel-jobs"),
    },
    diagCountBadge: document.getElementById("diagCountBadge"),
    symbolCountBadge: document.getElementById("symbolCountBadge"),
    jobsCountBadge: document.getElementById("jobsCountBadge"),
    diagnosticsList: document.getElementById("diagnosticsList"),
    symbolsTableBody: document.getElementById("symbolsTableBody"),
    compilerLogOutput: document.getElementById("compilerLogOutput"),
    loweredCodeOutput: document.getElementById("loweredCodeOutput"),
    btnCopyLogs: document.getElementById("btnCopyLogs"),
    jobsTableBody: document.getElementById("jobsTableBody"),
    screenshotCanvas: document.getElementById("screenshotCanvas"),
  };

  const STAGE_IDS = [
    "lexical_ast",
    "semantic_sandbox",
    "ir_lowering",
    "manim_render",
    "artifact_mux",
  ];

  // Utility: Escape HTML
  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Update Line Gutter with Diagnostics & Active Playback Line Sync
  function renderLineGutter() {
    const code = el.codeEditor.value || "";
    const lines = code.split("\n");
    const diagByLine = new Map();

    for (const d of state.diagnostics) {
      const ln = Number(d.line || 1);
      const existing = diagByLine.get(ln);
      if (!existing || (existing.severity !== "error" && d.severity === "error")) {
        diagByLine.set(ln, d);
      }
    }

    const htmlParts = [];
    for (let i = 1; i <= lines.length; i++) {
      const diag = diagByLine.get(i);
      const isPlayActive = state.activeHighlightLines.has(i);
      const classes = ["gutter-line"];
      let marker = "";
      let title = `Line ${i}`;

      if (diag) {
        if (diag.severity === "error") {
          classes.push("gutter-error");
          marker = "✕";
        } else if (diag.severity === "warning") {
          classes.push("gutter-warning");
          marker = "⚠";
        }
        title = `[${diag.code}] ${diag.title}: ${diag.message}`;
      }

      if (isPlayActive) {
        classes.push("gutter-play-active");
        marker = "▶";
      }

      htmlParts.push(
        `<div class="${classes.join(" ")}" data-line="${i}" title="${escapeHtml(title)}">` +
          `<span class="gutter-marker">${marker}</span>` +
          `<span>${i}</span>` +
        `</div>`
      );
    }

    el.lineGutter.innerHTML = htmlParts.join("");
    el.lineGutter.scrollTop = el.codeEditor.scrollTop;
  }

  function updateCursorStatus() {
    const pos = el.codeEditor.selectionStart || 0;
    const textUpToCursor = el.codeEditor.value.slice(0, pos);
    const lines = textUpToCursor.split("\n");
    const ln = lines.length;
    const col = lines[lines.length - 1].length + 1;
    el.cursorPosText.textContent = `Ln ${ln}, Col ${col}`;
  }

  function jumpToLine(lineNumber) {
    const lines = el.codeEditor.value.split("\n");
    const targetIdx = Math.max(0, Math.min(lines.length - 1, lineNumber - 1));
    let charOffset = 0;
    for (let i = 0; i < targetIdx; i++) {
      charOffset += lines[i].length + 1;
    }
    el.codeEditor.focus();
    el.codeEditor.setSelectionRange(charOffset, charOffset + lines[targetIdx].length);
    const lineHeight = 21;
    el.codeEditor.scrollTop = Math.max(0, (targetIdx - 4) * lineHeight);
    el.lineGutter.scrollTop = el.codeEditor.scrollTop;
    updateCursorStatus();
  }

  // Update 5-Phase Pipeline Ribbon
  function updatePipelineRibbon(stages, statusText) {
    const stageMap = new Map((stages || []).map((s) => [s.id, s]));
    for (const id of STAGE_IDS) {
      const node = document.getElementById(`stage-${id}`);
      const timeNode = document.getElementById(`time-${id}`);
      if (!node || !timeNode) continue;
      node.classList.remove("passed", "failed", "running");
      const st = stageMap.get(id);
      if (!st) {
        timeNode.textContent = "—";
        continue;
      }
      if (st.status === "passed") {
        node.classList.add("passed");
        timeNode.textContent = `${st.duration_ms.toFixed(1)} ms`;
      } else if (st.status === "failed") {
        node.classList.add("failed");
        timeNode.textContent = `FAIL (${st.duration_ms.toFixed(1)} ms)`;
      } else if (st.status === "running") {
        node.classList.add("running");
        timeNode.textContent = "Running...";
      } else {
        timeNode.textContent = st.detail || "Skipped";
      }
    }
    if (statusText) {
      el.pipelineSummaryText.textContent = statusText;
    }
  }

  // Update Scene Dropdown from AST
  function updateSceneSelector(availableScenes, currentScene) {
    const scenes = availableScenes || [];
    const prev = state.selectedScene;
    el.sceneSelect.innerHTML = `<option value="">Auto (${escapeHtml(currentScene || scenes[0] || "Scene")})</option>`;
    for (const sc of scenes) {
      const opt = document.createElement("option");
      opt.value = sc;
      opt.textContent = sc;
      if (sc === prev) opt.selected = true;
      el.sceneSelect.appendChild(opt);
    }
    el.sceneHeaderTitle.textContent = currentScene || scenes[0] || "UnresolvedScene";
  }

  // Render Diagnostics Panel
  function renderDiagnosticsPanel() {
    const diags = state.diagnostics || [];
    const errCount = diags.filter((d) => d.severity === "error").length;
    const warnCount = diags.filter((d) => d.severity === "warning").length;
    el.diagCountBadge.textContent = String(diags.length);

    if (diags.length === 0) {
      el.diagnosticsList.innerHTML =
        `<div class="diag-item severity-info">` +
          `<div class="diag-main">` +
            `<div class="diag-header"><span class="diag-code">PASS</span><span>0 Errors, 0 Warnings — Mã nguồn tuân thủ hoàn toàn quy tắc Manim Strict Compiler</span></div>` +
            `<div class="diag-suggestion">Tất cả kiểm tra cú pháp AST, Sandbox bảo mật và ngữ nghĩa Scene đều hợp lệ.</div>` +
          `</div>` +
        `</div>`;
      return;
    }

    el.diagnosticsList.innerHTML = diags
      .map((d) => {
        const sevClass = `severity-${d.severity || "error"}`;
        return (
          `<div class="diag-item ${sevClass}" data-line="${d.line || 1}">` +
            `<div class="diag-main">` +
              `<div class="diag-header">` +
                `<span class="diag-code">${escapeHtml(d.code)}</span>` +
                `<span>${escapeHtml(d.title)} — ${escapeHtml(d.message)}</span>` +
              `</div>` +
              (d.source_line
                ? `<pre class="mono" style="font-size:11px;color:#cbd5e1;margin-top:2px;">${escapeHtml(d.source_line)}\n${escapeHtml(d.pointer || "")}</pre>`
                : "") +
              (d.suggestion
                ? `<div class="diag-suggestion">💡 Gợi ý sửa: ${escapeHtml(d.suggestion)}</div>`
                : "") +
            `</div>` +
            `<div class="mono" style="font-size:11px;color:#94a3b8;white-space:nowrap;">Ln ${d.line}:${d.column}</div>` +
          `</div>`
        );
      })
      .join("");

    el.diagnosticsList.querySelectorAll(".diag-item[data-line]").forEach((node) => {
      node.addEventListener("click", () => {
        const ln = Number(node.getAttribute("data-line") || "1");
        jumpToLine(ln);
      });
    });

    if (errCount > 0) {
      switchDockTab("diagnostics");
    }
  }

  // Render AST & Symbol Table Panel
  function renderSymbolsPanel() {
    const symbols = state.symbols || [];
    el.symbolCountBadge.textContent = String(symbols.length);
    if (symbols.length === 0) {
      el.symbolsTableBody.innerHTML = `<tr><td colspan="6" style="color:#64748b;">Chưa có bảng ký hiệu AST.</td></tr>`;
      return;
    }

    el.symbolsTableBody.innerHTML = symbols
      .map(
        (s) =>
          `<tr class="symbol-row" data-line="${s.line || 1}" style="cursor:pointer;">` +
            `<td class="mono" style="color:#22d3ee;font-weight:600;">${escapeHtml(s.name)}</td>` +
            `<td><span class="badge badge-slate">${escapeHtml(s.kind)}</span></td>` +
            `<td class="mono" style="color:#a5b4fc;">${escapeHtml(s.type_name)}</td>` +
            `<td class="mono">${escapeHtml(s.scope)}</td>` +
            `<td class="mono">Ln ${s.line}:${s.column}</td>` +
            `<td class="mono" style="color:#94a3b8;max-width:340px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(s.details)}</td>` +
          `</tr>`
      )
      .join("");

    el.symbolsTableBody.querySelectorAll(".symbol-row").forEach((row) => {
      row.addEventListener("click", () => {
        jumpToLine(Number(row.getAttribute("data-line") || "1"));
      });
    });
  }

  // Render Source Execution Timeline Bar
  function renderTimelineBeats() {
    const beats = state.timeline || [];
    if (beats.length === 0) {
      el.timelineBeatsBar.innerHTML =
        `<div class="timeline-empty">Chưa có mốc thời gian hoạt hình (self.play / self.wait).</div>`;
      return;
    }

    el.timelineBeatsBar.innerHTML = beats
      .map((b, idx) => {
        const isActive = idx === state.activeBeatIndex;
        const timeRange =
          b.duration > 0
            ? `${b.start_time.toFixed(1)}s → ${b.end_time.toFixed(1)}s`
            : `@ ${b.start_time.toFixed(1)}s`;
        return (
          `<button type="button" class="beat-chip ${isActive ? "active" : ""}" data-beat-idx="${idx}" title="${escapeHtml(b.code_snippet)}">` +
            `<div class="beat-chip-top">` +
              `<span>#${b.index} ${escapeHtml(b.kind.toUpperCase())}</span>` +
              `<span class="beat-chip-line">Ln ${b.line_start}</span>` +
            `</div>` +
            `<div class="beat-chip-bottom">${escapeHtml(b.label)}</div>` +
            `<div class="beat-chip-bottom" style="color:#38bdf8;">${escapeHtml(timeRange)}</div>` +
          `</button>`
        );
      })
      .join("");

    el.timelineBeatsBar.querySelectorAll(".beat-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-beat-idx"));
        const beat = state.timeline[idx];
        if (!beat) return;
        setActiveBeat(idx);
        jumpToLine(beat.line_start);
        if (el.manimVideo.src && !Number.isNaN(el.manimVideo.duration)) {
          el.manimVideo.currentTime = Math.min(
            el.manimVideo.duration || beat.start_time,
            beat.start_time + 0.02
          );
        }
      });
    });
  }

  function setActiveBeat(beatIdx) {
    state.activeBeatIndex = beatIdx;
    state.activeHighlightLines.clear();

    const beat = state.timeline[beatIdx];
    if (beat) {
      for (let ln = beat.line_start; ln <= beat.line_end; ln++) {
        state.activeHighlightLines.add(ln);
      }
      const curT = el.manimVideo.currentTime || beat.start_time;
      el.activeBeatIndicator.textContent = `t = ${curT.toFixed(2)}s · Beat #${beat.index} (Ln ${beat.line_start}): ${beat.label}`;
    } else {
      const curT = el.manimVideo.currentTime || 0;
      el.activeBeatIndicator.textContent = `t = ${curT.toFixed(2)}s · Idle`;
    }

    el.timelineBeatsBar.querySelectorAll(".beat-chip").forEach((chip, idx) => {
      chip.classList.toggle("active", idx === beatIdx);
    });
    renderLineGutter();
  }

  // Sync Video Time -> Source Line
  function handleVideoTimeUpdate() {
    if (!el.chkFollowPlayback.checked) return;
    const t = el.manimVideo.currentTime || 0;
    const beats = state.timeline || [];
    let matchedIdx = -1;

    for (let i = 0; i < beats.length; i++) {
      const b = beats[i];
      if (b.duration > 0 && t >= b.start_time - 0.03 && t <= b.end_time + 0.05) {
        matchedIdx = i;
        break;
      }
    }

    if (matchedIdx !== state.activeBeatIndex) {
      setActiveBeat(matchedIdx);
    } else if (matchedIdx >= 0) {
      const b = beats[matchedIdx];
      el.activeBeatIndicator.textContent = `t = ${t.toFixed(2)}s · Beat #${b.index} (Ln ${b.line_start}): ${b.label}`;
    } else {
      el.activeBeatIndicator.textContent = `t = ${t.toFixed(2)}s`;
    }
  }

  // Apply Analysis / Compilation Payload to UI
  function applyCompilerResponse(res, isFullRender = false) {
    state.diagnostics = res.diagnostics || [];
    state.symbols = res.symbols || [];
    state.timeline = res.timeline || [];
    state.stages = res.stages || [];

    updateSceneSelector(res.available_scenes || [], res.scene_name);

    const astSum = res.ast_summary || {};
    el.astQuickStats.textContent = `AST: ${astSum.total_ast_nodes || 0} nodes | Beats: ${state.timeline.length} | Est: ${(res.estimated_video_seconds || 0).toFixed(1)}s`;

    if (res.lowered_code) {
      el.loweredCodeOutput.textContent = res.lowered_code;
    }

    const logLines = [];
    logLines.push(`=== MANIM STRICT COMPILER REPORT (${res.status?.toUpperCase()}) ===`);
    logLines.push(`Target Scene : ${res.scene_name || "None"}`);
    logLines.push(`Quality      : ${res.quality || state.quality}`);
    logLines.push(`Total Time   : ${res.total_duration_ms || 0} ms ${res.cache_hit ? "(Artifact Cache HIT)" : ""}`);
    logLines.push("");
    for (const st of state.stages) {
      logLines.push(`[${st.status.toUpperCase()}] ${st.name} (${st.duration_ms} ms) — ${st.detail}`);
    }
    if (res.compiler_stdout) {
      logLines.push("\n--- Manim CE Stdout ---\n" + res.compiler_stdout);
    }
    if (res.compiler_stderr) {
      logLines.push("\n--- Manim CE Stderr ---\n" + res.compiler_stderr);
    }
    el.compilerLogOutput.textContent = logLines.join("\n");

    const errCount = state.diagnostics.filter((d) => d.severity === "error").length;
    const warnCount = state.diagnostics.filter((d) => d.severity === "warning").length;
    const summaryLabel =
      errCount > 0
        ? `✗ ${errCount} Error(s), ${warnCount} Warning(s)`
        : `✓ ${isFullRender ? "Compiled" : "AST Verified"} (${res.total_duration_ms} ms${res.cache_hit ? " · Cached" : ""})`;

    updatePipelineRibbon(state.stages, summaryLabel);
    renderDiagnosticsPanel();
    renderSymbolsPanel();
    renderTimelineBeats();
    renderLineGutter();
  }

  // Phase 1-3 Fast Check
  async function runAstCheck() {
    try {
      const resp = await fetch("/api/compile/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: el.codeEditor.value,
          scene_name: el.sceneSelect.value || null,
          quality: state.quality,
        }),
      });
      const data = await resp.json();
      applyCompilerResponse(data, false);
      return data;
    } catch (err) {
      console.error("AST Check failed:", err);
      return null;
    }
  }

  // Phase 1-5 Full Compile & Render MP4
  async function runFullCompileAndRender() {
    if (state.isCompiling) return;
    state.isCompiling = true;

    el.btnCompileRender.disabled = true;
    el.compileSpinner.classList.remove("hidden");
    el.compileBtnLabel.textContent = "Compiling...";
    el.videoEmptyState.classList.add("hidden");
    el.videoErrorOverlay.classList.add("hidden");
    el.videoRenderingOverlay.classList.remove("hidden");
    el.renderStatusBadge.className = "badge badge-cyan";
    el.renderStatusBadge.textContent = "Đang biên dịch...";

    try {
      const resp = await fetch("/api/compile/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: el.codeEditor.value,
          scene_name: el.sceneSelect.value || null,
          quality: state.quality,
        }),
      });
      const data = await resp.json();
      applyCompilerResponse(data, true);
      await refreshJobsHistory();

      el.videoRenderingOverlay.classList.add("hidden");

      if (data.ok && data.video_url) {
        const cacheBustedUrl = `${data.video_url}?t=${Date.now()}`;
        el.manimVideo.src = cacheBustedUrl;
        el.manimVideo.load();
        el.manimVideo.play().catch(() => {});

        el.btnDownloadMp4.href = data.video_url;
        el.btnDownloadMp4.download = `${data.scene_name || "manim_scene"}_${data.quality}.mp4`;
        el.btnDownloadMp4.classList.remove("disabled-link");
        el.btnCapturePng.disabled = false;

        el.renderStatusBadge.className = "badge badge-emerald";
        el.renderStatusBadge.textContent = data.cache_hit
          ? `Ready · Cached (${data.total_duration_ms} ms)`
          : `Compiled (${(data.total_duration_ms / 1000).toFixed(2)}s)`;
      } else {
        el.videoErrorOverlay.classList.remove("hidden");
        const firstErr = (data.diagnostics || []).find((d) => d.severity === "error");
        el.errorOverlayTitle.textContent = firstErr
          ? `[${firstErr.code}] ${firstErr.title} (Line ${firstErr.line})`
          : "Manim Compilation Failed";

        const detailLines = (data.diagnostics || [])
          .map(
            (d) =>
              `[${d.code}] (${d.severity.toUpperCase()}) Line ${d.line}:${d.column} — ${d.message}` +
              (d.source_line ? `\n    ${d.source_line}\n    ${d.pointer || ""}` : "") +
              (d.suggestion ? `\n    Suggestion: ${d.suggestion}` : "")
          )
          .join("\n\n");
        el.errorOverlayMessage.textContent =
          detailLines || data.compiler_stderr || "Unknown compiler failure.";

        el.renderStatusBadge.className = "badge badge-rose";
        el.renderStatusBadge.textContent = "Lỗi biên dịch";
      }
    } catch (err) {
      el.videoRenderingOverlay.classList.add("hidden");
      el.videoErrorOverlay.classList.remove("hidden");
      el.errorOverlayTitle.textContent = "Network / Compiler Server Error";
      el.errorOverlayMessage.textContent = String(err);
      el.renderStatusBadge.className = "badge badge-rose";
      el.renderStatusBadge.textContent = "Server Error";
    } finally {
      state.isCompiling = false;
      el.btnCompileRender.disabled = false;
      el.compileSpinner.classList.add("hidden");
      el.compileBtnLabel.textContent = "Compile & Render MP4";
    }
  }

  // Deterministic Compiler Auto-Fix
  async function runAutoFix() {
    try {
      const resp = await fetch("/api/compile/fix", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: el.codeEditor.value }),
      });
      const data = await resp.json();
      if (data.fixed_code && data.fixed_code !== el.codeEditor.value) {
        el.codeEditor.value = data.fixed_code;
      }
      el.videoErrorOverlay.classList.add("hidden");
      await runAstCheck();
    } catch (err) {
      console.error("Auto-fix failed:", err);
    }
  }

  // Fetch Compile Jobs History
  async function refreshJobsHistory() {
    try {
      const resp = await fetch("/api/jobs");
      const data = await resp.json();
      const jobs = data.jobs || [];
      el.jobsCountBadge.textContent = String(jobs.length);
      if (jobs.length === 0) {
        el.jobsTableBody.innerHTML = `<tr><td colspan="8" style="color:#64748b;">Chưa có phiên biên dịch nào.</td></tr>`;
        return;
      }
      el.jobsTableBody.innerHTML = jobs
        .map((j) => {
          const badgeClass = j.status === "compiled" ? "badge-emerald" : "badge-rose";
          const tStr = new Date((j.timestamp || 0) * 1000).toLocaleTimeString();
          return (
            `<tr>` +
              `<td class="mono">${escapeHtml(tStr)}</td>` +
              `<td class="mono" style="color:#22d3ee;">${escapeHtml(j.job_id)}</td>` +
              `<td class="mono">${escapeHtml(j.scene_name)}</td>` +
              `<td><span class="badge badge-slate">${escapeHtml(j.quality)}</span></td>` +
              `<td><span class="badge ${badgeClass}">${escapeHtml(j.status)}</span></td>` +
              `<td class="mono">${j.cache_hit ? "HIT ⚡" : "MISS"}</td>` +
              `<td class="mono">${j.duration_ms} ms</td>` +
              `<td class="mono">${j.diagnostics_count}</td>` +
            `</tr>`
          );
        })
        .join("");
    } catch (err) {
      console.error("Failed to load jobs:", err);
    }
  }

  function switchDockTab(tabName) {
    el.dockTabs.forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-tab") === tabName);
    });
    Object.entries(el.dockPanels).forEach(([key, panel]) => {
      if (panel) panel.classList.toggle("active", key === tabName);
    });
  }

  // Capture Current Video Frame as PNG
  function captureVideoFramePng() {
    const video = el.manimVideo;
    if (!video || !video.videoWidth || !video.videoHeight) return;
    const canvas = el.screenshotCanvas;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL("image/png");
    const link = document.createElement("a");
    link.href = dataUrl;
    link.download = `${el.sceneHeaderTitle.textContent || "manim_frame"}_${video.currentTime.toFixed(2)}s.png`;
    link.click();
  }

  // Export Python Source (.py)
  function downloadPythonSource() {
    const blob = new Blob([el.codeEditor.value], { type: "text/x-python;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(el.sceneHeaderTitle.textContent || "manim_scene").toLowerCase()}.py`;
    a.click();
    URL.revokeObjectURL(url);
  }

  // Initialize Application
  async function init() {
    // Wire Events
    el.codeEditor.addEventListener("scroll", () => {
      el.lineGutter.scrollTop = el.codeEditor.scrollTop;
    });

    el.codeEditor.addEventListener("input", () => {
      renderLineGutter();
      updateCursorStatus();
      clearTimeout(state.checkDebounceTimer);
      state.checkDebounceTimer = setTimeout(() => {
        runAstCheck();
      }, 320);
    });

    el.codeEditor.addEventListener("click", updateCursorStatus);
    el.codeEditor.addEventListener("keyup", updateCursorStatus);

    el.codeEditor.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
        e.preventDefault();
        runFullCompileAndRender();
        return;
      }
      if (e.key === "Tab") {
        e.preventDefault();
        const start = el.codeEditor.selectionStart;
        const end = el.codeEditor.selectionEnd;
        const val = el.codeEditor.value;
        el.codeEditor.value = val.substring(0, start) + "    " + val.substring(end);
        el.codeEditor.selectionStart = el.codeEditor.selectionEnd = start + 4;
        renderLineGutter();
        updateCursorStatus();
      }
    });

    el.qualityBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.quality = btn.getAttribute("data-quality") || "low";
        el.qualityBtns.forEach((b) => b.classList.toggle("active", b === btn));
      });
    });

    el.templateSelect.addEventListener("change", async () => {
      const tplId = el.templateSelect.value;
      const tpl = state.templates.find((t) => t.id === tplId);
      if (!tpl) return;
      state.currentTemplateId = tpl.id;
      state.selectedScene = "";
      el.codeEditor.value = tpl.code;
      el.formulaBadge.textContent = tpl.math_formula || tpl.category;
      renderLineGutter();
      updateCursorStatus();
      await runAstCheck();
      await runFullCompileAndRender();
    });

    el.sceneSelect.addEventListener("change", () => {
      state.selectedScene = el.sceneSelect.value;
      runAstCheck();
    });

    el.btnCheckAst.addEventListener("click", () => runAstCheck());
    el.btnAutoFix.addEventListener("click", () => runAutoFix());
    el.btnOverlayAutoFix.addEventListener("click", () => runAutoFix());
    el.btnCompileRender.addEventListener("click", () => runFullCompileAndRender());
    el.btnCapturePng.addEventListener("click", captureVideoFramePng);
    el.btnDownloadPy.addEventListener("click", downloadPythonSource);

    el.btnCopyLogs.addEventListener("click", () => {
      navigator.clipboard?.writeText(el.compilerLogOutput.textContent || "");
      el.btnCopyLogs.textContent = "Copied!";
      setTimeout(() => {
        el.btnCopyLogs.textContent = "Copy Log";
      }, 1200);
    });

    el.dockTabs.forEach((btn) => {
      btn.addEventListener("click", () => {
        switchDockTab(btn.getAttribute("data-tab"));
      });
    });

    el.manimVideo.addEventListener("timeupdate", handleVideoTimeUpdate);
    el.manimVideo.addEventListener("seeking", handleVideoTimeUpdate);

    // Load Health & Templates
    try {
      const [healthResp, tplResp] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/templates"),
      ]);
      const health = await healthResp.json();
      const tplData = await tplResp.json();

      if (health.ok) {
        el.compilerEngineBadge.textContent = health.manim_version || "Manim CE Ready";
        el.compilerModeBadge.textContent = health.latex_mode || "Strict 5-Phase Pipeline";
      }

      state.templates = tplData.templates || [];
      el.templateSelect.innerHTML = state.templates
        .map(
          (t) =>
            `<option value="${escapeHtml(t.id)}">[${escapeHtml(t.category)}] ${escapeHtml(t.title)}</option>`
        )
        .join("");

      const initialTpl = state.templates[0];
      if (initialTpl) {
        el.templateSelect.value = initialTpl.id;
        el.codeEditor.value = initialTpl.code;
        el.formulaBadge.textContent = initialTpl.math_formula || initialTpl.category;
      }

      renderLineGutter();
      updateCursorStatus();
      await runAstCheck();
      await runFullCompileAndRender();
    } catch (err) {
      console.error("Initialization error:", err);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
