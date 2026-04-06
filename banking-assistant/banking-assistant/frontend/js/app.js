/**
 * NovaMind Banking Assistant — Frontend Logic
 * Features: Voice Input, AI Chat, TTS, Bilingual, Chat History
 */

"use strict";

// ── Configuration ────────────────────────────────────────────────────────────
const CONFIG = {
  API_BASE: "http://127.0.0.1:8000/api",
  VOICE_LANG: {
    "en-IN": { speech: "en-IN", gtts: "en", label: "🇮🇳 EN", name: "English" },
    "ta-IN": { speech: "ta-IN", gtts: "ta", label: "🔤 TA", name: "தமிழ்" },
  },
};

// ── State ────────────────────────────────────────────────────────────────────
const state = {
  sessionId: null,
  language: "en-IN",
  isRecording: false,
  isLoading: false,
  currentAudio: null,
  recognition: null,
  currentlyPlayingId: null,
};

// ── DOM References ────────────────────────────────────────────────────────────
const DOM = {
  chatArea:          () => document.getElementById("chatArea"),
  messagesContainer: () => document.getElementById("messagesContainer"),
  welcomeScreen:     () => document.getElementById("welcomeScreen"),
  textInput:         () => document.getElementById("textInput"),
  sendBtn:           () => document.getElementById("sendBtn"),
  micBtn:            () => document.getElementById("micBtn"),
  stopAudioBtn:      () => document.getElementById("stopAudioBtn"),
  recordingBanner:   () => document.getElementById("recordingBanner"),
  recordingText:     () => document.getElementById("recordingText"),
  statusChip:        () => document.getElementById("statusChip"),
  statusText:        () => document.getElementById("statusText"),
  langPill:          () => document.getElementById("langPill"),
  sessionIdDisplay:  () => document.getElementById("sessionIdDisplay"),
  audioPlayer:       () => document.getElementById("audioPlayer"),
};

// ── Initialization ────────────────────────────────────────────────────────────
window.addEventListener("DOMContentLoaded", async () => {
  initSession();
  await checkHealth();
  initSpeechRecognition();
  setInterval(checkHealth, 30000); // Poll health every 30s
});

function initSession() {
  state.sessionId = localStorage.getItem("nm_session") || generateSessionId();
  localStorage.setItem("nm_session", state.sessionId);
  DOM.sessionIdDisplay().textContent = `Session: ${state.sessionId.slice(0, 8)}…`;
}

function generateSessionId() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
}

// ── Health Check ──────────────────────────────────────────────────────────────
async function checkHealth() {
  try {
    const res = await fetch(`${CONFIG.API_BASE}/health`, { signal: AbortSignal.timeout(5000) });
    const data = await res.json();
    setStatus(data.status === "healthy" ? "connected" : "degraded", data.status);
  } catch {
    setStatus("error", "Backend offline");
  }
}

function setStatus(type, text) {
  const chip = DOM.statusChip();
  chip.className = `status-chip ${type === "connected" ? "connected" : type === "error" ? "error" : ""}`;
  DOM.statusText().textContent =
    type === "connected" ? "✓ Connected" :
    type === "error"     ? "⚠ " + text : text;
}

// ── Language ─────────────────────────────────────────────────────────────────
function setLanguage(lang) {
  state.language = lang;
  const cfg = CONFIG.VOICE_LANG[lang];

  // Update UI
  DOM.langPill().textContent = cfg.label;
  document.querySelectorAll(".lang-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.lang === lang);
  });

  // Update quick chips for Tamil
  updateQuickChips(lang);

  // Reinit speech recognition for new language
  initSpeechRecognition();
}

function updateQuickChips(lang) {
  const quickLabel = document.getElementById("quickLabel");
  const chips = document.getElementById("quickChips");

  if (lang === "ta-IN") {
    quickLabel.textContent = "விரைவு கேள்விகள்";
    chips.innerHTML = `
      <div class="quick-chip" onclick="sendQuickQuery('வீட்டுக் கடன் வட்டி விகிதம் என்ன?')">🏠 வீட்டுக் கடன்</div>
      <div class="quick-chip" onclick="sendQuickQuery('டெபிட் கார்டை எப்படி தடுப்பது?')">🔒 கார்டை தடு</div>
      <div class="quick-chip" onclick="sendQuickQuery('UPI பரிவர்த்தனை வரம்பு என்ன?')">💸 UPI வரம்பு</div>
      <div class="quick-chip" onclick="sendQuickQuery('நிலையான வைப்பு வட்டி விகிதம் என்ன?')">📈 FD விகிதம்</div>
      <div class="quick-chip" onclick="sendQuickQuery('மொபைல் பேங்கிங் PIN மாற்றுவது எப்படி?')">📱 PIN மாற்று</div>
      <div class="quick-chip" onclick="sendQuickQuery('ATM பணம் எடுக்க கட்டணம் உண்டா?')">🏧 ATM கட்டணம்</div>
    `;
    document.getElementById("inputFooterText").textContent =
      "Enter – அனுப்பு · Shift+Enter – புதிய வரி · 🎙 – குரல் உள்ளீடு";
  } else {
    quickLabel.textContent = "Quick Queries";
    chips.innerHTML = `
      <div class="quick-chip" onclick="sendQuickQuery('Home loan interest rates?')">🏠 Home Loans</div>
      <div class="quick-chip" onclick="sendQuickQuery('How to block my debit card?')">🔒 Block Card</div>
      <div class="quick-chip" onclick="sendQuickQuery('What is the UPI transfer limit?')">💸 UPI Limits</div>
      <div class="quick-chip" onclick="sendQuickQuery('Fixed deposit interest rates?')">📈 FD Rates</div>
      <div class="quick-chip" onclick="sendQuickQuery('How to reset mobile banking PIN?')">📱 Reset PIN</div>
      <div class="quick-chip" onclick="sendQuickQuery('ATM withdrawal charges?')">🏧 ATM Charges</div>
    `;
    document.getElementById("inputFooterText").textContent =
      "Press Enter to send · Shift+Enter for new line · 🎙 for voice";
  }
}

// ── Speech Recognition (Web Speech API) ──────────────────────────────────────
function initSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.warn("Speech Recognition not supported in this browser.");
    return;
  }

  if (state.recognition) {
    state.recognition.abort();
  }

  const recognition = new SpeechRecognition();
  recognition.lang = state.language;
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {
    state.isRecording = true;
    DOM.micBtn().classList.add("recording");
    DOM.recordingBanner().classList.add("visible");
    DOM.recordingText().textContent =
      state.language === "ta-IN"
        ? "கேட்கிறேன்… பேசுங்கள்"
        : "Listening… speak now";
  };

  recognition.onresult = (event) => {
    let transcript = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript;
    }
    DOM.textInput().value = transcript;
    autoResize(DOM.textInput());

    // If final result, auto-send
    if (event.results[event.results.length - 1].isFinal) {
      stopRecording();
      if (transcript.trim()) {
        setTimeout(() => sendMessage(true), 300);
      }
    }
  };

  recognition.onerror = (event) => {
    console.error("Speech error:", event.error);
    stopRecording();
    if (event.error === "not-allowed") {
      alert(
        state.language === "ta-IN"
          ? "மைக்ரோஃபோன் அனுமதி மறுக்கப்பட்டது. உலாவி அமைப்புகளில் அனுமதிக்கவும்."
          : "Microphone permission denied. Please allow microphone access in browser settings."
      );
    }
  };

  recognition.onend = () => {
    stopRecording();
  };

  state.recognition = recognition;
}

function toggleVoiceInput() {
  if (state.isRecording) {
    state.recognition?.stop();
    stopRecording();
  } else {
    if (!state.recognition) {
      alert("Speech recognition not supported in your browser. Please use Chrome.");
      return;
    }
    stopAudio();
    state.recognition.start();
  }
}

function stopRecording() {
  state.isRecording = false;
  DOM.micBtn().classList.remove("recording");
  DOM.recordingBanner().classList.remove("visible");
}

// ── Send Message ──────────────────────────────────────────────────────────────
async function sendMessage(fromVoice = false) {
  const input = DOM.textInput();
  const text = input.value.trim();
  if (!text || state.isLoading) return;

  // Hide welcome screen
  DOM.welcomeScreen().style.display = "none";

  // Render user message
  renderMessage({ role: "user", content: text, language: state.language, fromVoice });

  // Clear input
  input.value = "";
  input.style.height = "auto";

  // Show typing indicator
  const typingId = showTyping();

  state.isLoading = true;
  DOM.sendBtn().disabled = true;

  try {
    const res = await fetch(`${CONFIG.API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        message: text,
        language: state.language,
      }),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const data = await res.json();
    removeTyping(typingId);

    // Render AI response
    renderMessage({
      id: data.message_id,
      role: "ai",
      content: data.ai_response,
      language: data.selected_language,
      detectedLang: data.detected_language,
      sources: data.sources,
      audioB64: data.audio_base64,
    });

    // Auto-play TTS
    if (data.audio_base64) {
      playAudioB64(data.message_id, data.audio_base64);
    }

  } catch (err) {
    removeTyping(typingId);
    const errorMsg =
      state.language === "ta-IN"
        ? "மன்னிக்கவும், ஒரு பிழை ஏற்பட்டது. பின்னர் முயற்சிக்கவும்."
        : "Sorry, an error occurred. Please try again. (Is the backend running?)";
    renderMessage({ role: "ai", content: errorMsg, language: state.language, isError: true });
    console.error("Chat error:", err);
  } finally {
    state.isLoading = false;
    DOM.sendBtn().disabled = false;
    scrollToBottom();
  }
}

function sendQuickQuery(query) {
  DOM.textInput().value = query;
  sendMessage();
}

// ── Render Messages ───────────────────────────────────────────────────────────
function renderMessage({ id, role, content, language, detectedLang, sources, audioB64, fromVoice, isError }) {
  const container = DOM.messagesContainer();
  const isAI = role === "ai" || role === "assistant";
  const msgId = id || `msg-${Date.now()}`;

  const row = document.createElement("div");
  row.className = `message-row ${isAI ? "" : "user"}`;
  row.id = `row-${msgId}`;

  const langCfg = CONFIG.VOICE_LANG[language] || CONFIG.VOICE_LANG["en-IN"];
  const langTag = language === "ta-IN" ? "TA" : "EN";

  const sourcesHtml =
    sources && sources.length > 0
      ? `<span class="sources-tag">📂 ${[...new Set(sources)].join(", ")}</span>`
      : "";

  const voiceHtml = fromVoice ? `<span class="voice-tag">🎙 Voice</span>` : "";

  const playBtnHtml =
    isAI && audioB64
      ? `<button class="play-btn" id="play-${msgId}" onclick="togglePlay('${msgId}', \`${audioB64}\`)">
           ▶ Play
         </button>`
      : "";

  row.innerHTML = `
    <div class="avatar ${isAI ? "ai-avatar" : "user-avatar"}">
      ${isAI ? "🏦" : "U"}
    </div>
    <div class="bubble-wrap">
      <div class="bubble ${isAI ? "ai" : "user"}" ${isError ? 'style="border-color:rgba(239,68,68,0.3);background:rgba(239,68,68,0.04)"' : ""}>
        ${escapeHtml(content)}
      </div>
      <div class="bubble-meta">
        <span class="lang-tag">${langTag}</span>
        ${voiceHtml}
        ${sourcesHtml}
        ${playBtnHtml}
        <span>${formatTime()}</span>
      </div>
    </div>
  `;

  container.appendChild(row);
  scrollToBottom();
}

// ── Typing Indicator ──────────────────────────────────────────────────────────
function showTyping() {
  const id = `typing-${Date.now()}`;
  const container = DOM.messagesContainer();

  const row = document.createElement("div");
  row.className = "message-row";
  row.id = id;
  row.innerHTML = `
    <div class="avatar ai-avatar">🏦</div>
    <div class="bubble-wrap">
      <div class="typing-bubble">
        <span></span><span></span><span></span>
      </div>
    </div>
  `;
  container.appendChild(row);
  scrollToBottom();
  return id;
}

function removeTyping(id) {
  document.getElementById(id)?.remove();
}

// ── Audio / TTS ───────────────────────────────────────────────────────────────
function playAudioB64(msgId, b64) {
  stopAudio();
  const audio = DOM.audioPlayer();
  audio.src = `data:audio/mp3;base64,${b64}`;

  audio.onplay = () => {
    state.currentlyPlayingId = msgId;
    DOM.stopAudioBtn().style.display = "flex";
    updatePlayBtn(msgId, true);
  };

  audio.onended = audio.onerror = () => {
    state.currentlyPlayingId = null;
    DOM.stopAudioBtn().style.display = "none";
    updatePlayBtn(msgId, false);
  };

  audio.play().catch(console.error);
}

function togglePlay(msgId, b64) {
  if (state.currentlyPlayingId === msgId) {
    stopAudio();
  } else {
    playAudioB64(msgId, b64);
  }
}

function stopAudio() {
  const audio = DOM.audioPlayer();
  audio.pause();
  audio.currentTime = 0;
  if (state.currentlyPlayingId) {
    updatePlayBtn(state.currentlyPlayingId, false);
  }
  state.currentlyPlayingId = null;
  DOM.stopAudioBtn().style.display = "none";
}

function updatePlayBtn(msgId, isPlaying) {
  const btn = document.getElementById(`play-${msgId}`);
  if (!btn) return;
  btn.className = `play-btn ${isPlaying ? "playing" : ""}`;
  btn.innerHTML = isPlaying
    ? `<div class="audio-wave"><span></span><span></span><span></span></div> Stop`
    : "▶ Play";
  btn.onclick = () => togglePlay(msgId, btn._b64);
}

// ── Session ───────────────────────────────────────────────────────────────────
function newSession() {
  stopAudio();
  state.sessionId = generateSessionId();
  localStorage.setItem("nm_session", state.sessionId);
  DOM.sessionIdDisplay().textContent = `Session: ${state.sessionId.slice(0, 8)}…`;
  DOM.messagesContainer().innerHTML = "";
  DOM.welcomeScreen().style.display = "flex";
}

// ── Sidebar Toggle (mobile) ───────────────────────────────────────────────────
function toggleSidebar() {
  document.getElementById("sidebar").classList.toggle("open");
}

// ── Keyboard Handling ─────────────────────────────────────────────────────────
function handleKeyDown(event) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
}

// ── Textarea Auto-resize ──────────────────────────────────────────────────────
function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 140) + "px";
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function scrollToBottom() {
  const area = DOM.chatArea();
  setTimeout(() => {
    area.scrollTop = area.scrollHeight;
  }, 50);
}

function formatTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\n/g, "<br/>");
}
