(() => {
  const sourceLangEl = document.getElementById("sourceLang");
  const targetLangEl = document.getElementById("targetLang");
  const providerEl = document.getElementById("providerSelect");
  const sourceTextEl = document.getElementById("sourceText");
  const charCountEl = document.getElementById("charCount");
  const outputBoxEl = document.getElementById("outputBox");
  const detectedMetaEl = document.getElementById("detectedMeta");
  const providerMetaEl = document.getElementById("providerMeta");
  const fallbackNoticeEl = document.getElementById("fallbackNotice");
  const statusBannerEl = document.getElementById("statusBanner");
  const healthBadgeEl = document.getElementById("healthBadge");
  const historyListEl = document.getElementById("historyList");

  const translateBtn = document.getElementById("translateBtn");
  const clearBtn = document.getElementById("clearBtn");
  const swapBtn = document.getElementById("swapBtn");
  const copyBtn = document.getElementById("copyBtn");
  const speakBtn = document.getElementById("speakBtn");
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");

  let languagesMap = {};
  let lastResult = null;

  function showStatus(message, type = "error") {
    statusBannerEl.textContent = message;
    statusBannerEl.className = `status-banner ${type}`;
  }

  function clearStatus() {
    statusBannerEl.textContent = "";
    statusBannerEl.className = "status-banner hidden";
  }

  function updateCharCount() {
    charCountEl.textContent = `${sourceTextEl.value.length} / 5000`;
  }

  async function loadHealthAndLanguages() {
    try {
      const [healthRes, langRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/languages"),
      ]);
      const health = await healthRes.json();
      const langData = await langRes.json();

      if (health.status === "ok") {
        const liveCount = (health.configured_live_providers || []).length;
        healthBadgeEl.textContent = liveCount > 0 ? `API Ready (${liveCount} live)` : "Offline Demo Mode";
        healthBadgeEl.className = `badge ${liveCount > 0 ? "badge-success" : "badge-warn"}`;
      }

      languagesMap = {};
      sourceLangEl.innerHTML = '<option value="auto">Auto-detect</option>';
      targetLangEl.innerHTML = "";

      for (const lang of langData.languages || []) {
        languagesMap[lang.code] = lang;
        const label = `${lang.name} (${lang.native_name})`;
        sourceLangEl.add(new Option(label, lang.code));
        targetLangEl.add(new Option(label, lang.code));
      }
      targetLangEl.value = "es";
    } catch (err) {
      healthBadgeEl.textContent = "Backend Unreachable";
      healthBadgeEl.className = "badge badge-warn";
      showStatus("Failed to load supported languages from the server.", "error");
    }
  }

  async function loadHistory() {
    try {
      const res = await fetch("/api/history");
      const data = await res.json();
      renderHistory(data.items || []);
    } catch {
      // Non-fatal
    }
  }

  function renderHistory(items) {
    if (!items.length) {
      historyListEl.className = "history-list empty-state";
      historyListEl.textContent = "No translations yet. Submit a translation above to build history.";
      return;
    }

    historyListEl.className = "history-list";
    historyListEl.innerHTML = "";

    for (const item of items) {
      const card = document.createElement("div");
      card.className = "history-item";
      card.title = "Click to load into translator";

      const meta = document.createElement("div");
      meta.className = "history-item-meta";
      const srcName = (languagesMap[item.detected_source_lang]?.name || item.detected_source_lang).toUpperCase();
      const tgtName = (languagesMap[item.target_lang]?.name || item.target_lang).toUpperCase();
      meta.innerHTML = `<span>${srcName} → ${tgtName}</span><span>${item.provider_used} (${item.latency_ms} ms)</span>`;

      const texts = document.createElement("div");
      texts.className = "history-item-texts";
      const origDiv = document.createElement("div");
      origDiv.textContent = item.original_text;
      const transDiv = document.createElement("div");
      transDiv.textContent = item.translated_text;
      texts.append(origDiv, transDiv);

      card.append(meta, texts);
      card.addEventListener("click", () => {
        sourceTextEl.value = item.original_text;
        sourceLangEl.value = item.source_lang;
        targetLangEl.value = item.target_lang;
        updateCharCount();
        renderResult(item);
      });
      historyListEl.appendChild(card);
    }
  }

  function renderResult(result) {
    lastResult = result;
    outputBoxEl.textContent = result.translated_text;
    outputBoxEl.classList.remove("empty");

    const detected = languagesMap[result.detected_source_lang]?.name || result.detected_source_lang;
    detectedMetaEl.textContent = `Detected: ${detected}`;

    const modeLabel = result.provider_mode === "live_api" ? "Live API" : "Offline Fallback";
    providerMetaEl.textContent = `Provider: ${result.provider_used} (${modeLabel}) • ${result.latency_ms} ms`;

    if (result.fallback_reason) {
      fallbackNoticeEl.textContent = `Fallback notice: ${result.fallback_reason}`;
      fallbackNoticeEl.classList.remove("hidden");
    } else {
      fallbackNoticeEl.classList.add("hidden");
    }

    copyBtn.disabled = false;
    speakBtn.disabled = false;
  }

  async function handleTranslate() {
    clearStatus();
    const text = sourceTextEl.value.trim();
    if (!text) {
      showStatus("Please enter text to translate.", "error");
      return;
    }

    translateBtn.disabled = true;
    translateBtn.textContent = "Translating...";
    outputBoxEl.textContent = "Translating...";
    outputBoxEl.classList.add("empty");

    try {
      const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          source_lang: sourceLangEl.value,
          target_lang: targetLangEl.value,
          provider: providerEl.value,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        outputBoxEl.textContent = "Translation failed.";
        showStatus(data.message || "Translation request failed.", "error");
        return;
      }

      renderResult(data);
      await loadHistory();
    } catch (err) {
      outputBoxEl.textContent = "Translation failed.";
      showStatus("Network error while contacting the translation service.", "error");
    } finally {
      translateBtn.disabled = false;
      translateBtn.textContent = "Translate";
    }
  }

  function handleSwap() {
    if (sourceLangEl.value === "auto") {
      if (lastResult && lastResult.detected_source_lang) {
        sourceLangEl.value = lastResult.detected_source_lang;
      } else {
        showStatus("Select a specific source language or translate once before swapping.", "error");
        return;
      }
    }
    const prevSource = sourceLangEl.value;
    sourceLangEl.value = targetLangEl.value;
    targetLangEl.value = prevSource;
    if (lastResult) {
      sourceTextEl.value = lastResult.translated_text;
      updateCharCount();
    }
  }

  async function handleCopy() {
    if (!lastResult) return;
    try {
      await navigator.clipboard.writeText(lastResult.translated_text);
      showStatus("Translated text copied to clipboard.", "success");
    } catch {
      showStatus("Clipboard access is blocked in this browser context.", "error");
    }
  }

  function handleSpeak() {
    if (!lastResult) return;
    if (!("speechSynthesis" in window)) {
      showStatus("Text-to-speech is not supported by this browser.", "error");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(lastResult.translated_text);
    const targetInfo = languagesMap[lastResult.target_lang];
    if (targetInfo?.speech_locale) {
      utterance.lang = targetInfo.speech_locale;
    }
    window.speechSynthesis.speak(utterance);
  }

  sourceTextEl.addEventListener("input", updateCharCount);
  translateBtn.addEventListener("click", handleTranslate);
  swapBtn.addEventListener("click", handleSwap);
  copyBtn.addEventListener("click", handleCopy);
  speakBtn.addEventListener("click", handleSpeak);

  clearBtn.addEventListener("click", () => {
    sourceTextEl.value = "";
    updateCharCount();
    outputBoxEl.textContent = "Translation will appear here.";
    outputBoxEl.classList.add("empty");
    detectedMetaEl.textContent = "";
    providerMetaEl.textContent = "";
    fallbackNoticeEl.classList.add("hidden");
    copyBtn.disabled = true;
    speakBtn.disabled = true;
    lastResult = null;
    clearStatus();
  });

  clearHistoryBtn.addEventListener("click", async () => {
    await fetch("/api/history", { method: "DELETE" });
    await loadHistory();
  });

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      sourceTextEl.value = chip.dataset.sample || "";
      updateCharCount();
    });
  });

  sourceTextEl.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      handleTranslate();
    }
  });

  loadHealthAndLanguages().then(loadHistory);
})();
