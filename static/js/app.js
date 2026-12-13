/**
 * Aarogya Scan — Frontend Controller
 * Connects upload/camera capture, OpenCV preview, editable verification table,
 * medicine reference modal, and prescription history to Flask REST APIs.
 */

(() => {
  "use strict";

  const state = {
    currentUser: null,
    resetToken: "",
    selectedFile: null,
    prescriptionId: null,
    extractionMethod: "",
    medicines: [],
    previewMode: "side-by-side",
    activeView: "scan",
    isScanning: false,
    isSaving: false,
  };

  // DOM References
  const el = {
    authView: document.getElementById("authView"),
    appWorkspace: document.getElementById("appWorkspace"),
    navTabs: document.getElementById("navTabs"),
    userMenuBadge: document.getElementById("userMenuBadge"),
    userDisplayName: document.getElementById("userDisplayName"),
    logoutBtn: document.getElementById("logoutBtn"),
    openAuthBtn: document.getElementById("openAuthBtn"),

    authTabLogin: document.getElementById("authTabLogin"),
    authTabRegister: document.getElementById("authTabRegister"),
    authTabsWrap: document.getElementById("authTabsWrap"),
    authErrorBox: document.getElementById("authErrorBox"),
    loginForm: document.getElementById("loginForm"),
    loginEmail: document.getElementById("loginEmail"),
    loginPassword: document.getElementById("loginPassword"),
    loginSubmitBtn: document.getElementById("loginSubmitBtn"),
    forgotPasswordBtn: document.getElementById("forgotPasswordBtn"),
    registerForm: document.getElementById("registerForm"),
    registerName: document.getElementById("registerName"),
    registerEmail: document.getElementById("registerEmail"),
    registerPassword: document.getElementById("registerPassword"),
    registerSubmitBtn: document.getElementById("registerSubmitBtn"),
    forgotPasswordForm: document.getElementById("forgotPasswordForm"),
    forgotEmail: document.getElementById("forgotEmail"),
    forgotResultBox: document.getElementById("forgotResultBox"),
    forgotSubmitBtn: document.getElementById("forgotSubmitBtn"),
    backToLoginBtn: document.getElementById("backToLoginBtn"),
    resetPasswordForm: document.getElementById("resetPasswordForm"),
    resetNewPassword: document.getElementById("resetNewPassword"),
    resetConfirmPassword: document.getElementById("resetConfirmPassword"),
    resetSubmitBtn: document.getElementById("resetSubmitBtn"),
    resetBackToLoginBtn: document.getElementById("resetBackToLoginBtn"),

    tabNewScan: document.getElementById("tabNewScan"),
    tabHistory: document.getElementById("tabHistory"),
    scanView: document.getElementById("scanView"),
    historyView: document.getElementById("historyView"),
    openCatalogBtn: document.getElementById("openCatalogBtn"),
    modeIndicator: document.getElementById("modeIndicator"),
    modeDot: document.getElementById("modeDot"),
    modeLabel: document.getElementById("modeLabel"),

    dropZone: document.getElementById("dropZone"),
    fileInput: document.getElementById("fileInput"),
    cameraInput: document.getElementById("cameraInput"),
    browseBtn: document.getElementById("browseBtn"),
    cameraBtn: document.getElementById("cameraBtn"),
    dropEmptyState: document.getElementById("dropEmptyState"),
    dropPreviewState: document.getElementById("dropPreviewState"),
    selectedImagePreview: document.getElementById("selectedImagePreview"),
    selectedFileName: document.getElementById("selectedFileName"),
    clearFileBtn: document.getElementById("clearFileBtn"),
    scanBeamOverlay: document.getElementById("scanBeamOverlay"),
    scanBtn: document.getElementById("scanBtn"),
    scanBtnText: document.getElementById("scanBtnText"),

    quickSearchInput: document.getElementById("quickSearchInput"),
    quickSearchBtn: document.getElementById("quickSearchBtn"),

    resultsWorkspace: document.getElementById("resultsWorkspace"),
    preprocessingMeta: document.getElementById("preprocessingMeta"),
    imageCompareGrid: document.getElementById("imageCompareGrid"),
    originalPreviewCard: document.getElementById("originalPreviewCard"),
    processedPreviewCard: document.getElementById("processedPreviewCard"),
    originalResultImg: document.getElementById("originalResultImg"),
    processedResultImg: document.getElementById("processedResultImg"),
    originalImageLink: document.getElementById("originalImageLink"),
    processedImageLink: document.getElementById("processedImageLink"),
    rawOcrTextPre: document.getElementById("rawOcrTextPre"),
    tesseractStatusTag: document.getElementById("tesseractStatusTag"),
    fallbackNotice: document.getElementById("fallbackNotice"),

    rxIdBadge: document.getElementById("rxIdBadge"),
    engineBadge: document.getElementById("engineBadge"),
    verifiedStatusBadge: document.getElementById("verifiedStatusBadge"),
    patientNameInput: document.getElementById("patientNameInput"),
    doctorNameInput: document.getElementById("doctorNameInput"),
    medicinesTableBody: document.getElementById("medicinesTableBody"),
    addRowBtn: document.getElementById("addRowBtn"),
    printBtn: document.getElementById("printBtn"),
    printTimestamp: document.getElementById("printTimestamp"),
    disclaimerCheck: document.getElementById("disclaimerCheck"),
    verifySaveBtn: document.getElementById("verifySaveBtn"),

    refreshHistoryBtn: document.getElementById("refreshHistoryBtn"),
    historyEmptyState: document.getElementById("historyEmptyState"),
    historyTableWrap: document.getElementById("historyTableWrap"),
    historyTableBody: document.getElementById("historyTableBody"),

    medicineInfoModal: document.getElementById("medicineInfoModal"),
    closeModalBtn: document.getElementById("closeModalBtn"),
    modalSearchInput: document.getElementById("modalSearchInput"),
    modalSearchBtn: document.getElementById("modalSearchBtn"),
    modalBody: document.getElementById("modalBody"),

    toastContainer: document.getElementById("toastContainer"),
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, type = "info") {
    const styles = {
      success: "bg-emerald-950 text-emerald-50 border-emeraldBrand",
      warning: "bg-amber-950 text-amber-50 border-amber-400",
      error: "bg-rose-950 text-rose-50 border-rose-400",
      info: "bg-navy text-white border-cyanBrand",
    };

    const toast = document.createElement("div");
    toast.className = `pointer-events-auto rounded-xl border-l-4 px-4 py-3 text-xs sm:text-sm shadow-lg transition-opacity duration-300 ${styles[type] || styles.info}`;
    toast.textContent = message;
    el.toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.classList.add("opacity-0");
      setTimeout(() => toast.remove(), 300);
    }, 4200);
  }

  async function apiFetch(url, options = {}) {
    const response = await fetch(url, {
      credentials: "same-origin",
      ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.success === false) {
      if (response.status === 401 && !url.startsWith("/api/auth/")) {
        applyAuthUI(null);
      }
      const msg = data?.error?.message || `Request failed (${response.status})`;
      throw new Error(msg);
    }
    return data;
  }

  // ---------------- Authentication & Session ----------------
  function showAuthError(message) {
    if (!message) {
      el.authErrorBox.classList.add("hidden");
      el.authErrorBox.textContent = "";
      return;
    }
    el.authErrorBox.textContent = message;
    el.authErrorBox.classList.remove("hidden");
  }

  function switchAuthMode(mode) {
    showAuthError("");
    el.loginForm.classList.add("hidden");
    el.registerForm.classList.add("hidden");
    el.forgotPasswordForm.classList.add("hidden");
    el.resetPasswordForm.classList.add("hidden");

    if (mode === "login") {
      el.authTabsWrap.classList.remove("hidden");
      el.loginForm.classList.remove("hidden");
      el.authTabLogin.className = "py-2 rounded-lg text-xs sm:text-sm font-semibold bg-navy text-white shadow-xs transition";
      el.authTabRegister.className = "py-2 rounded-lg text-xs sm:text-sm font-semibold text-slate-600 hover:text-navy transition";
    } else if (mode === "register") {
      el.authTabsWrap.classList.remove("hidden");
      el.registerForm.classList.remove("hidden");
      el.authTabRegister.className = "py-2 rounded-lg text-xs sm:text-sm font-semibold bg-navy text-white shadow-xs transition";
      el.authTabLogin.className = "py-2 rounded-lg text-xs sm:text-sm font-semibold text-slate-600 hover:text-navy transition";
    } else if (mode === "forgot") {
      el.authTabsWrap.classList.add("hidden");
      el.forgotPasswordForm.classList.remove("hidden");
    } else if (mode === "reset") {
      el.authTabsWrap.classList.add("hidden");
      el.resetPasswordForm.classList.remove("hidden");
    }
  }

  function applyAuthUI(user) {
    state.currentUser = user || null;
    if (user) {
      el.authView.classList.add("hidden");
      el.appWorkspace.classList.remove("hidden");
      el.navTabs.classList.remove("hidden");
      el.userMenuBadge.classList.remove("hidden");
      el.userMenuBadge.classList.add("flex");
      el.openAuthBtn.classList.add("hidden");
      el.userDisplayName.textContent = user.full_name || user.email;
      switchView("scan");
    } else {
      el.authView.classList.remove("hidden");
      el.appWorkspace.classList.add("hidden");
      el.navTabs.classList.add("hidden");
      el.userMenuBadge.classList.add("hidden");
      el.userMenuBadge.classList.remove("flex");
      el.openAuthBtn.classList.remove("hidden");
      el.userDisplayName.textContent = "";

      // Clear user-scoped scan and history state on logout
      state.prescriptionId = null;
      state.medicines = [];
      el.resultsWorkspace.classList.add("hidden");
      el.historyTableBody.innerHTML = "";
      clearSelectedFile();
    }
  }

  async function checkAuthSession() {
    const initialToken = (el.authView.dataset.resetToken || "").trim();
    if (initialToken) {
      applyAuthUI(null);
      if (el.authView.dataset.resetValid === "true") {
        state.resetToken = initialToken;
        switchAuthMode("reset");
      } else {
        switchAuthMode("forgot");
        showAuthError(el.authView.dataset.resetError || "Invalid or expired password reset link.");
      }
      return;
    }

    try {
      const res = await apiFetch("/api/auth/me");
      applyAuthUI(res.authenticated ? res.user : null);
    } catch {
      applyAuthUI(null);
    }
  }

  async function handleForgotSubmit(evt) {
    evt.preventDefault();
    showAuthError("");
    el.forgotResultBox.classList.add("hidden");
    el.forgotResultBox.innerHTML = "";
    el.forgotSubmitBtn.disabled = true;

    try {
      const res = await apiFetch("/api/auth/forgot-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: el.forgotEmail.value.trim() }),
      });

      let html = `<p>${escapeHtml(res.message)}</p>`;
      if (res.reset_url) {
        html += `
          <div class="pt-1 border-t border-teal-200/70">
            <p class="font-semibold mb-1">Local/Demo Reset Link (SMTP not configured):</p>
            <a href="${escapeHtml(res.reset_url)}" class="font-semibold text-[#0F766E] underline break-all">
              ${escapeHtml(res.reset_url)}
            </a>
          </div>
        `;
      }
      el.forgotResultBox.innerHTML = html;
      el.forgotResultBox.classList.remove("hidden");
    } catch (err) {
      showAuthError(err.message || "Unable to process password reset request.");
    } finally {
      el.forgotSubmitBtn.disabled = false;
    }
  }

  async function handleResetSubmit(evt) {
    evt.preventDefault();
    showAuthError("");

    const newPassword = el.resetNewPassword.value;
    const confirmPassword = el.resetConfirmPassword.value;
    if (newPassword.length < 6) {
      showAuthError("New password must be at least 6 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      showAuthError("Passwords do not match. Please re-enter them.");
      return;
    }

    el.resetSubmitBtn.disabled = true;
    try {
      const res = await apiFetch("/api/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token: state.resetToken,
          new_password: newPassword,
        }),
      });
      state.resetToken = "";
      el.resetNewPassword.value = "";
      el.resetConfirmPassword.value = "";
      if (window.location.pathname.startsWith("/reset-password/")) {
        window.history.replaceState({}, "", "/");
      }
      switchAuthMode("login");
      showToast(res.message || "Password updated. You can now sign in.", "success");
    } catch (err) {
      showAuthError(err.message || "Unable to reset password.");
    } finally {
      el.resetSubmitBtn.disabled = false;
    }
  }

  async function handleLoginSubmit(evt) {
    evt.preventDefault();
    showAuthError("");
    el.loginSubmitBtn.disabled = true;

    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: el.loginEmail.value.trim(),
          password: el.loginPassword.value,
        }),
      });
      el.loginPassword.value = "";
      applyAuthUI(res.user);
      showToast(`Welcome back, ${res.user.full_name}!`, "success");
    } catch (err) {
      showAuthError(err.message || "Unable to sign in.");
    } finally {
      el.loginSubmitBtn.disabled = false;
    }
  }

  async function handleRegisterSubmit(evt) {
    evt.preventDefault();
    showAuthError("");
    el.registerSubmitBtn.disabled = true;

    try {
      const res = await apiFetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: el.registerName.value.trim(),
          email: el.registerEmail.value.trim(),
          password: el.registerPassword.value,
        }),
      });
      el.registerPassword.value = "";
      applyAuthUI(res.user);
      showToast(`Account created for ${res.user.full_name}.`, "success");
    } catch (err) {
      showAuthError(err.message || "Unable to create account.");
    } finally {
      el.registerSubmitBtn.disabled = false;
    }
  }

  async function handleLogout() {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      // Clear local UI state regardless of network response
    }
    applyAuthUI(null);
    switchAuthMode("login");
    showToast("Signed out safely.", "info");
  }

  // ---------------- Health & Mode Indicator ----------------
  async function loadHealthStatus() {
    try {
      const health = await apiFetch("/api/health");
      if (health.gemini_configured) {
        setNavbarMode("ai", "AI + OCR");
      } else {
        setNavbarMode("offline", "Offline OCR Fallback");
      }
    } catch {
      setNavbarMode("offline", "Backend Offline");
    }
  }

  function setNavbarMode(mode, label) {
    el.modeLabel.textContent = label;
    if (mode === "ai") {
      el.modeDot.className = "w-2 h-2 rounded-full bg-emeraldBrand";
      el.modeIndicator.className =
        "inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full text-xs font-semibold bg-emerald-500/15 border border-emeraldBrand/40 text-emerald-200";
    } else {
      el.modeDot.className = "w-2 h-2 rounded-full bg-amber-400";
      el.modeIndicator.className =
        "inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full text-xs font-semibold bg-amber-500/15 border border-amber-400/40 text-amber-200";
    }
  }

  // ---------------- View Switching ----------------
  function switchView(view) {
    state.activeView = view;
    if (view === "scan") {
      el.scanView.classList.remove("hidden");
      el.historyView.classList.add("hidden");
      el.tabNewScan.className =
        "px-3 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition bg-cyanBrand text-navy shadow-sm";
      el.tabHistory.className =
        "px-3 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-semibold text-slate-200 hover:text-white transition";
    } else {
      el.scanView.classList.add("hidden");
      el.historyView.classList.remove("hidden");
      el.tabHistory.className =
        "px-3 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition bg-cyanBrand text-navy shadow-sm";
      el.tabNewScan.className =
        "px-3 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-semibold text-slate-200 hover:text-white transition";
      loadHistory();
    }
  }

  // ---------------- File Upload & Drag-and-Drop ----------------
  function handleFileSelected(file) {
    if (!file) return;
    const validTypes = ["image/png", "image/jpeg", "image/webp", "image/bmp"];
    const validExt = /\.(png|jpe?g|webp|bmp)$/i.test(file.name);
    if (!validTypes.includes(file.type) && !validExt) {
      showToast("Unsupported file type. Please choose PNG, JPG, WEBP, or BMP.", "error");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      showToast("Image exceeds the 10 MB upload limit.", "error");
      return;
    }

    state.selectedFile = file;
    const reader = new FileReader();
    reader.onload = (evt) => {
      el.selectedImagePreview.src = evt.target.result;
      el.dropEmptyState.classList.add("hidden");
      el.dropPreviewState.classList.remove("hidden");
      const sizeKb = Math.max(1, Math.round(file.size / 1024));
      el.selectedFileName.textContent = `${file.name} (${sizeKb} KB)`;
      el.scanBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  }

  function clearSelectedFile() {
    state.selectedFile = null;
    el.fileInput.value = "";
    el.cameraInput.value = "";
    el.selectedImagePreview.src = "";
    el.dropPreviewState.classList.add("hidden");
    el.dropEmptyState.classList.remove("hidden");
    el.scanBtn.disabled = true;
  }

  // ---------------- Scan Pipeline ----------------
  async function runScan() {
    if (!state.selectedFile || state.isScanning) return;

    state.isScanning = true;
    el.scanBtn.disabled = true;
    el.scanBtnText.textContent = "Scanning...";
    el.scanBeamOverlay.classList.remove("hidden");

    try {
      const formData = new FormData();
      formData.append("image", state.selectedFile);

      const data = await apiFetch("/api/scan", {
        method: "POST",
        body: formData,
      });

      populateScanWorkspace({
        prescriptionId: data.prescription_id,
        patientName: data.patient_name,
        doctorName: data.doctor_name,
        originalImageUrl: data.original_image_url,
        processedImageUrl: data.processed_image_url,
        rawOcrText: data.raw_ocr_text,
        extractionMethod: data.extraction_method,
        fallbackReason: data.fallback_reason,
        tesseractAvailable: data.tesseract_available,
        tesseractError: data.tesseract_error,
        preprocessing: data.preprocessing,
        medicines: data.medicines || [],
        isVerifiedRecord: false,
      });

      showToast("Prescription scanned. Review highlighted fields before saving.", "success");
    } catch (err) {
      showToast(err.message || "Failed to scan prescription.", "error");
    } finally {
      state.isScanning = false;
      el.scanBtn.disabled = !state.selectedFile;
      el.scanBtnText.textContent = "Scan Prescription";
      el.scanBeamOverlay.classList.add("hidden");
    }
  }

  function populateScanWorkspace(payload) {
    state.prescriptionId = payload.prescriptionId;
    state.extractionMethod = payload.extractionMethod || "";
    state.medicines = (payload.medicines || []).map((m) => ({ ...m }));

    el.resultsWorkspace.classList.remove("hidden");

    // Images
    el.originalResultImg.src = payload.originalImageUrl || "";
    el.processedResultImg.src = payload.processedImageUrl || "";
    el.originalImageLink.href = payload.originalImageUrl || "#";
    el.processedImageLink.href = payload.processedImageUrl || "#";
    setPreviewMode(state.previewMode);

    // Preprocessing metadata chips
    const metaChips = [];
    if (payload.preprocessing) {
      const p = payload.preprocessing;
      if (p.processed_dimensions) {
        metaChips.push(`Size: ${p.processed_dimensions[0]}×${p.processed_dimensions[1]}px`);
      }
      if (typeof p.skew_angle_deg === "number") {
        metaChips.push(`Deskew: ${p.skew_angle_deg}°`);
      }
      if (Array.isArray(p.steps_applied) && p.steps_applied.length) {
        metaChips.push(`Steps: ${p.steps_applied.join(", ")}`);
      }
    }
    el.preprocessingMeta.innerHTML = metaChips
      .map((chip) => `<span class="px-2 py-0.5 rounded bg-slate-100 border border-slate-200">${escapeHtml(chip)}</span>`)
      .join("");

    // Raw OCR drawer
    el.rawOcrTextPre.textContent =
      payload.rawOcrText && payload.rawOcrText.trim()
        ? payload.rawOcrText
        : "(No raw OCR text captured.)";

    if (payload.tesseractAvailable === false) {
      el.tesseractStatusTag.textContent = "Tesseract binary not detected";
      el.tesseractStatusTag.className = "text-xs font-medium text-amber-700";
    } else if (payload.tesseractAvailable === true) {
      el.tesseractStatusTag.textContent = "Tesseract OCR active";
      el.tesseractStatusTag.className = "text-xs font-medium text-emerald-700";
    } else {
      el.tesseractStatusTag.textContent = "Stored OCR output";
      el.tesseractStatusTag.className = "text-xs font-medium text-slate-500";
    }

    if (payload.fallbackReason) {
      el.fallbackNotice.textContent = `Offline OCR Fallback active (${payload.fallbackReason}). Please carefully verify extracted rows.`;
      el.fallbackNotice.classList.remove("hidden");
    } else {
      el.fallbackNotice.classList.add("hidden");
    }

    // Header badges
    el.rxIdBadge.textContent = `Rx #${payload.prescriptionId}`;
    const isGemini = String(payload.extractionMethod || "").startsWith("gemini");
    if (isGemini) {
      setNavbarMode("ai", "AI + OCR");
      el.engineBadge.textContent = `AI + OCR (${payload.extractionMethod.replace("gemini:", "")})`;
      el.engineBadge.className = "px-2.5 py-0.5 rounded-full text-xs font-semibold bg-cyan-50 text-cyan-800 border border-cyan-200";
    } else {
      setNavbarMode("offline", "Offline OCR Fallback");
      el.engineBadge.textContent = "Offline OCR Fallback";
      el.engineBadge.className = "px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200";
    }

    updateVerifiedBadge(Boolean(payload.isVerifiedRecord));

    el.patientNameInput.value = payload.patientName || "";
    el.doctorNameInput.value = payload.doctorName || "";
    el.disclaimerCheck.checked = Boolean(payload.isVerifiedRecord);

    renderMedicinesTable();
    el.resultsWorkspace.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function updateVerifiedBadge(isVerified) {
    if (isVerified) {
      el.verifiedStatusBadge.textContent = "Verified & Saved";
      el.verifiedStatusBadge.className =
        "px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900 border border-emeraldBrand";
    } else {
      el.verifiedStatusBadge.textContent = "Draft — Needs Verification";
      el.verifiedStatusBadge.className =
        "px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 border border-amber-300";
    }
  }

  function setPreviewMode(mode) {
    state.previewMode = mode;
    document.querySelectorAll(".preview-toggle-btn").forEach((btn) => {
      const active = btn.dataset.previewMode === mode;
      btn.className = active
        ? "preview-toggle-btn px-3 py-1.5 rounded-lg text-xs font-semibold bg-navy text-white transition"
        : "preview-toggle-btn px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-navy transition";
    });

    if (mode === "side-by-side") {
      el.imageCompareGrid.className = "grid grid-cols-1 md:grid-cols-2 gap-4";
      el.originalPreviewCard.classList.remove("hidden");
      el.processedPreviewCard.classList.remove("hidden");
    } else if (mode === "original") {
      el.imageCompareGrid.className = "grid grid-cols-1 gap-4";
      el.originalPreviewCard.classList.remove("hidden");
      el.processedPreviewCard.classList.add("hidden");
    } else {
      el.imageCompareGrid.className = "grid grid-cols-1 gap-4";
      el.originalPreviewCard.classList.add("hidden");
      el.processedPreviewCard.classList.remove("hidden");
    }
  }

  // ---------------- Editable Verification Table ----------------
  function renderMedicinesTable() {
    if (!state.medicines.length) {
      el.medicinesTableBody.innerHTML = `
        <tr>
          <td colspan="8" class="px-4 py-8 text-center text-slate-500 text-sm">
            No medicines were auto-detected. Click <strong>+ Add Medicine Row</strong> to enter them manually.
          </td>
        </tr>
      `;
      return;
    }

    el.medicinesTableBody.innerHTML = state.medicines
      .map((med, idx) => {
        const confidence = Number.isFinite(Number(med.confidence)) ? Number(med.confidence) : 70;
        const flagged = !med.is_verified && (confidence < 80 || Boolean(med.needs_review));
        const isCritical = flagged && confidence < 60;

        let rowClass = "hover:bg-slate-50/70 transition";
        if (isCritical) {
          rowClass = "bg-rose-50/75 border-l-4 border-l-rose-500 hover:bg-rose-50 transition";
        } else if (flagged) {
          rowClass = "bg-amber-50/75 border-l-4 border-l-amber-500 hover:bg-amber-50 transition";
        } else if (med.is_verified) {
          rowClass = "bg-emerald-50/35 border-l-4 border-l-emeraldBrand hover:bg-emerald-50/50 transition";
        }

        let confBadge = "";
        if (med.is_verified) {
          confBadge = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900 border border-emeraldBrand/60">Verified (${confidence}%)</span>`;
        } else if (isCritical) {
          confBadge = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-800 border border-rose-300">Review (${confidence}%)</span>`;
        } else if (flagged) {
          confBadge = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300">Check (${confidence}%)</span>`;
        } else {
          confBadge = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">High (${confidence}%)</span>`;
        }

        const hasMatch = Boolean(med.medicine_info);
        const infoBtnClass = hasMatch
          ? "px-2.5 py-1 rounded-lg text-xs font-semibold bg-cyan-50 text-cyan-800 border border-cyan-200 hover:bg-cyan-100 transition"
          : "px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200 hover:bg-slate-200 transition";

        return `
          <tr class="${rowClass}" data-row-index="${idx}">
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="medicine_name"
                value="${escapeHtml(med.medicine_name)}"
                placeholder="Medicine name"
                class="table-input w-full px-2.5 py-1.5 text-xs sm:text-sm font-medium rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
              ${
                hasMatch
                  ? `<div class="mt-1 text-[11px] text-cyan-800 truncate max-w-[180px]" title="${escapeHtml(med.medicine_info.generic_name)}">Matched: ${escapeHtml(med.medicine_info.generic_name)}</div>`
                  : ""
              }
            </td>
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="strength"
                value="${escapeHtml(med.strength)}"
                placeholder="e.g. 650 mg"
                class="table-input w-full px-2 py-1.5 text-xs sm:text-sm rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
            </td>
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="dosage"
                value="${escapeHtml(med.dosage)}"
                placeholder="1 tablet"
                class="table-input w-full px-2 py-1.5 text-xs sm:text-sm rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
            </td>
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="frequency"
                value="${escapeHtml(med.frequency)}"
                placeholder="Twice daily (BD)"
                class="table-input w-full px-2 py-1.5 text-xs sm:text-sm rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
            </td>
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="duration"
                value="${escapeHtml(med.duration)}"
                placeholder="5 days"
                class="table-input w-full px-2 py-1.5 text-xs sm:text-sm rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
            </td>
            <td class="px-2.5 py-2 align-top">
              <input
                type="text"
                data-field="instructions"
                value="${escapeHtml(med.instructions)}"
                placeholder="After food"
                class="table-input w-full px-2 py-1.5 text-xs sm:text-sm rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-cyanBrand"
              />
            </td>
            <td class="px-2.5 py-2.5 align-top whitespace-nowrap">
              ${confBadge}
            </td>
            <td class="no-print px-2.5 py-2 align-top text-right whitespace-nowrap">
              <div class="inline-flex items-center gap-1.5">
                <button type="button" data-action="info" class="${infoBtnClass}" title="View Medicine Info">
                  Info
                </button>
                <button
                  type="button"
                  data-action="delete"
                  class="p-1.5 rounded-lg text-rose-600 hover:bg-rose-100 transition"
                  title="Remove medicine row"
                  aria-label="Remove row"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                  </svg>
                </button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  function addMedicineRow() {
    state.medicines.push({
      medicine_name: "",
      strength: "",
      dosage: "1 tablet",
      frequency: "",
      duration: "",
      instructions: "",
      confidence: 100,
      needs_review: false,
      is_verified: false,
      medicine_info: null,
    });
    renderMedicinesTable();
    const lastRowInput = el.medicinesTableBody.querySelector(
      `tr[data-row-index="${state.medicines.length - 1}"] input[data-field="medicine_name"]`
    );
    if (lastRowInput) lastRowInput.focus();
  }

  async function verifyAndSavePrescription() {
    if (!state.prescriptionId || state.isSaving) return;

    if (!el.disclaimerCheck.checked) {
      showToast("Please confirm you verified the medicines against the physical prescription.", "warning");
      el.disclaimerCheck.focus();
      return;
    }

    const cleaned = state.medicines
      .map((m) => ({
        medicine_name: String(m.medicine_name || "").trim(),
        strength: String(m.strength || "").trim(),
        dosage: String(m.dosage || "").trim(),
        frequency: String(m.frequency || "").trim(),
        duration: String(m.duration || "").trim(),
        instructions: String(m.instructions || "").trim(),
        confidence: Number.isFinite(Number(m.confidence)) ? Number(m.confidence) : 100,
      }))
      .filter((m) => m.medicine_name.length > 0);

    if (!cleaned.length) {
      showToast("Please keep at least one valid medicine row before saving.", "error");
      return;
    }

    state.isSaving = true;
    el.verifySaveBtn.disabled = true;

    try {
      const res = await apiFetch(`/api/prescriptions/${state.prescriptionId}/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          patient_name: el.patientNameInput.value.trim(),
          doctor_name: el.doctorNameInput.value.trim(),
          medicines: cleaned,
        }),
      });

      state.medicines = (res.medicines || []).map((m) => ({ ...m }));
      updateVerifiedBadge(true);
      renderMedicinesTable();
      showToast(`Prescription #${state.prescriptionId} verified and saved to database.`, "success");
    } catch (err) {
      showToast(err.message || "Failed to save verified prescription.", "error");
    } finally {
      state.isSaving = false;
      el.verifySaveBtn.disabled = false;
    }
  }

  // ---------------- Medicine Information Modal ----------------
  function openMedicineModal({ matchedInfo = null, initialQuery = "" } = {}) {
    el.medicineInfoModal.classList.remove("hidden");
    el.modalSearchInput.value = initialQuery;

    if (matchedInfo) {
      renderModalContent([matchedInfo], matchedInfo);
    } else {
      searchCatalogInModal(initialQuery);
    }
  }

  function closeMedicineModal() {
    el.medicineInfoModal.classList.add("hidden");
  }

  async function searchCatalogInModal(query) {
    el.modalBody.innerHTML = `<p class="text-slate-500 text-xs">Searching local medicine catalog...</p>`;
    try {
      const data = await apiFetch(`/api/medicines/search?q=${encodeURIComponent(query || "")}`);
      renderModalContent(data.medicines || [], null);
    } catch (err) {
      el.modalBody.innerHTML = `<p class="text-rose-600 text-xs">${escapeHtml(err.message)}</p>`;
    }
  }

  function renderModalContent(items, highlightedMatch) {
    if (!items.length) {
      el.modalBody.innerHTML = `
        <div class="text-center py-8 text-slate-500">
          <p class="font-medium text-navy">No matching medicine found in the local 40-medicine catalog.</p>
          <p class="text-xs mt-1">Try searching by generic salt name (e.g., Paracetamol, Pantoprazole, Cefixime).</p>
        </div>
      `;
      return;
    }

    el.modalBody.innerHTML = items
      .map((item) => {
        const isMatched = highlightedMatch && highlightedMatch.id === item.id;
        return `
          <div class="rounded-xl border ${isMatched ? "border-cyanBrand bg-cyan-50/40" : "border-slate-200 bg-white"} p-4 space-y-2.5">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h4 class="text-base font-bold text-navy">${escapeHtml(item.generic_name)}</h4>
                <p class="text-xs font-medium text-cyan-800">${escapeHtml(item.category)}</p>
              </div>
              ${
                item.match_score
                  ? `<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-900">Match ${escapeHtml(item.match_score)}%</span>`
                  : ""
              }
            </div>
            <div class="text-xs text-slate-700">
              <strong class="text-navy">Common Indian Brands:</strong> ${escapeHtml(item.common_brands)}
            </div>
            <div class="text-xs sm:text-sm text-slate-700">
              <strong class="text-navy">Common Uses:</strong> ${escapeHtml(item.uses)}
            </div>
            <div class="text-xs sm:text-sm text-amber-950 bg-amber-50 border border-amber-200 rounded-lg p-2.5">
              <strong>General Safety Warnings:</strong> ${escapeHtml(item.general_warnings)}
            </div>
          </div>
        `;
      })
      .join("");
  }

  // ---------------- History Panel ----------------
  async function loadHistory() {
    try {
      const data = await apiFetch("/api/prescriptions");
      const rows = data.prescriptions || [];

      if (!rows.length) {
        el.historyEmptyState.classList.remove("hidden");
        el.historyTableWrap.classList.add("hidden");
        el.historyTableBody.innerHTML = "";
        return;
      }

      el.historyEmptyState.classList.add("hidden");
      el.historyTableWrap.classList.remove("hidden");

      el.historyTableBody.innerHTML = rows
        .map((rx) => {
          const isVerified = rx.medicine_count > 0 && rx.verified_count === rx.medicine_count;
          const statusBadge = isVerified
            ? `<span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900">Verified (${rx.verified_count}/${rx.medicine_count})</span>`
            : `<span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-900">Draft (${rx.needs_review_count} review)</span>`;

          const isAi = String(rx.extraction_method || "").startsWith("gemini");
          const methodBadge = isAi
            ? `<span class="px-2 py-0.5 rounded bg-cyan-50 text-cyan-800 text-xs font-semibold border border-cyan-200">AI + OCR</span>`
            : `<span class="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-semibold border border-slate-200">Offline Regex</span>`;

          return `
            <tr class="hover:bg-slate-50 transition">
              <td class="px-4 py-3 font-bold text-navy whitespace-nowrap">#${escapeHtml(rx.id)}</td>
              <td class="px-4 py-3">
                <div class="font-semibold text-navy">${escapeHtml(rx.patient_name || "Unnamed Patient")}</div>
                <div class="text-xs text-slate-500">${escapeHtml(rx.doctor_name || "Doctor not specified")}</div>
              </td>
              <td class="px-4 py-3 whitespace-nowrap">${methodBadge}</td>
              <td class="px-4 py-3 text-slate-700 font-medium whitespace-nowrap">${escapeHtml(rx.medicine_count)} items</td>
              <td class="px-4 py-3 whitespace-nowrap">${statusBadge}</td>
              <td class="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">${escapeHtml(rx.created_at)}</td>
              <td class="px-4 py-3 text-right whitespace-nowrap">
                <div class="inline-flex items-center gap-2">
                  <button
                    type="button"
                    data-history-load="${rx.id}"
                    class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-cyanBrand text-navy hover:bg-cyan-400 transition"
                  >
                    Load
                  </button>
                  <button
                    type="button"
                    data-history-delete="${rx.id}"
                    class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 transition"
                  >
                    Delete
                  </button>
                </div>
              </td>
            </tr>
          `;
        })
        .join("");
    } catch (err) {
      showToast(err.message || "Could not load prescription history.", "error");
    }
  }

  async function loadPrescriptionIntoVerifier(prescriptionId) {
    try {
      const data = await apiFetch(`/api/prescriptions/${prescriptionId}`);
      const rx = data.prescription;
      const meds = data.medicines || [];
      const allVerified = meds.length > 0 && meds.every((m) => Boolean(m.is_verified));

      switchView("scan");
      populateScanWorkspace({
        prescriptionId: rx.id,
        patientName: rx.patient_name,
        doctorName: rx.doctor_name,
        originalImageUrl: rx.original_image_url,
        processedImageUrl: rx.processed_image_url,
        rawOcrText: rx.raw_ocr_text,
        extractionMethod: rx.extraction_method,
        fallbackReason: null,
        tesseractAvailable: null,
        preprocessing: null,
        medicines: meds,
        isVerifiedRecord: allVerified,
      });

      showToast(`Loaded Prescription #${rx.id}.`, "info");
    } catch (err) {
      showToast(err.message || "Failed to load prescription.", "error");
    }
  }

  async function deleteHistoryPrescription(prescriptionId) {
    if (!window.confirm(`Delete Prescription #${prescriptionId} permanently?`)) return;

    try {
      await apiFetch(`/api/prescriptions/${prescriptionId}`, { method: "DELETE" });
      if (state.prescriptionId === prescriptionId) {
        state.prescriptionId = null;
        state.medicines = [];
        el.resultsWorkspace.classList.add("hidden");
      }
      showToast(`Prescription #${prescriptionId} deleted.`, "info");
      loadHistory();
    } catch (err) {
      showToast(err.message || "Could not delete prescription.", "error");
    }
  }

  // ---------------- Event Wiring ----------------
  function bindEvents() {
    el.authTabLogin.addEventListener("click", () => switchAuthMode("login"));
    el.authTabRegister.addEventListener("click", () => switchAuthMode("register"));
    el.forgotPasswordBtn.addEventListener("click", () => {
      el.forgotResultBox.classList.add("hidden");
      el.forgotResultBox.innerHTML = "";
      if (el.loginEmail.value.trim()) {
        el.forgotEmail.value = el.loginEmail.value.trim();
      }
      switchAuthMode("forgot");
      el.forgotEmail.focus();
    });
    el.backToLoginBtn.addEventListener("click", () => switchAuthMode("login"));
    el.resetBackToLoginBtn.addEventListener("click", () => {
      state.resetToken = "";
      if (window.location.pathname.startsWith("/reset-password/")) {
        window.history.replaceState({}, "", "/");
      }
      switchAuthMode("login");
    });
    el.loginForm.addEventListener("submit", handleLoginSubmit);
    el.registerForm.addEventListener("submit", handleRegisterSubmit);
    el.forgotPasswordForm.addEventListener("submit", handleForgotSubmit);
    el.resetPasswordForm.addEventListener("submit", handleResetSubmit);
    el.logoutBtn.addEventListener("click", handleLogout);
    el.openAuthBtn.addEventListener("click", () => {
      switchAuthMode("login");
      el.loginEmail.focus();
    });

    el.tabNewScan.addEventListener("click", () => switchView("scan"));
    el.tabHistory.addEventListener("click", () => switchView("history"));
    el.refreshHistoryBtn.addEventListener("click", loadHistory);

    el.browseBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      el.fileInput.click();
    });
    el.cameraBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      el.cameraInput.click();
    });
    el.dropZone.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      el.fileInput.click();
    });

    el.fileInput.addEventListener("change", (e) => handleFileSelected(e.target.files[0]));
    el.cameraInput.addEventListener("change", (e) => handleFileSelected(e.target.files[0]));
    el.clearFileBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      clearSelectedFile();
    });

    ["dragenter", "dragover"].forEach((evtName) => {
      el.dropZone.addEventListener(evtName, (e) => {
        e.preventDefault();
        el.dropZone.classList.add("dropzone-active");
      });
    });
    ["dragleave", "drop"].forEach((evtName) => {
      el.dropZone.addEventListener(evtName, (e) => {
        e.preventDefault();
        el.dropZone.classList.remove("dropzone-active");
      });
    });
    el.dropZone.addEventListener("drop", (e) => {
      const file = e.dataTransfer?.files?.[0];
      if (file) handleFileSelected(file);
    });

    el.scanBtn.addEventListener("click", runScan);

    // Before / After toggle
    document.querySelectorAll(".preview-toggle-btn").forEach((btn) => {
      btn.addEventListener("click", () => setPreviewMode(btn.dataset.previewMode));
    });

    // Inline table edits (preserves focus while keeping state synced)
    el.medicinesTableBody.addEventListener("input", (e) => {
      const input = e.target.closest("input[data-field]");
      const row = e.target.closest("tr[data-row-index]");
      if (!input || !row) return;
      const idx = Number(row.dataset.rowIndex);
      const field = input.dataset.field;
      if (state.medicines[idx]) {
        state.medicines[idx][field] = input.value;
      }
    });

    // Row actions (Medicine Info / Delete)
    el.medicinesTableBody.addEventListener("click", (e) => {
      const actionBtn = e.target.closest("button[data-action]");
      const row = e.target.closest("tr[data-row-index]");
      if (!actionBtn || !row) return;
      const idx = Number(row.dataset.rowIndex);
      const med = state.medicines[idx];
      if (!med) return;

      if (actionBtn.dataset.action === "delete") {
        state.medicines.splice(idx, 1);
        renderMedicinesTable();
      } else if (actionBtn.dataset.action === "info") {
        openMedicineModal({
          matchedInfo: med.medicine_info || null,
          initialQuery: med.medicine_name || "",
        });
      }
    });

    el.addRowBtn.addEventListener("click", addMedicineRow);
    el.verifySaveBtn.addEventListener("click", verifyAndSavePrescription);

    el.printBtn.addEventListener("click", () => {
      el.printTimestamp.textContent = `Printed: ${new Date().toLocaleString()}`;
      window.print();
    });

    // Quick search & catalog modal
    el.openCatalogBtn.addEventListener("click", () => openMedicineModal({ initialQuery: "" }));
    el.quickSearchBtn.addEventListener("click", () => {
      openMedicineModal({ initialQuery: el.quickSearchInput.value.trim() });
    });
    el.quickSearchInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        openMedicineModal({ initialQuery: el.quickSearchInput.value.trim() });
      }
    });

    el.closeModalBtn.addEventListener("click", closeMedicineModal);
    el.medicineInfoModal.addEventListener("click", (e) => {
      if (e.target === el.medicineInfoModal) closeMedicineModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !el.medicineInfoModal.classList.contains("hidden")) {
        closeMedicineModal();
      }
    });

    let searchTimer = null;
    el.modalSearchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        searchCatalogInModal(el.modalSearchInput.value.trim());
      }, 250);
    });
    el.modalSearchBtn.addEventListener("click", () => {
      searchCatalogInModal(el.modalSearchInput.value.trim());
    });

    // History table delegation
    el.historyTableBody.addEventListener("click", (e) => {
      const loadBtn = e.target.closest("button[data-history-load]");
      if (loadBtn) {
        loadPrescriptionIntoVerifier(Number(loadBtn.dataset.historyLoad));
        return;
      }
      const delBtn = e.target.closest("button[data-history-delete]");
      if (delBtn) {
        deleteHistoryPrescription(Number(delBtn.dataset.historyDelete));
      }
    });
  }

  // Initialize
  bindEvents();
  loadHealthStatus();
  checkAuthSession();
})();
