/**
 * AnimG 1080p Studio — Frontend Controller
 * Complete reconstruction of https://animg.app/vi/playground + Creator + Library + Saved 1080p
 * Zero paywalls, unlimited 1080p rendering, strict Manim compiler integration.
 */

(() => {
  const I18N = {
    vi: {
      "nav.playground": "Sân chơi",
      "nav.creator": "Tạo",
      "nav.library": "Thư viện",
      "nav.examples": "Ví dụ",
      "nav.support": "Hỗ trợ",
      "nav.howItWorks": "AnimG hoạt động thế nào",
      "nav.animationExamples": "Ví dụ",
      "nav.manimDocs": "Tài liệu Manim",
      "common.myAnimations": "Tác phẩm của tôi",
      "common.code": "Mã",
      "common.copyCode": "Sao chép mã",
      "common.copied": "Đã sao chép",
      "common.render": "Kết xuất",
      "common.rendering": "Đang render…",
      "common.renderingAnimation": "Đang xử lý…",
      "common.renderingTakeMoment": "Đang kết xuất video hoạt ảnh chuẩn 1080p (1920×1080)…",
      "common.createAnimationCtaTitle": "Tạo animation với AnimG AI",
      "common.createAnimationCtaButton": "Tạo ngay",
      "playground.preview": "Xem trước",
      "playground.noSceneDetected": "Không tìm thấy cảnh",
      "playground.badgePro": "Pro",
      "playground.title": "Ghét Manim Nhưng phải học",
      "playground.subtitle": "Author: Hoang Tran-hoangftran1808@gmail.com",
      "playground.unlimitedRenders": "Render không giới hạn",
      "playground.renderFailed": "Kết xuất thất bại",
      "playground.renderQuality": "Chất lượng",
      "playground.noVideoYet": "Video sẽ hiện sau khi render",
      "playground.fixWithAI": "Sửa bằng AI",
      "playground.fixingWithAI": "Đang sửa mã...",
      "playground.quickTips": "Mẹo nhanh",
      "playground.tip1Title": "Viết mã Manim",
      "playground.tip1Desc":
        "Định nghĩa lớp Scene kế thừa từ Scene và triển khai phương thức construct.",
      "playground.tip2Title": "Kết xuất animation",
      "playground.tip2Desc":
        "Chọn chế độ tốc độ và nhấn Kết xuất trong editor để biên dịch và xuất video chuẩn 1080p sắc nét.",
      "playground.tip3Title": "Lặp nhanh",
      "playground.tip3Desc":
        "Sửa mã và kết xuất lại để xem các cập nhật của bạn. Mọi video 1080p được lưu tự động vào máy.",
      "creator.chatEmptyTitle": "Tạo hoạt ảnh Manim từ mô tả văn bản",
      "creator.chatEmptySubtitle":
        "Mô tả rõ hình dạng, chuyển động và toán học trong ô bên dưới. Hệ thống sẽ tạo Đặc tả (Specification), sinh mã Manim chuẩn xác và kết xuất video 1080p.",
      "creator.chatEmptyExamplesLabel": "Thử ví dụ:",
      "library.featuredBadge": "Thư viện nổi bật",
      "library.title": "Duyệt ví dụ hoạt ảnh toán học có thể tái sử dụng",
      "library.subtitle":
        "Khám phá thư viện tuyển chọn gồm ví dụ hoạt ảnh Manim, chứng minh trực quan, hoạt ảnh đồ thị và cảnh toán học chuẩn 1080p sẵn sàng mở ngay trong Sân chơi.",
    },
    en: {
      "nav.playground": "Playground",
      "nav.creator": "Creator",
      "nav.library": "Library",
      "nav.examples": "Examples",
      "nav.support": "Support",
      "nav.howItWorks": "How AnimG Works",
      "nav.animationExamples": "Animation Examples",
      "nav.manimDocs": "Manim Docs",
      "common.myAnimations": "My Animations",
      "common.code": "Code",
      "common.copyCode": "Copy Code",
      "common.copied": "Copied!",
      "common.render": "Render",
      "common.rendering": "Rendering…",
      "common.renderingAnimation": "Processing…",
      "common.renderingTakeMoment": "Rendering your 1080p (1920×1080) mathematical animation…",
      "common.createAnimationCtaTitle": "Create animation with AnimG AI",
      "common.createAnimationCtaButton": "Create now",
      "playground.preview": "Preview",
      "playground.noSceneDetected": "No scene detected",
      "playground.badgePro": "Pro",
      "playground.title": "Ghét Manim Nhưng phải học",
      "playground.subtitle": "Author: Hoang Tran-hoangftran1808@gmail.com",
      "playground.unlimitedRenders": "Unlimited 1080p renders",
      "playground.renderFailed": "Render failed",
      "playground.renderQuality": "Quality",
      "playground.noVideoYet": "Video will appear after rendering",
      "playground.fixWithAI": "Fix with AI",
      "playground.fixingWithAI": "Fixing code...",
      "playground.quickTips": "Quick Tips",
      "playground.tip1Title": "Write Manim Code",
      "playground.tip1Desc":
        "Define a Scene subclass inheriting from Scene and implement the construct method.",
      "playground.tip2Title": "Render Animation",
      "playground.tip2Desc":
        "Select a 1080p frame rate mode and click Render in the editor to compile and output Full HD video.",
      "playground.tip3Title": "Iterate Quickly",
      "playground.tip3Desc":
        "Edit code and re-render to see updates. Every 1080p render is automatically saved to your computer.",
      "creator.chatEmptyTitle": "Create Manim Animations from Text Prompts",
      "creator.chatEmptySubtitle":
        "Describe the shapes, motion, and mathematics clearly below. AnimG will generate the Specification, write strict Manim code, and render in 1080p.",
      "creator.chatEmptyExamplesLabel": "Try an example:",
      "library.featuredBadge": "Featured Library",
      "library.title": "Browse Reusable Mathematical Animation Examples",
      "library.subtitle":
        "Explore a curated library of Manim animation examples, visual proofs, graph animations, and reusable 1080p math scenes.",
    },
  };

  const STORAGE_KEY = "manim_studio_workspace_v1";
  const RAW_CODE_STORAGE_KEY = "manim_studio_autosave_code";

  const state = {
    locale: "vi",
    activeView: "playground",
    mobileTab: "code",
    templates: [],
    savedAnimations: [],
    currentTemplateId: "shape_transformation",
    quality: "low", // Default 1080p 30fps (Fast Full HD)
    selectedScene: "",
    diagnostics: [],
    symbols: [],
    timeline: [],
    stages: [],
    activeBeatIndex: -1,
    activeHighlightLines: new Set(),
    prevPlayHighlightLines: new Set(),
    activeCursorLine: 1,
    isCompiling: false,
    checkDebounceTimer: null,
    checkAbortController: null,
    saveDebounceTimer: null,
    visualRafId: null,
    lastHighlightedCode: null,
    lastGutterSignature: null,
    gutterLineNodes: [],
    lastCodeValue: "",
    lastRenderedCode: "",
    lastRenderedScene: "",
    lastRenderedQuality: "",
    lastRenderedResult: null,
    generatedCreatorItem: null,
  };

  const el = {
    brandHomeLink: document.getElementById("brandHomeLink"),
    navItems: Array.from(document.querySelectorAll(".nav-item[data-view]")),
    views: {
      playground: document.getElementById("view-playground"),
      creator: document.getElementById("view-creator"),
      library: document.getElementById("view-library"),
      saved: document.getElementById("view-saved"),
    },
    btnSupportMenu: document.getElementById("btnSupportMenu"),
    supportDropdownWrap: document.getElementById("supportDropdownWrap"),
    supportDropdownMenu: document.getElementById("supportDropdownMenu"),
    btnOpenHowItWorks: document.getElementById("btnOpenHowItWorks"),
    howItWorksModal: document.getElementById("howItWorksModal"),
    btnCloseHowModal: document.getElementById("btnCloseHowModal"),
    engineStatusText: document.getElementById("engineStatusText"),
    btnToggleLang: document.getElementById("btnToggleLang"),
    langFlag: document.getElementById("langFlag"),
    langLabel: document.getElementById("langLabel"),
    savedCountBadge: document.getElementById("savedCountBadge"),
    mobileTabBtns: Array.from(document.querySelectorAll(".mobile-tab-btn")),
    codePanel: document.getElementById("playground-code-panel"),
    previewPanel: document.getElementById("playground-preview-panel"),
    sceneHeaderTitle: document.getElementById("sceneHeaderTitle"),
    sceneSelect: document.getElementById("sceneSelect"),
    templateSelect: document.getElementById("templateSelect"),
    qualityBtns: Array.from(document.querySelectorAll(".quality-btn")),
    btnCopyCode: document.getElementById("btnCopyCode"),
    copyCodeLabel: document.getElementById("copyCodeLabel"),
    btnAutoFix: document.getElementById("btnAutoFix"),
    btnCompileRender: document.getElementById("btnCompileRender"),
    compileSpinner: document.getElementById("compileSpinner"),
    compilePlayIcon: document.getElementById("compilePlayIcon"),
    compileBtnLabel: document.getElementById("compileBtnLabel"),
    lineGutter: document.getElementById("lineGutter"),
    codeHighlight: document.getElementById("codeHighlight"),
    codeHighlightBody: document.getElementById("codeHighlightBody"),
    codeEditor: document.getElementById("codeEditor"),
    cursorPosText: document.getElementById("cursorPosText"),
    astQuickStats: document.getElementById("astQuickStats"),
    autosaveStatusText: document.getElementById("autosaveStatusText"),
    formulaBadge: document.getElementById("formulaBadge"),
    chkFollowPlayback: document.getElementById("chkFollowPlayback"),
    btnCheckAst: document.getElementById("btnCheckAst"),
    btnDownloadPy: document.getElementById("btnDownloadPy"),
    btnExportCodeTop: document.getElementById("btnExportCodeTop"),
    btnExportSource: document.getElementById("btnExportSource"),
    btnToggleInspector: document.getElementById("btnToggleInspector"),
    btnCloseInspector: document.getElementById("btnCloseInspector"),
    inspectorDrawer: document.getElementById("inspectorDrawer"),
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
    manimVideo: document.getElementById("manimVideo"),
    videoEmptyState: document.getElementById("videoEmptyState"),
    videoRenderingOverlay: document.getElementById("videoRenderingOverlay"),
    renderingPhaseTitle: document.getElementById("renderingPhaseTitle"),
    renderingPhaseSubtitle: document.getElementById("renderingPhaseSubtitle"),
    videoErrorOverlay: document.getElementById("videoErrorOverlay"),
    errorOverlayTitle: document.getElementById("errorOverlayTitle"),
    errorOverlayMessage: document.getElementById("errorOverlayMessage"),
    btnOverlayAutoFix: document.getElementById("btnOverlayAutoFix"),
    renderStatusBadge: document.getElementById("renderStatusBadge"),
    pipelineSummaryText: document.getElementById("pipelineSummaryText"),
    btnCapturePng: document.getElementById("btnCapturePng"),
    btnDownloadMp4: document.getElementById("btnDownloadMp4"),
    activeBeatIndicator: document.getElementById("activeBeatIndicator"),
    timelineBeatsBar: document.getElementById("timelineBeatsBar"),
    btnOpenCreatorFromCta: document.getElementById("btnOpenCreatorFromCta"),
    creatorSubjectSelect: document.getElementById("creatorSubjectSelect"),
    creatorModelSelect: document.getElementById("creatorModelSelect"),
    creatorPromptInput: document.getElementById("creatorPromptInput"),
    btnGenerateFromPrompt: document.getElementById("btnGenerateFromPrompt"),
    promptChips: Array.from(document.querySelectorAll(".prompt-chip")),
    creatorResultBox: document.getElementById("creatorResultBox"),
    creatorResultTitle: document.getElementById("creatorResultTitle"),
    creatorResultFormula: document.getElementById("creatorResultFormula"),
    creatorSpecOutput: document.getElementById("creatorSpecOutput"),
    creatorCodeOutput: document.getElementById("creatorCodeOutput"),
    btnApproveAndOpenPlayground: document.getElementById("btnApproveAndOpenPlayground"),
    librarySubjectFilter: document.getElementById("librarySubjectFilter"),
    libraryAudienceFilter: document.getElementById("libraryAudienceFilter"),
    libraryCardsGrid: document.getElementById("libraryCardsGrid"),
    savedDirPathCode: document.getElementById("savedDirPathCode"),
    savedAnimationsGrid: document.getElementById("savedAnimationsGrid"),
    screenshotCanvas: document.getElementById("screenshotCanvas"),
  };

  function t(key) {
    const dict = I18N[state.locale] || I18N.vi;
    return dict[key] || I18N.vi[key] || key;
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function applyLocale() {
    document.documentElement.lang = state.locale;
    el.langFlag.textContent = state.locale === "vi" ? "🇻🇳" : "🇺🇸";
    el.langLabel.textContent = state.locale === "vi" ? "Tiếng Việt" : "English";
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key) node.textContent = t(key);
    });
  }

  // Switch Top-Level View (Playground, Creator, Library/Examples, Saved 1080p)
  function switchView(viewName) {
    const targetView = viewName === "examples" ? "library" : viewName;
    state.activeView = targetView;

    el.navItems.forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-view") === viewName);
    });

    Object.entries(el.views).forEach(([key, panel]) => {
      if (panel) panel.classList.toggle("active", key === targetView);
    });

    if (targetView === "library") {
      renderLibraryCatalog();
    } else if (targetView === "saved") {
      refreshSavedAnimations();
    }
  }

  function switchMobileTab(tab) {
    state.mobileTab = tab;
    el.mobileTabBtns.forEach((btn) => {
      const isSelected = btn.getAttribute("data-mobile-tab") === tab;
      btn.classList.toggle("active", isSelected);
      btn.setAttribute("aria-selected", String(isSelected));
    });
    if (tab === "code") {
      el.codePanel.classList.remove("mobile-hidden");
      el.previewPanel.classList.add("mobile-hidden");
    } else {
      el.codePanel.classList.add("mobile-hidden");
      el.previewPanel.classList.remove("mobile-hidden");
    }
  }

  // ===================================================================
  // VS CODE DARK+ PYTHON & MANIM SYNTAX HIGHLIGHTING TOKENIZER
  // ===================================================================
  const VSCODE_KEYWORDS = new Set([
    "def", "class", "from", "import", "return", "if", "else", "elif",
    "for", "while", "in", "is", "not", "and", "or", "as", "try",
    "except", "finally", "with", "lambda", "pass", "raise", "yield",
    "break", "continue", "global", "nonlocal", "assert", "del", "async", "await"
  ]);

  const VSCODE_SPECIALS = new Set(["self", "cls"]);
  const VSCODE_CONSTS = new Set(["True", "False", "None"]);

  const MANIM_COLOR_CONSTANTS = new Set([
    "RED", "BLUE", "GREEN", "YELLOW", "WHITE", "BLACK", "PURPLE", "ORANGE",
    "PINK", "TEAL", "CYAN", "MAGENTA", "LIME", "GREY", "GRAY", "GOLD", "MAROON",
    "DARK_BLUE", "LIGHT_PINK", "LIGHT_BROWN", "DARK_BROWN",
    "BLUE_A", "BLUE_B", "BLUE_C", "BLUE_D", "BLUE_E",
    "TEAL_A", "TEAL_B", "TEAL_C", "TEAL_D", "TEAL_E",
    "GREEN_A", "GREEN_B", "GREEN_C", "GREEN_D", "GREEN_E",
    "YELLOW_A", "YELLOW_B", "YELLOW_C", "YELLOW_D", "YELLOW_E",
    "GOLD_A", "GOLD_B", "GOLD_C", "GOLD_D", "GOLD_E",
    "RED_A", "RED_B", "RED_C", "RED_D", "RED_E",
    "MAROON_A", "MAROON_B", "MAROON_C", "MAROON_D", "MAROON_E",
    "PURPLE_A", "PURPLE_B", "PURPLE_C", "PURPLE_D", "PURPLE_E",
    "GREY_A", "GREY_B", "GREY_C", "GREY_D", "GREY_E",
    "UP", "DOWN", "LEFT", "RIGHT", "OUT", "IN", "ORIGIN", "UL", "UR", "DL", "DR"
  ]);

  function highlightPythonVSCode(code) {
    if (!code) return "";

    // Regex tokens:
    // 1. Comments: #.*
    // 2. Triple-quoted strings: """...""" or '''...'''
    // 3. Single-quoted strings (with unclosed quote up to EOL): [frbu]*("..."|'...')
    // 4. Decorators: @\w+
    // 5. Numbers: hex, float, int
    // 6. Identifiers: [a-zA-Z_]\w*
    // 7. Operators: +, -, *, /, ==, etc.
    // 8. Punctuation: (), [], {}, :, ,, .
    // 9. Whitespace
    const tokenRegex = /(#.*$)|("""[\s\S]*?"""|'''[\s\S]*?''')|([frbuFRBU]{0,2}(?:"(?:[^"\\\n]|\\.)*(?:"|$)|'(?:[^'\\\n]|\\.)*(?:'|$)))|(@[a-zA-Z_]\w*)|(\b0x[0-9a-fA-F]+\b|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|([a-zA-Z_]\w*)|([+\-*/%^&|~<>!=:]+)|([(),.\[\]{}])|(\s+)/gm;
    // Sticky O(1) lookahead regexes avoid allocating code.slice(lastIndex) on every identifier
    const nextSymRegex = /\s*([(=:])/y;
    const eqCheckRegex = /\s*==/y;

    let html = "";
    let lastIndex = 0;
    let match;

    while ((match = tokenRegex.exec(code)) !== null) {
      if (match.index > lastIndex) {
        html += escapeHtml(code.slice(lastIndex, match.index));
      }
      lastIndex = tokenRegex.lastIndex;

      const [
        full,
        comment,
        tripleString,
        singleString,
        decorator,
        number,
        identifier,
        operator,
        punct,
        whitespace
      ] = match;

      if (whitespace) {
        html += whitespace;
      } else if (comment) {
        html += `<span class="tok-comment">${escapeHtml(comment)}</span>`;
      } else if (tripleString) {
        const highlightedStr = escapeHtml(tripleString).replace(
          /\\([nrtbfav0\\'""]|x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4})/g,
          '<span class="tok-escape">$&</span>'
        );
        html += `<span class="tok-string">${highlightedStr}</span>`;
      } else if (singleString) {
        const highlightedStr = escapeHtml(singleString).replace(
          /\\([nrtbfav0\\'""]|x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4})/g,
          '<span class="tok-escape">$&</span>'
        );
        html += `<span class="tok-string">${highlightedStr}</span>`;
      } else if (decorator) {
        html += `<span class="tok-decorator">${escapeHtml(decorator)}</span>`;
      } else if (number) {
        html += `<span class="tok-number">${escapeHtml(number)}</span>`;
      } else if (identifier) {
        nextSymRegex.lastIndex = lastIndex;
        const nextCharMatch = nextSymRegex.exec(code);
        const nextSymbol = nextCharMatch ? nextCharMatch[1] : "";
        let isEqOp = false;
        if (nextSymbol === "=") {
          eqCheckRegex.lastIndex = lastIndex;
          isEqOp = eqCheckRegex.test(code);
        }

        if (VSCODE_KEYWORDS.has(identifier)) {
          html += `<span class="tok-keyword">${escapeHtml(identifier)}</span>`;
        } else if (VSCODE_SPECIALS.has(identifier)) {
          html += `<span class="tok-self">${escapeHtml(identifier)}</span>`;
        } else if (VSCODE_CONSTS.has(identifier)) {
          html += `<span class="tok-builtin-const">${escapeHtml(identifier)}</span>`;
        } else if (MANIM_COLOR_CONSTANTS.has(identifier)) {
          html += `<span class="tok-constant">${escapeHtml(identifier)}</span>`;
        } else if (nextSymbol === "=" && !isEqOp) {
          html += `<span class="tok-param">${escapeHtml(identifier)}</span>`;
        } else if (nextSymbol === "(") {
          if (/^[A-Z]/.test(identifier)) {
            html += `<span class="tok-type">${escapeHtml(identifier)}</span>`;
          } else {
            html += `<span class="tok-function">${escapeHtml(identifier)}</span>`;
          }
        } else if (/^[A-Z]/.test(identifier)) {
          html += `<span class="tok-type">${escapeHtml(identifier)}</span>`;
        } else {
          html += `<span class="tok-var">${escapeHtml(identifier)}</span>`;
        }
      } else if (operator) {
        html += `<span class="tok-operator">${escapeHtml(operator)}</span>`;
      } else if (punct) {
        html += `<span class="tok-punct">${escapeHtml(punct)}</span>`;
      } else {
        html += escapeHtml(full);
      }
    }

    if (lastIndex < code.length) {
      html += escapeHtml(code.slice(lastIndex));
    }

    if (code.endsWith("\n")) {
      html += " ";
    }

    return html;
  }

  function syncSyntaxHighlight() {
    if (!el.codeHighlightBody || !el.codeEditor) return;
    const code = el.codeEditor.value || "";
    if (state.lastHighlightedCode !== code) {
      el.codeHighlightBody.innerHTML = highlightPythonVSCode(code);
      state.lastHighlightedCode = code;
    }
    if (el.codeHighlight) {
      el.codeHighlight.scrollTop = el.codeEditor.scrollTop;
      el.codeHighlight.scrollLeft = el.codeEditor.scrollLeft;
    }
  }

  // Exact AnimG Regex Scene Detection + Line Gutter
  function detectSceneFromRegex(code) {
    try {
      const m = String(code || "").match(/class\s+(\w+)\s*\([^)]*\bScene\b[^)]*\)/);
      return m && m[1] ? m[1] : null;
    } catch {
      return null;
    }
  }

  function updateGutterLineClasses(newCursorLine = null) {
    const nodes = state.gutterLineNodes;
    if (!nodes || nodes.length === 0) return;

    if (typeof newCursorLine === "number" && newCursorLine !== state.activeCursorLine) {
      const prevNode = nodes[state.activeCursorLine - 1];
      if (prevNode) prevNode.classList.remove("active-gutter-line");
      const nextNode = nodes[newCursorLine - 1];
      if (nextNode) nextNode.classList.add("active-gutter-line");
      state.activeCursorLine = newCursorLine;
    } else if (typeof newCursorLine === "number") {
      const curNode = nodes[newCursorLine - 1];
      if (curNode) curNode.classList.add("active-gutter-line");
    }

    for (const prevLn of state.prevPlayHighlightLines) {
      if (!state.activeHighlightLines.has(prevLn)) {
        const node = nodes[prevLn - 1];
        if (node) {
          node.classList.remove("gutter-play-active");
          const markerEl = node.firstElementChild;
          if (markerEl) markerEl.textContent = node.getAttribute("data-diag-marker") || "";
        }
      }
    }
    for (const activeLn of state.activeHighlightLines) {
      const node = nodes[activeLn - 1];
      if (node) {
        node.classList.add("gutter-play-active");
        const markerEl = node.firstElementChild;
        if (markerEl && markerEl.textContent !== "▶") markerEl.textContent = "▶";
      }
    }
    state.prevPlayHighlightLines = new Set(state.activeHighlightLines);
  }

  function renderLineGutter() {
    const code = el.codeEditor.value || "";
    syncSyntaxHighlight();

    let lineCount = 1;
    for (let i = 0; i < code.length; i++) {
      if (code.charCodeAt(i) === 10) lineCount++;
    }
    const diagSig = state.diagnostics.map((d) => `${d.line}:${d.severity}:${d.code}`).join("|");
    const gutterSig = `${lineCount}::${diagSig}`;

    if (state.lastGutterSignature === gutterSig && state.gutterLineNodes.length === lineCount) {
      updateGutterLineClasses(state.activeCursorLine);
      el.lineGutter.scrollTop = el.codeEditor.scrollTop;
      return;
    }

    const diagByLine = new Map();
    for (const d of state.diagnostics) {
      const ln = Number(d.line || 1);
      const existing = diagByLine.get(ln);
      if (!existing || (existing.severity !== "error" && d.severity === "error")) {
        diagByLine.set(ln, d);
      }
    }

    const htmlParts = new Array(lineCount);
    for (let i = 1; i <= lineCount; i++) {
      const diag = diagByLine.get(i);
      const isPlayActive = state.activeHighlightLines.has(i);
      const classes = ["gutter-line"];
      let diagMarker = "";
      let title = `Dòng ${i}`;

      if (diag) {
        if (diag.severity === "error") {
          classes.push("gutter-error");
          diagMarker = "✕";
        } else if (diag.severity === "warning") {
          classes.push("gutter-warning");
          diagMarker = "⚠";
        }
        title = `[${diag.code}] ${diag.title}: ${diag.message}`;
      }
      if (i === state.activeCursorLine) {
        classes.push("active-gutter-line");
      }

      let displayMarker = diagMarker;
      if (isPlayActive) {
        classes.push("gutter-play-active");
        displayMarker = "▶";
      }

      htmlParts[i - 1] =
        `<div class="${classes.join(" ")}" data-line="${i}" data-diag-marker="${diagMarker}" title="${escapeHtml(title)}">` +
          `<span class="gutter-marker">${displayMarker}</span>` +
          `<span>${i}</span>` +
        `</div>`;
    }

    el.lineGutter.innerHTML = htmlParts.join("");
    state.gutterLineNodes = Array.from(el.lineGutter.children);
    state.lastGutterSignature = gutterSig;
    state.prevPlayHighlightLines = new Set(state.activeHighlightLines);
    el.lineGutter.scrollTop = el.codeEditor.scrollTop;
    if (el.codeHighlight) {
      el.codeHighlight.scrollTop = el.codeEditor.scrollTop;
      el.codeHighlight.scrollLeft = el.codeEditor.scrollLeft;
    }
  }

  function updateCursorStatus() {
    const pos = el.codeEditor.selectionStart || 0;
    const text = el.codeEditor.value || "";
    let ln = 1;
    let lastNewlineIdx = -1;
    for (let i = 0; i < pos; i++) {
      if (text.charCodeAt(i) === 10) {
        ln++;
        lastNewlineIdx = i;
      }
    }
    const col = pos - lastNewlineIdx;
    el.cursorPosText.textContent = `Dòng ${ln}, Cột ${col}`;
    updateGutterLineClasses(ln);
  }

  function scheduleEditorVisualSync() {
    if (state.visualRafId !== null) return;
    state.visualRafId = window.requestAnimationFrame(() => {
      state.visualRafId = null;
      const quickScene = detectSceneFromRegex(el.codeEditor.value);
      el.sceneHeaderTitle.textContent = quickScene || t("playground.noSceneDetected");
      renderLineGutter();
      updateCursorStatus();
    });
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
    const lineHeight = 22;
    el.codeEditor.scrollTop = Math.max(0, (targetIdx - 4) * lineHeight);
    el.lineGutter.scrollTop = el.codeEditor.scrollTop;
    if (el.codeHighlight) {
      el.codeHighlight.scrollTop = el.codeEditor.scrollTop;
      el.codeHighlight.scrollLeft = el.codeEditor.scrollLeft;
    }
    updateCursorStatus();
  }

  function updateSceneSelector(availableScenes, currentScene) {
    const regexScene = detectSceneFromRegex(el.codeEditor.value);
    const detected = currentScene || regexScene || (availableScenes && availableScenes[0]) || null;
    el.sceneHeaderTitle.textContent = detected || t("playground.noSceneDetected");

    const scenes = availableScenes || (detected ? [detected] : []);
    const prev = state.selectedScene;
    el.sceneSelect.innerHTML = `<option value="">Auto: ${escapeHtml(detected || "Scene")}</option>`;
    for (const sc of scenes) {
      const opt = document.createElement("option");
      opt.value = sc;
      opt.textContent = sc;
      if (sc === prev) opt.selected = true;
      el.sceneSelect.appendChild(opt);
    }
  }

  function renderDiagnosticsPanel() {
    const diags = state.diagnostics || [];
    el.diagCountBadge.textContent = String(diags.length);

    if (diags.length === 0) {
      el.diagnosticsList.innerHTML =
        `<div class="diag-item">` +
          `<div>` +
            `<strong><span class="diag-code">PASS</span>0 Lỗi, 0 Cảnh báo — Mã nguồn hợp lệ 100%</strong>` +
            `<p style="font-size:12px;color:#4B5E69;margin-top:2px;">Đạt toàn bộ quy tắc cú pháp AST, Sandbox bảo mật và ngữ nghĩa Manim Community.</p>` +
          `</div>` +
        `</div>`;
      return;
    }

    el.diagnosticsList.innerHTML = diags
      .map((d) => {
        const sevClass = `severity-${d.severity || "error"}`;
        return (
          `<div class="diag-item ${sevClass}" data-line="${d.line || 1}">` +
            `<div>` +
              `<div><span class="diag-code">${escapeHtml(d.code)}</span><strong>${escapeHtml(d.title)}</strong> — ${escapeHtml(d.message)}</div>` +
              (d.suggestion
                ? `<div style="font-size:12px;color:#4B5E69;margin-top:3px;">💡 Gợi ý: ${escapeHtml(d.suggestion)}</div>`
                : "") +
            `</div>` +
            `<span class="mono" style="font-size:11.5px;white-space:nowrap;">Dòng ${d.line}:${d.column}</span>` +
          `</div>`
        );
      })
      .join("");

    el.diagnosticsList.querySelectorAll(".diag-item[data-line]").forEach((node) => {
      node.addEventListener("click", () => {
        jumpToLine(Number(node.getAttribute("data-line") || "1"));
      });
    });
  }

  function renderSymbolsPanel() {
    const symbols = state.symbols || [];
    el.symbolCountBadge.textContent = String(symbols.length);
    if (symbols.length === 0) {
      el.symbolsTableBody.innerHTML = `<tr><td colspan="6" style="color:#7A8C96;">Chưa có bảng ký hiệu AST.</td></tr>`;
      return;
    }
    el.symbolsTableBody.innerHTML = symbols
      .map(
        (s) =>
          `<tr class="symbol-row" data-line="${s.line || 1}" style="cursor:pointer;">` +
            `<td class="mono" style="color:#00684A;font-weight:700;">${escapeHtml(s.name)}</td>` +
            `<td>${escapeHtml(s.kind)}</td>` +
            `<td class="mono">${escapeHtml(s.type_name)}</td>` +
            `<td class="mono">${escapeHtml(s.scope)}</td>` +
            `<td class="mono">Dòng ${s.line}:${s.column}</td>` +
            `<td class="mono" style="color:#4B5E69;">${escapeHtml(s.details)}</td>` +
          `</tr>`
      )
      .join("");

    el.symbolsTableBody.querySelectorAll(".symbol-row").forEach((row) => {
      row.addEventListener("click", () => {
        jumpToLine(Number(row.getAttribute("data-line") || "1"));
      });
    });
  }

  function renderTimelineBeats() {
    const beats = state.timeline || [];
    if (beats.length === 0) {
      el.timelineBeatsBar.innerHTML = `<span style="font-size:12px;color:#7A8C96;">Chưa có nhịp hoạt hình self.play / self.wait.</span>`;
      return;
    }
    el.timelineBeatsBar.innerHTML = beats
      .map((b, idx) => {
        const isActive = idx === state.activeBeatIndex;
        const rangeStr =
          b.duration > 0
            ? `${b.start_time.toFixed(1)}s → ${b.end_time.toFixed(1)}s`
            : `@ ${b.start_time.toFixed(1)}s`;
        return (
          `<button type="button" class="beat-chip ${isActive ? "active" : ""}" data-beat-idx="${idx}" title="${escapeHtml(b.code_snippet)}">` +
            `<div class="beat-chip-top">` +
              `<span>#${b.index} ${escapeHtml(b.kind.toUpperCase())}</span>` +
              `<span class="beat-chip-line">Dòng ${b.line_start}</span>` +
            `</div>` +
            `<div class="beat-chip-bottom">${escapeHtml(b.label)}</div>` +
            `<div class="beat-chip-bottom" style="color:#00684A;font-weight:600;">${escapeHtml(rangeStr)}</div>` +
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
      el.activeBeatIndicator.textContent = `t = ${curT.toFixed(2)}s · Nhịp #${beat.index} (Dòng ${beat.line_start})`;
    } else {
      const curT = el.manimVideo.currentTime || 0;
      el.activeBeatIndicator.textContent = `t = ${curT.toFixed(2)}s`;
    }

    el.timelineBeatsBar.querySelectorAll(".beat-chip").forEach((chip, idx) => {
      chip.classList.toggle("active", idx === beatIdx);
    });
    updateGutterLineClasses();
  }

  function handleVideoTimeUpdate() {
    if (!el.chkFollowPlayback.checked) return;
    const tNow = el.manimVideo.currentTime || 0;
    const beats = state.timeline || [];
    let matchedIdx = -1;

    for (let i = 0; i < beats.length; i++) {
      const b = beats[i];
      if (b.duration > 0 && tNow >= b.start_time - 0.03 && tNow <= b.end_time + 0.05) {
        matchedIdx = i;
        break;
      }
    }

    if (matchedIdx !== state.activeBeatIndex) {
      setActiveBeat(matchedIdx);
    } else if (matchedIdx >= 0) {
      const b = beats[matchedIdx];
      el.activeBeatIndicator.textContent = `t = ${tNow.toFixed(2)}s · Nhịp #${b.index} (Dòng ${b.line_start})`;
    } else {
      el.activeBeatIndicator.textContent = `t = ${tNow.toFixed(2)}s`;
    }
  }

  function applyCompilerResponse(res, isFullRender = false) {
    state.diagnostics = res.diagnostics || [];
    state.symbols = res.symbols || [];
    state.timeline = res.timeline || [];
    state.stages = res.stages || [];

    updateSceneSelector(res.available_scenes || [], res.scene_name);

    const astSum = res.ast_summary || {};
    const errCount = state.diagnostics.filter((d) => d.severity === "error").length;
    el.astQuickStats.textContent =
      errCount > 0
        ? `AST: ${errCount} lỗi`
        : `AST: ${astSum.total_ast_nodes || 0} nút · ${state.timeline.length} nhịp (~${(res.estimated_video_seconds || 0).toFixed(1)}s)`;

    if (res.lowered_code) {
      el.loweredCodeOutput.textContent = res.lowered_code;
    }

    const logLines = [];
    logLines.push(`=== ANIMG 1080P MANIM COMPILER (${res.status?.toUpperCase()}) ===`);
    logLines.push(`Scene       : ${res.scene_name || "None"}`);
    logLines.push(`Độ phân giải: 1920x1080 (Full HD 1080p)`);
    logLines.push(`Thời gian   : ${res.total_duration_ms || 0} ms ${res.cache_hit ? "(Cache HIT ⚡)" : ""}`);
    for (const st of state.stages) {
      logLines.push(`[${st.status.toUpperCase()}] ${st.name} (${st.duration_ms} ms) — ${st.detail}`);
    }
    if (res.compiler_stdout) logLines.push("\n" + res.compiler_stdout);
    if (res.compiler_stderr) logLines.push("\n" + res.compiler_stderr);
    el.compilerLogOutput.textContent = logLines.join("\n");

    const p4 = state.stages.find((s) => s.id === "manim_render");
    const speedDetail = p4 && p4.detail && p4.detail.includes("Tốc độ:")
      ? p4.detail.split("·")[1]?.trim() || ""
      : "";

    el.pipelineSummaryText.textContent =
      errCount > 0
        ? `${errCount} lỗi cần sửa`
        : isFullRender
          ? `Đã xuất 1080p (${res.total_duration_ms} ms${res.cache_hit ? " · Cache ⚡" : (speedDetail ? " · " + speedDetail : "")})`
          : `AST hợp lệ (${res.total_duration_ms} ms)`;

    renderDiagnosticsPanel();
    renderSymbolsPanel();
    renderTimelineBeats();
    renderLineGutter();
  }

  function normalizeCodeClient(code) {
    return String(code || "")
      .split("\n")
      .map((line) => {
        const trimmed = line.trim();
        if (!trimmed || trimmed.startsWith("#")) return "";
        return line.replace(/\s+$/, "");
      })
      .filter((line) => line.length > 0)
      .join("\n");
  }

  function isSingleLineCommentOnlyEdit(prevCode, nextCode) {
    if (prevCode === nextCode) return true;
    const prevLines = String(prevCode || "").split("\n");
    const nextLines = String(nextCode || "").split("\n");
    if (prevLines.length !== nextLines.length) return false;
    let diffLines = 0;
    for (let i = 0; i < prevLines.length; i++) {
      if (prevLines[i] === nextLines[i]) continue;
      diffLines++;
      if (diffLines > 1) return false;
      const prevTrim = prevLines[i].trim();
      const nextTrim = nextLines[i].trim();
      if (prevTrim.startsWith("#") && nextTrim.startsWith("#")) {
        continue;
      }
      const stripInlineComment = (ln) => {
        const idx = ln.indexOf("#");
        return idx >= 0 ? ln.slice(0, idx).trimEnd() : ln.trimEnd();
      };
      const pHash = prevLines[i].indexOf("#");
      const nHash = nextLines[i].indexOf("#");
      if (pHash >= 0 && nHash >= 0 && stripInlineComment(prevLines[i]) === stripInlineComment(nextLines[i])) {
        continue;
      }
      return false;
    }
    return diffLines === 1;
  }

  function compactRenderResult(res) {
    if (!res || typeof res !== "object") return null;
    const {
      compiler_stdout: _dropStdout,
      compiler_stderr: _dropStderr,
      lowered_code: _dropLowered,
      symbols: _dropSymbols,
      ...slim
    } = res;
    return slim;
  }

  function saveWorkspaceToStorage() {
    if (state.saveDebounceTimer) {
      clearTimeout(state.saveDebounceTimer);
      state.saveDebounceTimer = null;
    }
    try {
      if (!el.codeEditor) return;
      const code = el.codeEditor.value || "";
      window.localStorage.setItem(RAW_CODE_STORAGE_KEY, code);
      const payload = {
        version: 1,
        code,
        selectedScene: state.selectedScene || el.sceneSelect?.value || "",
        quality: state.quality || "low",
        currentTemplateId: state.currentTemplateId || el.templateSelect?.value || "",
        formulaBadge: el.formulaBadge?.textContent || "",
        cursorStart: el.codeEditor.selectionStart || 0,
        cursorEnd: el.codeEditor.selectionEnd || 0,
        lastRenderedCode: state.lastRenderedCode || "",
        lastRenderedScene: state.lastRenderedScene || "",
        lastRenderedQuality: state.lastRenderedQuality || "",
        lastRenderedResult: compactRenderResult(state.lastRenderedResult),
        savedAt: Date.now(),
      };
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
      if (el.autosaveStatusText) {
        const timeStr = new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        });
        el.autosaveStatusText.textContent =
          state.locale === "en" ? `Auto-saved (${timeStr})` : `Đã lưu tự động (${timeStr})`;
      }
    } catch (err) {
      // Ignore storage quota errors in private mode
    }
  }

  function scheduleWorkspaceSave(delayMs = 180) {
    if (state.saveDebounceTimer) {
      clearTimeout(state.saveDebounceTimer);
    }
    state.saveDebounceTimer = setTimeout(() => {
      state.saveDebounceTimer = null;
      saveWorkspaceToStorage();
    }, delayMs);
  }

  function loadWorkspaceFromStorage() {
    try {
      const rawJson = window.localStorage.getItem(STORAGE_KEY);
      if (rawJson) {
        const parsed = JSON.parse(rawJson);
        if (parsed && typeof parsed.code === "string" && parsed.code.trim().length > 0) {
          return parsed;
        }
      }
      const rawCode = window.localStorage.getItem(RAW_CODE_STORAGE_KEY);
      if (typeof rawCode === "string" && rawCode.trim().length > 0) {
        return {
          version: 1,
          code: rawCode,
          selectedScene: "",
          quality: state.quality || "low",
          currentTemplateId: state.currentTemplateId || "",
          formulaBadge: "",
          cursorStart: 0,
          cursorEnd: 0,
          lastRenderedCode: "",
          lastRenderedScene: "",
          lastRenderedQuality: "",
          lastRenderedResult: null,
          savedAt: Date.now(),
        };
      }
    } catch (err) {
      // Ignore storage read errors
    }
    return null;
  }

  async function runAstCheck() {
    if (state.checkAbortController) {
      try {
        state.checkAbortController.abort();
      } catch {}
    }
    const controller = new AbortController();
    state.checkAbortController = controller;

    try {
      const resp = await fetch("/api/compile/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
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
      if (err && err.name === "AbortError") {
        return null;
      }
      console.error("AST Check failed:", err);
      return null;
    } finally {
      if (state.checkAbortController === controller) {
        state.checkAbortController = null;
      }
    }
  }

  async function runFullCompileAndRender() {
    if (state.isCompiling) return;

    if (state.checkDebounceTimer) {
      clearTimeout(state.checkDebounceTimer);
      state.checkDebounceTimer = null;
    }
    if (state.checkAbortController) {
      try {
        state.checkAbortController.abort();
      } catch {}
      state.checkAbortController = null;
    }

    saveWorkspaceToStorage();

    const currentCode = el.codeEditor.value || "";
    const currentScene = el.sceneSelect.value || "";
    const currentQuality = state.quality || "low";

    // Skip redundant network render when code only differs by comments/blank lines and video is already loaded
    if (
      state.lastRenderedResult &&
      state.lastRenderedResult.ok &&
      state.lastRenderedResult.video_url &&
      state.lastRenderedScene === currentScene &&
      state.lastRenderedQuality === currentQuality &&
      normalizeCodeClient(currentCode) === normalizeCodeClient(state.lastRenderedCode) &&
      el.manimVideo &&
      el.manimVideo.src
    ) {
      if (window.innerWidth < 1024) {
        switchMobileTab("preview");
      }
      const cachedRes = {
        ...state.lastRenderedResult,
        cache_hit: true,
        total_duration_ms: 0.0,
      };
      applyCompilerResponse(cachedRes, true);
      el.videoEmptyState.classList.add("hidden");
      el.videoErrorOverlay.classList.add("hidden");
      el.videoRenderingOverlay.classList.add("hidden");
      const fpsLabel = state.quality === "high" ? "60fps" : "30fps";
      el.renderStatusBadge.textContent = `1080p Full HD · ${fpsLabel} · Cache ⚡ (0.0s)`;
      el.manimVideo.currentTime = 0;
      el.manimVideo.play().catch(() => {});
      return;
    }

    state.isCompiling = true;

    // On mobile screens, switch automatically to Preview tab just like AnimG
    if (window.innerWidth < 1024) {
      switchMobileTab("preview");
    }

    el.btnCompileRender.disabled = true;
    el.compileSpinner.classList.remove("hidden");
    el.compilePlayIcon.classList.add("hidden");
    el.compileBtnLabel.textContent = t("common.rendering");

    el.videoEmptyState.classList.add("hidden");
    el.videoErrorOverlay.classList.add("hidden");
    el.videoRenderingOverlay.classList.remove("hidden");
    if (el.renderingPhaseSubtitle) {
      el.renderingPhaseSubtitle.textContent = t("common.renderingTakeMoment");
    }

    const requestBody = {
      code: currentCode,
      scene_name: currentScene || null,
      quality: currentQuality,
    };

    try {
      const startJob = async () => {
        const resp = await fetch("/api/compile/start", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(requestBody),
        });
        const raw = await resp.text();
        return JSON.parse(raw);
      };

      let jobPayload;
      try {
        jobPayload = await startJob();
      } catch (firstErr) {
        // Automatic retry once if cloud machine was waking up or restarting
        await new Promise((r) => setTimeout(r, 1500));
        jobPayload = await startJob();
      }

      if (jobPayload.partial_result) {
        applyCompilerResponse(jobPayload.partial_result, false);
      }

      let data = jobPayload.result || null;
      let jobId = jobPayload.job_id;
      let restartAttempts = 0;
      const maxRestartRetries = 2;
      const clientT0 = performance.now();
      let pollCount = 0;

      while (!jobPayload.done && jobId) {
        pollCount++;
        const pollDelay = pollCount <= 2 ? 300 : (pollCount <= 5 ? 600 : 1000);
        await new Promise((r) => setTimeout(r, pollDelay));
        const elapsedClient = ((performance.now() - clientT0) / 1000).toFixed(1);
        if (el.renderingPhaseSubtitle) {
          el.renderingPhaseSubtitle.textContent =
            `Đang kết xuất video hoạt ảnh chuẩn 1080p (1920×1080)… ${elapsedClient}s (không giới hạn thời gian)`;
        }

        let statusPayload = null;
        const pollController = new AbortController();
        const pollTimeoutId = setTimeout(() => pollController.abort(), 15_000);
        try {
          const pollResp = await fetch(`/api/compile/status/${encodeURIComponent(jobId)}`, {
            signal: pollController.signal,
          });
          const pollText = await pollResp.text();
          statusPayload = JSON.parse(pollText);
        } catch (pollErr) {
          // Transient network blip or single-request stall; keep polling indefinitely until done
          continue;
        } finally {
          clearTimeout(pollTimeoutId);
        }

        if (statusPayload.status === "not_found") {
          if (restartAttempts < maxRestartRetries) {
            restartAttempts += 1;
            jobPayload = await startJob();
            jobId = jobPayload.job_id;
            if (jobPayload.done && jobPayload.result) {
              data = jobPayload.result;
              break;
            }
            continue;
          }
          throw new Error("Phiên biên dịch trên máy chủ đã bị đặt lại. Vui lòng thử Kết xuất lại.");
        }

        if (statusPayload.done) {
          if (!statusPayload.result) {
            throw new Error(
              statusPayload.error || "Phiên kết xuất kết thúc nhưng không có dữ liệu đầu ra."
            );
          }
          data = statusPayload.result;
          break;
        }
      }

      if (!data) {
        throw new Error("Không nhận được kết quả từ trình biên dịch Manim.");
      }

      applyCompilerResponse(data, true);
      el.videoRenderingOverlay.classList.add("hidden");
      Promise.allSettled([refreshJobsHistory(), refreshSavedAnimations()]);

      if (data.ok && data.video_url) {
        state.lastRenderedCode = currentCode;
        state.lastRenderedScene = currentScene;
        state.lastRenderedQuality = currentQuality;
        state.lastRenderedResult = data;
        saveWorkspaceToStorage();

        const cacheBustedUrl = `${data.video_url}?v=${Date.now()}`;
        el.manimVideo.src = cacheBustedUrl;
        el.manimVideo.load();
        el.manimVideo.play().catch(() => {});

        const fpsLabel = state.quality === "high" ? "60fps" : "30fps";
        const durSec = ((data.total_duration_ms || 0) / 1000).toFixed(1);
        el.renderStatusBadge.textContent = data.cache_hit
          ? `1080p Full HD · ${fpsLabel} · Cache ⚡ (0.0s)`
          : `1080p Full HD · ${fpsLabel} · Xong trong ${durSec}s`;
        el.btnDownloadMp4.href = data.video_url;
        el.btnDownloadMp4.download = `${data.scene_name || "manim"}_1080p.mp4`;
        el.btnDownloadMp4.classList.remove("disabled-link");
        el.btnCapturePng.disabled = false;
      } else {
        el.videoErrorOverlay.classList.remove("hidden");
        const firstErr = (data.diagnostics || []).find((d) => d.severity === "error");
        el.errorOverlayTitle.textContent = firstErr
          ? `[${firstErr.code}] ${firstErr.title} (Dòng ${firstErr.line})`
          : t("playground.renderFailed");

        const detailLines = (data.diagnostics || [])
          .map(
            (d) =>
              `[${d.code}] Dòng ${d.line}:${d.column} — ${d.message}` +
              (d.source_line ? `\n    ${d.source_line}\n    ${d.pointer || ""}` : "") +
              (d.suggestion ? `\n    💡 ${d.suggestion}` : "")
          )
          .join("\n\n");
        el.errorOverlayMessage.textContent =
          detailLines || data.error || data.compiler_stderr || "Render video thất bại.";
      }
    } catch (err) {
      el.videoRenderingOverlay.classList.add("hidden");
      el.videoErrorOverlay.classList.remove("hidden");
      el.errorOverlayTitle.textContent = t("playground.renderFailed");
      const errMsg = err?.message || String(err);
      if (errMsg.includes("Unexpected end of JSON input") || errMsg.includes("Failed to execute 'json'")) {
        el.errorOverlayMessage.textContent =
          "Kết nối tới máy chủ kết xuất bị ngắt quãng hoặc quá thời gian chờ (Cloud Proxy Timeout).\n\n" +
          "💡 Cách khắc phục:\n" +
          "1. Hãy chọn chế độ '1080p · 30 FPS (Nhanh)' ở góc trên để giảm 50% thời gian render.\n" +
          "2. Hoặc chạy trên máy tính nội bộ (http://127.0.0.1:8765) để tận dụng toàn bộ sức mạnh CPU Apple Silicon.";
      } else if (errMsg.includes("Failed to fetch") || errMsg.includes("NetworkError") || errMsg.includes("Load failed")) {
        el.errorOverlayMessage.textContent =
          "Không kết nối được tới máy chủ Manim nội bộ (127.0.0.1:8765).\n\n" +
          "💡 Nguyên nhân & Cách khắc phục:\n" +
          "• Cửa sổ chạy máy chủ nội bộ đã bị đóng hoặc tắt.\n" +
          "• Bạn chỉ cần nhấp đúp mở lại file Chay_Windows.bat (trên Windows) hoặc Chay_Mac.command (trên Mac), sau đó bấm 'Kết xuất' lại!";
      } else {
        el.errorOverlayMessage.textContent = errMsg;
      }
    } finally {
      state.isCompiling = false;
      el.btnCompileRender.disabled = false;
      el.compileSpinner.classList.add("hidden");
      el.compilePlayIcon.classList.remove("hidden");
      el.compileBtnLabel.textContent = t("common.render");
      if (el.renderingPhaseSubtitle) {
        el.renderingPhaseSubtitle.textContent = t("common.renderingTakeMoment");
      }
    }
  }

  async function runAutoFix() {
    try {
      const resp = await fetch("/api/playground/fix-code", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: el.codeEditor.value,
          error_message: el.errorOverlayMessage.textContent || "",
        }),
      });
      const data = await resp.json();
      if (data.fixed_code && data.fixed_code !== el.codeEditor.value) {
        el.codeEditor.value = data.fixed_code;
        state.lastCodeValue = data.fixed_code;
        saveWorkspaceToStorage();
      }
      el.videoErrorOverlay.classList.add("hidden");
      await runFullCompileAndRender();
    } catch (err) {
      console.error("Auto-fix failed:", err);
    }
  }

  async function refreshJobsHistory() {
    try {
      const resp = await fetch("/api/jobs");
      const data = await resp.json();
      const jobs = data.jobs || [];
      el.jobsCountBadge.textContent = String(jobs.length);
      if (jobs.length === 0) {
        el.jobsTableBody.innerHTML = `<tr><td colspan="7" style="color:#7A8C96;">Chưa có phiên kết xuất.</td></tr>`;
        return;
      }
      el.jobsTableBody.innerHTML = jobs
        .map((j) => {
          const tStr = new Date((j.timestamp || 0) * 1000).toLocaleTimeString();
          return (
            `<tr>` +
              `<td class="mono">${escapeHtml(tStr)}</td>` +
              `<td class="mono" style="color:#00684A;font-weight:600;">${escapeHtml(j.job_id)}</td>` +
              `<td class="mono">${escapeHtml(j.scene_name)}</td>` +
              `<td class="mono">${escapeHtml(j.resolution || "1920x1080")}</td>` +
              `<td>${escapeHtml(j.status)}</td>` +
              `<td class="mono">${j.cache_hit ? "HIT ⚡" : "RENDER"}</td>` +
              `<td class="mono">${j.duration_ms} ms</td>` +
            `</tr>`
          );
        })
        .join("");
    } catch (err) {
      console.error("Failed to load jobs:", err);
    }
  }

  async function refreshSavedAnimations() {
    try {
      const resp = await fetch("/api/saved-animations");
      const data = await resp.json();
      state.savedAnimations = data.animations || [];
      el.savedCountBadge.textContent = String(state.savedAnimations.length);
      if (data.saved_dir && el.savedDirPathCode) {
        el.savedDirPathCode.textContent = data.saved_dir;
      }

      if (state.savedAnimations.length === 0) {
        el.savedAnimationsGrid.innerHTML =
          `<div class="catalog-card">` +
            `<p class="catalog-card-title">Chưa có video 1080p nào được lưu</p>` +
            `<p class="catalog-card-desc">Hãy nhấn Kết xuất trong Sân chơi để tự động lưu video 1080p đầu tiên vào máy của bạn.</p>` +
          `</div>`;
        return;
      }

      el.savedAnimationsGrid.innerHTML = state.savedAnimations
        .map(
          (item, idx) =>
            `<div class="catalog-card">` +
              `<div>` +
                `<div class="catalog-card-top">` +
                  `<span class="badge-resolution">${escapeHtml(item.resolution || "1920x1080")} · ${escapeHtml(item.fps || 60)}fps</span>` +
                  `<span class="mono" style="font-size:11.5px;color:#4B5E69;">${escapeHtml(item.created_at)}</span>` +
                `</div>` +
                `<h3 class="catalog-card-title">${escapeHtml(item.title || item.scene_name)}</h3>` +
                `<p class="catalog-card-desc mono" style="font-size:11.5px;word-break:break-all;">📁 ${escapeHtml(item.saved_mp4_path)}</p>` +
              `</div>` +
              `<div class="catalog-card-footer">` +
                `<span class="mono" style="font-size:12px;color:#00684A;font-weight:700;">${escapeHtml(item.size_kb)} KB</span>` +
                `<div style="display:flex;gap:8px;flex-wrap:wrap;">` +
                  `<button type="button" class="btn-secondary-sm btn-download-saved-py" data-saved-idx="${idx}" title="Tải file mã nguồn .py về máy">Tải Code .py</button>` +
                  `<a class="btn-secondary-sm" href="${escapeHtml(item.video_url)}" download="${escapeHtml(item.scene_name)}_1080p.mp4" style="text-decoration:none;">Tải MP4</a>` +
                  `<button type="button" class="btn-primary-sm btn-load-saved" data-saved-idx="${idx}" style="cursor:pointer;">Mở trong Sân chơi</button>` +
                `</div>` +
              `</div>` +
            `</div>`
        )
        .join("");

      el.savedAnimationsGrid.querySelectorAll(".btn-download-saved-py").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = state.savedAnimations[Number(btn.getAttribute("data-saved-idx"))];
          if (!item) return;
          downloadPythonSource(item.code || "", item.scene_name || "ManimScene");
        });
      });

      el.savedAnimationsGrid.querySelectorAll(".btn-load-saved").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const item = state.savedAnimations[Number(btn.getAttribute("data-saved-idx"))];
          if (!item) return;
          el.codeEditor.value = item.code || el.codeEditor.value;
          state.lastCodeValue = el.codeEditor.value;
          saveWorkspaceToStorage();
          switchView("playground");
          await runFullCompileAndRender();
        });
      });
    } catch (err) {
      console.error("Failed to fetch saved animations:", err);
    }
  }

  function renderLibraryCatalog() {
    const subjFilter = el.librarySubjectFilter?.value || "all";
    const audFilter = el.libraryAudienceFilter?.value || "all";

    const filtered = state.templates.filter((tpl) => {
      if (subjFilter !== "all" && tpl.subject !== subjFilter) return false;
      if (audFilter !== "all" && tpl.audience !== audFilter) return false;
      return true;
    });

    el.libraryCardsGrid.innerHTML = filtered
      .map(
        (tpl) =>
          `<div class="catalog-card">` +
            `<div>` +
              `<div class="catalog-card-top">` +
                `<span class="catalog-category-tag">${escapeHtml(tpl.category)}</span>` +
                `<span class="formula-tag mono">${escapeHtml(tpl.formula)}</span>` +
              `</div>` +
              `<h3 class="catalog-card-title">${escapeHtml(tpl.title)}</h3>` +
              `<p class="catalog-card-desc">${escapeHtml(tpl.description)}</p>` +
            `</div>` +
            `<div class="catalog-card-footer">` +
              `<span class="mono" style="font-size:12px;color:#4B5E69;">class ${escapeHtml(tpl.scene_name)}(Scene)</span>` +
              `<button type="button" class="btn-primary-sm btn-open-tpl" data-tpl-id="${escapeHtml(tpl.id)}" style="cursor:pointer;">` +
                `Mở &amp; Kết xuất 1080p →` +
              `</button>` +
            `</div>` +
          `</div>`
      )
      .join("");

    el.libraryCardsGrid.querySelectorAll(".btn-open-tpl").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const tplId = btn.getAttribute("data-tpl-id");
        const tpl = state.templates.find((item) => item.id === tplId);
        if (!tpl) return;
        state.currentTemplateId = tpl.id;
        state.selectedScene = "";
        el.templateSelect.value = tpl.id;
        el.codeEditor.value = tpl.code;
        state.lastCodeValue = tpl.code;
        el.formulaBadge.textContent = tpl.formula || tpl.category;
        saveWorkspaceToStorage();
        switchView("playground");
        await runFullCompileAndRender();
      });
    });
  }

  async function handleCreatorGenerate() {
    const prompt = el.creatorPromptInput.value.trim();
    const subject = el.creatorSubjectSelect.value;
    const model = el.creatorModelSelect.value;

    el.btnGenerateFromPrompt.disabled = true;
    try {
      const resp = await fetch("/api/creator/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, subject, model }),
      });
      const data = await resp.json();
      if (data.ok) {
        state.generatedCreatorItem = data;
        el.creatorResultTitle.textContent = `${data.title} (${data.scene_name})`;
        el.creatorResultFormula.textContent = data.formula || data.category;
        el.creatorSpecOutput.textContent = data.specification;
        el.creatorCodeOutput.textContent = data.code;
        el.creatorResultBox.classList.remove("hidden");
      }
    } catch (err) {
      console.error("Creator generation error:", err);
    } finally {
      el.btnGenerateFromPrompt.disabled = false;
    }
  }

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
    link.download = `${el.sceneHeaderTitle.textContent || "manim"}_1080p_${video.currentTime.toFixed(2)}s.png`;
    link.click();
  }

  function downloadPythonSource(codeToExport = null, defaultName = null) {
    const rawCode = typeof codeToExport === "string" ? codeToExport : (el.codeEditor.value || "");
    if (!rawCode.trim()) return;
    const sceneName = (
      defaultName ||
      el.sceneSelect.value ||
      el.sceneHeaderTitle.textContent ||
      "ManimScene"
    ).trim().replace(/[^a-zA-Z0-9_]/g, "_") || "ManimScene";
    const filename = `${sceneName}.py`;

    const blob = new Blob([rawCode], { type: "text/x-python;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  async function init() {
    // Guarantee saving source code and workspace state before user closes or hides the tab
    window.addEventListener("beforeunload", () => {
      saveWorkspaceToStorage();
    });
    window.addEventListener("pagehide", () => {
      saveWorkspaceToStorage();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        saveWorkspaceToStorage();
      }
    });

    // Navigation Events
    el.brandHomeLink.addEventListener("click", (e) => {
      e.preventDefault();
      switchView("playground");
    });

    el.navItems.forEach((btn) => {
      btn.addEventListener("click", () => {
        switchView(btn.getAttribute("data-view"));
      });
    });

    el.btnSupportMenu.addEventListener("click", (e) => {
      e.stopPropagation();
      el.supportDropdownMenu.classList.toggle("hidden");
    });

    document.addEventListener("click", (e) => {
      if (el.supportDropdownWrap && !el.supportDropdownWrap.contains(e.target)) {
        el.supportDropdownMenu.classList.add("hidden");
      }
    });

    document.querySelectorAll("[data-view-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        el.supportDropdownMenu.classList.add("hidden");
        switchView(btn.getAttribute("data-view-jump"));
      });
    });

    el.btnOpenHowItWorks.addEventListener("click", () => {
      el.supportDropdownMenu.classList.add("hidden");
      el.howItWorksModal.classList.remove("hidden");
    });

    el.btnCloseHowModal.addEventListener("click", () => {
      el.howItWorksModal.classList.add("hidden");
    });

    el.howItWorksModal.addEventListener("click", (e) => {
      if (e.target === el.howItWorksModal) {
        el.howItWorksModal.classList.add("hidden");
      }
    });

    el.btnToggleLang.addEventListener("click", () => {
      state.locale = state.locale === "vi" ? "en" : "vi";
      applyLocale();
    });

    el.mobileTabBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        switchMobileTab(btn.getAttribute("data-mobile-tab"));
      });
    });

    // Editor Events
    el.codeEditor.addEventListener("scroll", () => {
      el.lineGutter.scrollTop = el.codeEditor.scrollTop;
      if (el.codeHighlight) {
        el.codeHighlight.scrollTop = el.codeEditor.scrollTop;
        el.codeHighlight.scrollLeft = el.codeEditor.scrollLeft;
      }
    }, { passive: true });

    el.codeEditor.addEventListener("input", () => {
      const nextCode = el.codeEditor.value;
      const prevCode = state.lastCodeValue;
      state.lastCodeValue = nextCode;
      scheduleWorkspaceSave();

      const quickScene = detectSceneFromRegex(nextCode);
      el.sceneHeaderTitle.textContent = quickScene || t("playground.noSceneDetected");
      scheduleEditorVisualSync();
      clearTimeout(state.checkDebounceTimer);

      // Skip network AST check if user is only editing inside a single-line # comment
      if (isSingleLineCommentOnlyEdit(prevCode, nextCode)) {
        return;
      }

      state.checkDebounceTimer = setTimeout(() => {
        runAstCheck();
      }, 300);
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
        state.lastCodeValue = el.codeEditor.value;
        scheduleWorkspaceSave();
        scheduleEditorVisualSync();
      }
    });

    el.qualityBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.quality = btn.getAttribute("data-quality") || "high";
        el.qualityBtns.forEach((b) => b.classList.toggle("active", b === btn));
        saveWorkspaceToStorage();
      });
    });

    el.templateSelect.addEventListener("change", async () => {
      const tplId = el.templateSelect.value;
      const tpl = state.templates.find((item) => item.id === tplId);
      if (!tpl) return;
      state.currentTemplateId = tpl.id;
      state.selectedScene = "";
      el.codeEditor.value = tpl.code;
      state.lastCodeValue = tpl.code;
      el.formulaBadge.textContent = tpl.formula || tpl.category;
      saveWorkspaceToStorage();
      renderLineGutter();
      updateCursorStatus();
      await runFullCompileAndRender();
    });

    el.sceneSelect.addEventListener("change", () => {
      state.selectedScene = el.sceneSelect.value;
      saveWorkspaceToStorage();
      runAstCheck();
    });

    el.btnCopyCode.addEventListener("click", () => {
      navigator.clipboard?.writeText(el.codeEditor.value || "");
      el.copyCodeLabel.textContent = t("common.copied");
      setTimeout(() => {
        el.copyCodeLabel.textContent = t("common.copyCode");
      }, 1400);
    });

    el.btnCheckAst.addEventListener("click", () => runAstCheck());
    el.btnAutoFix.addEventListener("click", () => runAutoFix());
    el.btnOverlayAutoFix.addEventListener("click", () => runAutoFix());
    el.btnCompileRender.addEventListener("click", () => runFullCompileAndRender());
    el.btnCapturePng.addEventListener("click", captureVideoFramePng);
    el.btnDownloadPy.addEventListener("click", () => downloadPythonSource());
    el.btnExportCodeTop?.addEventListener("click", () => downloadPythonSource());
    el.btnExportSource?.addEventListener("click", () => downloadPythonSource());

    el.btnToggleInspector.addEventListener("click", () => {
      el.inspectorDrawer.classList.toggle("hidden");
    });

    el.btnCloseInspector.addEventListener("click", () => {
      el.inspectorDrawer.classList.add("hidden");
    });

    el.dockTabs.forEach((btn) => {
      btn.addEventListener("click", () => {
        const tabName = btn.getAttribute("data-tab");
        el.dockTabs.forEach((b) => b.classList.toggle("active", b === btn));
        Object.entries(el.dockPanels).forEach(([k, p]) => {
          if (p) p.classList.toggle("active", k === tabName);
        });
      });
    });

    el.btnCopyLogs.addEventListener("click", () => {
      navigator.clipboard?.writeText(el.compilerLogOutput.textContent || "");
    });

    el.manimVideo.addEventListener("timeupdate", handleVideoTimeUpdate);
    el.manimVideo.addEventListener("seeking", handleVideoTimeUpdate);

    // Creator & Library Events
    el.btnOpenCreatorFromCta.addEventListener("click", () => {
      switchView("creator");
    });

    el.promptChips.forEach((chip) => {
      chip.addEventListener("click", () => {
        el.creatorPromptInput.value = chip.getAttribute("data-prompt") || "";
        handleCreatorGenerate();
      });
    });

    el.btnGenerateFromPrompt.addEventListener("click", handleCreatorGenerate);

    el.btnApproveAndOpenPlayground.addEventListener("click", async () => {
      if (!state.generatedCreatorItem) return;
      el.codeEditor.value = state.generatedCreatorItem.code;
      state.lastCodeValue = el.codeEditor.value;
      el.formulaBadge.textContent = state.generatedCreatorItem.formula || "";
      saveWorkspaceToStorage();
      switchView("playground");
      await runFullCompileAndRender();
    });

    el.librarySubjectFilter?.addEventListener("change", renderLibraryCatalog);
    el.libraryAudienceFilter?.addEventListener("change", renderLibraryCatalog);

    // Initial Data Fetch & Workspace Restore
    try {
      const [healthResp, tplResp] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/templates"),
      ]);
      const health = await healthResp.json();
      const tplData = await tplResp.json();

      if (health.ok) {
        el.engineStatusText.textContent = `${health.manim_version || "Manim CE"} · 1080p`;
      }

      state.templates = tplData.templates || [];
      el.templateSelect.innerHTML = state.templates
        .map(
          (tpl) =>
            `<option value="${escapeHtml(tpl.id)}">[${escapeHtml(tpl.category)}] ${escapeHtml(tpl.title)}</option>`
        )
        .join("");

      const savedWorkspace = loadWorkspaceFromStorage();
      const initialTpl = state.templates[0];

      if (savedWorkspace && typeof savedWorkspace.code === "string" && savedWorkspace.code.trim().length > 0) {
        state.quality = savedWorkspace.quality || "low";
        el.qualityBtns.forEach((b) =>
          b.classList.toggle("active", b.getAttribute("data-quality") === state.quality)
        );
        if (savedWorkspace.currentTemplateId && state.templates.some((t) => t.id === savedWorkspace.currentTemplateId)) {
          state.currentTemplateId = savedWorkspace.currentTemplateId;
          el.templateSelect.value = savedWorkspace.currentTemplateId;
        } else if (initialTpl) {
          el.templateSelect.value = initialTpl.id;
        }
        state.selectedScene = savedWorkspace.selectedScene || "";
        el.codeEditor.value = savedWorkspace.code;
        state.lastCodeValue = savedWorkspace.code;
        if (savedWorkspace.formulaBadge) {
          el.formulaBadge.textContent = savedWorkspace.formulaBadge;
        } else if (initialTpl) {
          el.formulaBadge.textContent = initialTpl.formula || initialTpl.category;
        }
        if (typeof savedWorkspace.cursorStart === "number") {
          try {
            el.codeEditor.setSelectionRange(
              savedWorkspace.cursorStart,
              savedWorkspace.cursorEnd ?? savedWorkspace.cursorStart
            );
          } catch {}
        }
        if (el.autosaveStatusText) {
          el.autosaveStatusText.textContent =
            state.locale === "en" ? "Restored from last session" : "Đã khôi phục mã trước khi đóng Tab";
        }
      } else if (initialTpl) {
        el.templateSelect.value = initialTpl.id;
        el.codeEditor.value = initialTpl.code;
        state.lastCodeValue = initialTpl.code;
        el.formulaBadge.textContent = initialTpl.formula || initialTpl.category;
        saveWorkspaceToStorage();
      }

      applyLocale();
      renderLineGutter();
      updateCursorStatus();
      renderLibraryCatalog();

      if (
        savedWorkspace &&
        savedWorkspace.lastRenderedResult &&
        savedWorkspace.lastRenderedResult.ok &&
        savedWorkspace.lastRenderedResult.video_url
      ) {
        state.lastRenderedCode = savedWorkspace.lastRenderedCode || savedWorkspace.code;
        state.lastRenderedScene = savedWorkspace.lastRenderedScene || "";
        state.lastRenderedQuality = savedWorkspace.lastRenderedQuality || state.quality;
        state.lastRenderedResult = savedWorkspace.lastRenderedResult;

        const restoredData = savedWorkspace.lastRenderedResult;
        applyCompilerResponse(restoredData, true);
        el.videoEmptyState.classList.add("hidden");
        el.videoErrorOverlay.classList.add("hidden");
        el.videoRenderingOverlay.classList.add("hidden");
        el.manimVideo.src = restoredData.video_url;
        el.manimVideo.load();
        const fpsLabel = state.quality === "high" ? "60fps" : "30fps";
        el.renderStatusBadge.textContent = `1080p Full HD · ${fpsLabel} · Đã khôi phục`;
        el.btnDownloadMp4.href = restoredData.video_url;
        el.btnDownloadMp4.download = `${restoredData.scene_name || "manim"}_1080p.mp4`;
        el.btnDownloadMp4.classList.remove("disabled-link");
        el.btnCapturePng.disabled = false;

        Promise.all([refreshJobsHistory(), refreshSavedAnimations()]);
        if (normalizeCodeClient(savedWorkspace.code) !== normalizeCodeClient(state.lastRenderedCode)) {
          await runAstCheck();
        }
      } else if (
        savedWorkspace &&
        initialTpl &&
        normalizeCodeClient(savedWorkspace.code) !== normalizeCodeClient(initialTpl.code)
      ) {
        // User had unrendered custom draft before closing tab: check AST without forcing an unrequested full video render
        Promise.all([refreshJobsHistory(), refreshSavedAnimations()]);
        await runAstCheck();
      } else {
        await runFullCompileAndRender();
      }
    } catch (err) {
      console.error("Initialization error:", err);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
