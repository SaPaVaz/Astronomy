import fs from "node:fs";
import path from "node:path";
import { APP_VERSION } from "./version";

const TEMPLATES_DIR = path.join(process.cwd(), "src", "templates");

export type PageName =
  | "welcome"
  | "download"
  | "solar"
  | "learn"
  | "formulas"
  | "lessons"
  | "books"
  | "universities"
  | "game"
  | "streak"
  | "galaxy-strike"
  | "satellite"
  | "creator";

const htmlCache = new Map<PageName, string>();

function loadTemplate(relativePath: string): string {
  return fs.readFileSync(path.join(TEMPLATES_DIR, relativePath), "utf-8");
}

const SHARED_HEAD_TAGS = `
  <link rel="manifest" href="/manifest.json">
  <link rel="icon" type="image/png" href="/favicon.png?v=2">
  <link rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png?v=2">
  <meta name="application-name" content="Astronomy">
  <meta name="apple-mobile-web-app-title" content="Astronomy">
  <meta name="astronomy-version" content="${APP_VERSION}">
  <meta name="theme-color" content="#050916">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
  <script>
    window.__astronomyDeferredInstallPrompt = window.__astronomyDeferredInstallPrompt || null;
    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      window.__astronomyDeferredInstallPrompt = event;
      window.dispatchEvent(new Event("astronomy-install-ready"));
    });
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    }
  </script>
  <style id="shared-responsive-layout">
    html, body { max-width: 100%; overflow-x: hidden; }
    img, video, canvas, svg { max-width: 100%; }
    dialog {
      max-height: calc(100dvh - 28px);
      overflow-y: auto;
    }
    @media (max-width: 900px) {
      .topbar { flex-wrap: wrap; }
      .topnav { max-width: 100%; }
    }
    @media (max-width: 560px) {
      dialog {
        max-height: calc(100dvh - 16px);
        border-radius: 14px;
      }
      #account-open {
        left: 10px;
        bottom: 10px;
        max-width: 46px;
        padding: 7px;
      }
      #account-open-name { display: none; }
      #ambient-sound { right: 10px; bottom: 10px; width: 44px; height: 44px; }
      #music-player-dock {
        right: 10px;
        left: 10px;
        bottom: 62px;
        width: auto;
        max-width: none;
      }
    }
    @media (max-height: 500px) and (orientation: landscape) {
      #account-open { left: 10px; bottom: 10px; }
      #ambient-sound { right: 10px; bottom: 10px; width: 42px; height: 42px; font-size: 18px; }
      #mobile-fs-btn { right: 60px; bottom: 10px; width: 42px; height: 42px; font-size: 16px; }
    }
    body.page-welcome #account-open,
    body.page-welcome #ambient-sound {
      z-index: 8;
    }
    #mobile-fs-banner {
      position: fixed;
      left: 50%;
      top: max(10px, env(safe-area-inset-top));
      transform: translateX(-50%);
      z-index: 10002;
      display: flex;
      align-items: center;
      gap: 10px;
      max-width: calc(100vw - 24px);
      padding: 8px 12px 8px 14px;
      border: 1px solid #5c82b8;
      border-radius: 999px;
      background: rgba(11, 21, 40, 0.94);
      backdrop-filter: blur(8px);
      color: #eef4ff;
      font: 600 12.5px/1.3 "Segoe UI", sans-serif;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
      cursor: pointer;
    }
    #mobile-fs-banner[hidden] { display: none !important; }
    #mobile-fs-banner-close {
      display: grid;
      place-items: center;
      width: 24px;
      height: 24px;
      padding: 0;
      border: 1px solid #48648c;
      border-radius: 50%;
      background: #172742;
      color: #dce9ff;
      font-size: 15px;
      line-height: 1;
      cursor: pointer;
    }
    #mobile-fs-btn {
      position: fixed;
      right: 72px;
      bottom: 18px;
      z-index: 9998;
      display: grid;
      place-items: center;
      width: 44px;
      height: 44px;
      padding: 0;
      border: 1px solid #526b8e;
      border-radius: 50%;
      background: #17243a;
      color: #eef4ff;
      font-size: 18px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
      cursor: pointer;
    }
    #mobile-fs-btn[hidden] { display: none !important; }
    @media (max-width: 560px) {
      #mobile-fs-btn { right: 62px; bottom: 10px; }
    }
    #pwa-install-btn {
      position: fixed;
      top: max(14px, env(safe-area-inset-top));
      right: 16px;
      z-index: 9998;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 14px;
      border: 1px solid #3ca6ff;
      border-radius: 999px;
      background: linear-gradient(135deg, rgba(19, 99, 223, 0.36), rgba(11, 24, 48, 0.94));
      color: #eef6ff;
      font: 600 13px "Segoe UI", sans-serif;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
      cursor: pointer;
      backdrop-filter: blur(8px);
      transition: transform .15s ease, filter .15s ease;
    }
    #pwa-install-btn:hover { transform: translateY(-1px); filter: brightness(1.12); }
    #pwa-install-btn img { width: 20px; height: 20px; border-radius: 5px; display: block; }
    #pwa-install-btn[hidden] { display: none !important; }
    #app-update-banner {
      position: fixed;
      left: 50%;
      top: max(12px, env(safe-area-inset-top));
      transform: translateX(-50%);
      z-index: 10005;
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      max-width: min(520px, calc(100vw - 24px));
      padding: 10px 14px;
      border: 1px solid #3ca6ff;
      border-radius: 16px;
      background: linear-gradient(135deg, rgba(13, 35, 74, 0.97), rgba(8, 17, 36, 0.97));
      color: #eef6ff;
      font: 500 13px/1.4 "Segoe UI", sans-serif;
      box-shadow: 0 14px 36px rgba(0, 0, 0, 0.6);
      backdrop-filter: blur(10px);
    }
    #app-update-banner[hidden] { display: none !important; }
    #app-update-banner img { width: 24px; height: 24px; border-radius: 6px; flex: 0 0 auto; }
    #app-update-banner .upd-copy { flex: 1 1 180px; min-width: 0; }
    #app-update-banner .upd-copy strong { display: block; font-size: 13.5px; color: #ffffff; }
    #app-update-banner .upd-copy span { display: block; font-size: 11.5px; color: #b7d2f2; }
    #app-update-banner .upd-actions { display: flex; align-items: center; gap: 6px; flex: 0 0 auto; }
    #app-update-now {
      padding: 7px 12px;
      border: 1px solid #63c2ff;
      border-radius: 10px;
      background: linear-gradient(135deg, #1b78f2, #0c47cc);
      color: #ffffff;
      font: 700 12px "Segoe UI", sans-serif;
      cursor: pointer;
    }
    #app-update-now:hover { filter: brightness(1.12); }
    #app-update-later {
      padding: 7px 10px;
      border: 1px solid #415e87;
      border-radius: 10px;
      background: rgba(23, 38, 64, 0.9);
      color: #cfe0f5;
      font: 600 12px "Segoe UI", sans-serif;
      cursor: pointer;
    }
    #offline-status-pill {
      position: fixed;
      left: 50%;
      bottom: max(14px, env(safe-area-inset-bottom));
      transform: translateX(-50%);
      z-index: 10004;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 6px 13px;
      border: 1px solid #3ca6ff;
      border-radius: 999px;
      background: rgba(9, 20, 42, 0.94);
      color: #dceeff;
      font: 600 12px "Segoe UI", sans-serif;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(8px);
      pointer-events: none;
    }
    #offline-status-pill[hidden] { display: none !important; }
    #lang-open-btn {
      position: fixed;
      left: 18px;
      bottom: 72px;
      z-index: 9998;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 36px;
      padding: 0 12px;
      border: 1px solid #526b8e;
      border-radius: 999px;
      background: rgba(16, 28, 49, 0.92);
      color: #eef4ff;
      font: 600 12px "Segoe UI", sans-serif;
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.42);
      cursor: pointer;
      backdrop-filter: blur(8px);
      transition: transform .15s ease, border-color .15s ease;
    }
    #lang-open-btn:hover { transform: translateY(-1px); border-color: #7cc0ff; }
    @media (max-width: 560px) {
      #lang-open-btn { left: 10px; bottom: 62px; height: 34px; padding: 0 10px; font-size: 11.5px; }
    }
    #lang-dialog {
      width: min(360px, calc(100% - 28px));
      padding: 22px;
      border: 1px solid #526b8e;
      border-radius: 18px;
      background: #0c1527;
      color: #eef4ff;
      font: 14px "Segoe UI", sans-serif;
      box-shadow: 0 20px 70px #000b;
    }
    #lang-dialog::backdrop { background: #020611bd; backdrop-filter: blur(5px); }
    #lang-dialog h3 { margin: 0 0 6px; font-size: 18px; }
    #lang-dialog p { margin: 0 0 14px; color: #aabbd2; font-size: 13px; }
    .lang-close {
      float: right;
      width: 34px;
      height: 34px;
      padding: 0;
      border: 1px solid #526b8e;
      border-radius: 9px;
      background: #17243a;
      color: #eef4ff;
      font-size: 18px;
      cursor: pointer;
    }
    .lang-options { display: grid; gap: 9px; }
    .lang-choice {
      display: flex;
      align-items: center;
      justify-content: space-between;
      width: 100%;
      padding: 11px 14px;
      border: 1px solid #3c5478;
      border-radius: 12px;
      background: #132138;
      color: #eef4ff;
      font: 600 14px "Segoe UI", sans-serif;
      cursor: pointer;
      text-align: left;
    }
    .lang-choice.active {
      border-color: #3ca6ff;
      background: linear-gradient(135deg, rgba(27, 120, 242, 0.34), rgba(14, 30, 58, 0.96));
    }
    .lang-choice small { color: #9cb6d8; font-weight: 500; font-size: 12px; }
    body.is-installed-app #pwa-install-btn,
    body.is-installed-app #welcome-download-wrap {
      display: none !important;
    }
    @media (display-mode: standalone), (display-mode: fullscreen), (display-mode: minimal-ui), (display-mode: window-controls-overlay) {
      #pwa-install-btn,
      #welcome-download-wrap {
        display: none !important;
      }
    }
  </style>`;

const MOBILE_LANDSCAPE_FULLSCREEN_SCRIPT = `
<div id="mobile-fs-banner" role="button" tabindex="0" hidden aria-label="Masuk mode Fullscreen Landscape">
  <span id="mobile-fs-banner-text">⛶ Ketuk untuk mode Landscape &amp; Fullscreen</span>
  <button id="mobile-fs-banner-close" type="button" aria-label="Tutup pemberitahuan">×</button>
</div>
<button id="mobile-fs-btn" type="button" hidden aria-label="Mode Fullscreen Landscape" title="Mode Fullscreen Landscape">⛶</button>
<script>
(() => {
  const isMobile =
    window.matchMedia("(pointer: coarse)").matches ||
    /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  if (!isMobile) return;

  const banner = document.getElementById("mobile-fs-banner");
  const bannerText = document.getElementById("mobile-fs-banner-text");
  const bannerClose = document.getElementById("mobile-fs-banner-close");
  const fsBtn = document.getElementById("mobile-fs-btn");
  const docEl = document.documentElement;
  const canFullscreen = Boolean(
    docEl.requestFullscreen || docEl.webkitRequestFullscreen
  );
  let dismissed = sessionStorage.getItem("astroMobileFsDismissed") === "1";
  let userExited = false;

  const isFullscreen = () =>
    Boolean(document.fullscreenElement || document.webkitFullscreenElement);
  const isPortrait = () => window.innerHeight > window.innerWidth;

  const lockLandscape = async () => {
    try {
      if (screen.orientation && typeof screen.orientation.lock === "function") {
        await screen.orientation.lock("landscape");
      }
    } catch {
      // Orientation lock may not be supported on some browsers (e.g. iOS Safari)
    }
  };

  const enterLandscapeFullscreen = async () => {
    try {
      if (!isFullscreen()) {
        if (docEl.requestFullscreen) {
          await docEl.requestFullscreen({ navigationUI: "hide" });
        } else if (docEl.webkitRequestFullscreen) {
          docEl.webkitRequestFullscreen();
        }
      }
    } catch {
      // Requires user gesture on mobile browsers
    }
    await lockLandscape();
    updateUI();
  };

  const exitLandscapeFullscreen = async () => {
    userExited = true;
    try {
      if (screen.orientation && typeof screen.orientation.unlock === "function") {
        screen.orientation.unlock();
      }
    } catch {}
    try {
      if (document.fullscreenElement && document.exitFullscreen) {
        await document.exitFullscreen();
      } else if (document.webkitFullscreenElement && document.webkitExitFullscreen) {
        document.webkitExitFullscreen();
      }
    } catch {}
    updateUI();
  };

  const updateUI = () => {
    const activeFs = isFullscreen();
    if (canFullscreen) {
      fsBtn.hidden = false;
      fsBtn.textContent = activeFs ? "⤫" : "⛶";
      fsBtn.title = activeFs ? "Keluar Fullscreen" : "Fullscreen & Landscape";
      fsBtn.setAttribute("aria-label", fsBtn.title);
    }
    if (dismissed || (activeFs && !isPortrait())) {
      banner.hidden = true;
      return;
    }
    if (!canFullscreen) {
      banner.hidden = !isPortrait();
      bannerText.textContent = "↻ Putar HP ke mode Landscape untuk tampilan penuh";
    } else {
      banner.hidden = activeFs;
      bannerText.textContent = isPortrait()
        ? "⛶ Ketuk untuk otomatis Landscape & Fullscreen"
        : "⛶ Ketuk untuk masuk mode Fullscreen";
    }
  };

  // Attempt immediately on load (succeeds in PWA / WebView / permissive environments)
  enterLandscapeFullscreen();
  updateUI();

  // Mobile browsers require a user gesture to enter fullscreen & lock landscape:
  // trigger seamlessly on the very first tap unless the user dismissed/exited it.
  const onFirstGesture = (event) => {
    if (userExited || dismissed || isFullscreen()) return;
    if (event.target && event.target.closest && event.target.closest("#mobile-fs-banner-close")) {
      return;
    }
    enterLandscapeFullscreen();
  };
  window.addEventListener("pointerdown", onFirstGesture, { passive: true, once: true });

  banner.addEventListener("click", (event) => {
    if (event.target === bannerClose) return;
    userExited = false;
    enterLandscapeFullscreen();
  });
  bannerClose.addEventListener("click", (event) => {
    event.stopPropagation();
    dismissed = true;
    sessionStorage.setItem("astroMobileFsDismissed", "1");
    banner.hidden = true;
  });
  fsBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    if (isFullscreen()) {
      exitLandscapeFullscreen();
    } else {
      userExited = false;
      enterLandscapeFullscreen();
    }
  });

  document.addEventListener("fullscreenchange", updateUI);
  document.addEventListener("webkitfullscreenchange", updateUI);
  window.addEventListener("resize", updateUI);
  window.addEventListener("orientationchange", updateUI);
})();
</script>
<button id="pwa-install-btn" type="button" hidden aria-label="Install Aplikasi Astronomy">
  <img src="/icons/icon-192.png?v=2" alt="">
  <span>Download App</span>
</button>
<script>
(() => {
  window.__astronomyDeferredInstallPrompt = window.__astronomyDeferredInstallPrompt || null;
  const isWelcome = document.body.classList.contains("page-welcome");
  const btn = document.getElementById("pwa-install-btn");
  const APP_SESSION_FLAG = "astronomy_running_as_app";
  const urlParams = new URLSearchParams(window.location.search);
  let wasAppSession = false;
  try { wasAppSession = sessionStorage.getItem(APP_SESSION_FLAG) === "1"; } catch {}
  const isStandalone =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches ||
    window.matchMedia("(display-mode: minimal-ui)").matches ||
    window.matchMedia("(display-mode: window-controls-overlay)").matches ||
    window.navigator.standalone === true ||
    document.referrer.startsWith("android-app://") ||
    urlParams.get("installed") === "1" ||
    wasAppSession;

  const FRESH_INIT_FLAG = "astronomy_app_fresh_init_done";
  const launchedFromApp = isStandalone;

  if (launchedFromApp) {
    document.body.classList.add("is-installed-app");
    try { sessionStorage.setItem(APP_SESSION_FLAG, "1"); } catch {}
  }

  window.__astronomyResetFreshStart = async (markInstalledInit = false) => {
    window.__astronomyFreshResetInFlight = true;
    try {
      localStorage.clear();
      sessionStorage.clear();
      if (markInstalledInit) {
        localStorage.setItem(FRESH_INIT_FLAG, "1");
        sessionStorage.setItem(APP_SESSION_FLAG, "1");
      }
    } catch {}
    window.dispatchEvent(new Event("astronomy-force-logout"));
    try {
      await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
    } catch {}
    window.__astronomyFreshResetInFlight = false;
    window.dispatchEvent(new Event("astronomy-force-logout"));
    window.dispatchEvent(new Event("cosmic-account-changed"));
  };

  if (launchedFromApp) {
    let alreadyInitialized = false;
    try {
      alreadyInitialized = localStorage.getItem(FRESH_INIT_FLAG) === "1";
    } catch {}
    if (!alreadyInitialized) {
      window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(true);
    }
    if (urlParams.has("installed")) {
      urlParams.delete("installed");
      const cleanQuery = urlParams.toString();
      const cleanUrl = window.location.pathname + (cleanQuery ? "?" + cleanQuery : "") + window.location.hash;
      try { window.history.replaceState({}, "", cleanUrl); } catch {}
    }
  }

  const syncInstallButtons = () => {
    const showInBrowser = !isStandalone;
    if (btn) btn.hidden = !(isWelcome && showInBrowser);
    const welcomeWrap = document.getElementById("welcome-download-wrap");
    if (welcomeWrap) welcomeWrap.hidden = !showInBrowser;
  };

  syncInstallButtons();

  window.addEventListener("astronomy-install-ready", syncInstallButtons);

  window.addEventListener("appinstalled", () => {
    window.__astronomyDeferredInstallPrompt = null;
    window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
    window.dispatchEvent(new Event("astronomy-installed"));
    syncInstallButtons();
  });

  window.__astronomyTriggerDownload = async () => {
    const isWindows = /Windows/i.test(navigator.userAgent || "");
    if (isWindows) {
      window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
      const link = document.createElement("a");
      link.href = "/downloads/Astronomy-Setup.exe";
      link.download = "Astronomy-Setup.exe";
      document.body.appendChild(link);
      link.click();
      link.remove();
      return true;
    }
    const promptEvent = window.__astronomyDeferredInstallPrompt;
    if (promptEvent) {
      window.__astronomyDeferredInstallPrompt = null;
      try {
        promptEvent.prompt();
        const choice = await promptEvent.userChoice;
        if (choice && choice.outcome === "accepted") {
          window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
        }
      } catch {}
      syncInstallButtons();
      return true;
    }
    window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
    const link = document.createElement("a");
    link.href = "/api/download-app?t=" + Date.now();
    link.download = "Astronomy-App.html";
    document.body.appendChild(link);
    link.click();
    link.remove();
    return true;
  };

  if (btn) {
    btn.addEventListener("click", () => {
      window.__astronomyTriggerDownload();
    });
  }
})();
</script>
<div id="app-update-banner" hidden role="status" aria-live="polite">
  <img src="/icons/icon-192.png?v=2" alt="">
  <div class="upd-copy">
    <strong id="app-update-title">Update baru tersedia!</strong>
    <span id="app-update-note">Versi terbaru Astronomy siap dipakai.</span>
  </div>
  <div class="upd-actions">
    <button id="app-update-now" type="button">Update Sekarang</button>
    <button id="app-update-later" type="button">Nanti</button>
  </div>
</div>
<script>
(() => {
  const banner = document.getElementById("app-update-banner");
  const titleEl = document.getElementById("app-update-title");
  const noteEl = document.getElementById("app-update-note");
  const nowBtn = document.getElementById("app-update-now");
  const laterBtn = document.getElementById("app-update-later");
  const versionMeta = document.querySelector('meta[name="astronomy-version"]');
  if (!banner || !versionMeta) return;

  const SEEN_KEY = "astronomy_seen_version";
  const currentVersion = (versionMeta.getAttribute("content") || "").trim();
  let dismissedVersion = "";
  let pendingVersion = "";
  let checking = false;

  const showUpdateBanner = (newVersion, note) => {
    if (!newVersion || newVersion === dismissedVersion) return;
    pendingVersion = newVersion;
    titleEl.textContent = "Update baru tersedia! (v" + newVersion + ")";
    noteEl.textContent = note || "Klik Update Sekarang untuk memakai versi terbaru Astronomy.";
    nowBtn.hidden = false;
    laterBtn.textContent = "Nanti";
    banner.hidden = false;
  };

  try {
    const prevSeen = localStorage.getItem(SEEN_KEY) || "";
    if (prevSeen && currentVersion && prevSeen !== currentVersion) {
      localStorage.setItem(SEEN_KEY, currentVersion);
      titleEl.textContent = "Astronomy berhasil diperbarui!";
      noteEl.textContent = "Kamu sekarang memakai versi terbaru (v" + currentVersion + ").";
      nowBtn.hidden = true;
      laterBtn.textContent = "Tutup";
      banner.hidden = false;
      setTimeout(() => {
        if (!pendingVersion) banner.hidden = true;
      }, 5000);
    } else if (currentVersion) {
      localStorage.setItem(SEEN_KEY, currentVersion);
    }
  } catch {}

  const checkForUpdate = async () => {
    if (checking || !navigator.onLine) return;
    checking = true;
    try {
      if ("serviceWorker" in navigator) {
        const reg = await navigator.serviceWorker.getRegistration();
        if (reg) reg.update().catch(() => {});
      }
      const res = await fetch("/api/version?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      const serverVersion = typeof data.version === "string" ? data.version.trim() : "";
      if (serverVersion && currentVersion && serverVersion !== currentVersion) {
        showUpdateBanner(serverVersion, typeof data.note === "string" ? data.note : "");
      }
    } catch {}
    finally { checking = false; }
  };

  nowBtn.addEventListener("click", async () => {
    nowBtn.disabled = true;
    nowBtn.textContent = "Memperbarui…";
    try {
      if ("caches" in window) {
        const keys = await caches.keys();
        await Promise.all(keys.map((key) => caches.delete(key)));
      }
      if ("serviceWorker" in navigator) {
        const regs = await navigator.serviceWorker.getRegistrations();
        await Promise.all(regs.map((reg) => reg.update().catch(() => {})));
      }
    } catch {}
    window.location.reload();
  });

  laterBtn.addEventListener("click", () => {
    if (pendingVersion) dismissedVersion = pendingVersion;
    banner.hidden = true;
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.getRegistration().then((reg) => {
      if (!reg) return;
      reg.addEventListener("updatefound", () => {
        const worker = reg.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller) {
            checkForUpdate();
          }
        });
      });
    }).catch(() => {});
  }

  setTimeout(checkForUpdate, 3500);
  setInterval(checkForUpdate, 60000);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") checkForUpdate();
  });
  window.addEventListener("focus", checkForUpdate);
})();
</script>
<div id="offline-status-pill" hidden role="status" aria-live="polite">📡 Mode Offline · Semua halaman &amp; game tetap aktif</div>
<script>
(() => {
  const pill = document.getElementById("offline-status-pill");
  if (!pill) return;
  const syncOfflinePill = () => { pill.hidden = navigator.onLine !== false; };
  syncOfflinePill();
  window.addEventListener("offline", syncOfflinePill);
  window.addEventListener("online", syncOfflinePill);
})();
</script>
<button id="lang-open-btn" type="button" aria-label="Pengaturan Bahasa" title="Pengaturan Bahasa / Language">🌐 <span id="lang-btn-code">ID</span></button>
<dialog id="lang-dialog" aria-labelledby="lang-dialog-title">
  <button class="lang-close" id="lang-dialog-close" type="button" aria-label="Tutup">×</button>
  <h3 id="lang-dialog-title">Pengaturan Bahasa</h3>
  <p id="lang-dialog-desc">Pilih bahasa tampilan aplikasi &amp; web Astronomy.</p>
  <div class="lang-options">
    <button type="button" class="lang-choice" data-set-lang="id"><span>🇮🇩 Bahasa Indonesia</span><small>Default</small></button>
    <button type="button" class="lang-choice" data-set-lang="en"><span>🇬🇧 English</span><small>International</small></button>
  </div>
</dialog>
<script>
(() => {
  const LANG_KEY = "astronomy_lang";
  const openBtn = document.getElementById("lang-open-btn");
  const codeSpan = document.getElementById("lang-btn-code");
  const dialog = document.getElementById("lang-dialog");
  const closeBtn = document.getElementById("lang-dialog-close");
  const titleEl = document.getElementById("lang-dialog-title");
  const descEl = document.getElementById("lang-dialog-desc");
  if (!openBtn || !dialog) return;

  const EN_EXACT = {
    "Pilih petualanganmu untuk menjelajahi Tata Surya, mempelajari astronomi, atau merakit satelit.": "Choose your adventure to explore the Solar System, learn astronomy, or build a satellite.",
    "Simulasikan orbit delapan planet": "Simulate the orbits of all eight planets",
    "Eksplorasi misi dan quiz luar angkasa": "Explore space missions and astronomy quizzes",
    "Terbang dan lawan armada alien": "Fly and battle incoming alien fleets",
    "Panduan Astronomi": "Astronomy Guide",
    "Panduan astronomi": "Astronomy Guide",
    "Baca penjelasan dan contoh astronomi": "Read clear astronomy guides and examples",
    "Pelajaran Astronomi": "Astronomy Lessons",
    "Pelajaran astronomi": "Astronomy Lessons",
    "Jelajahi 12 tema utama astronomi": "Explore 12 core astronomy topics",
    "Rakit Satelit": "Build a Satellite",
    "Game rakit satelit": "Satellite Builder Game",
    "Susun komponen dalam misi interaktif": "Assemble components in interactive missions",
    "⬇ Download Aplikasi Astronomy (HP & Laptop)": "⬇ Download Astronomy App (Mobile & Laptop)",
    "Download App": "Download App",
    "Visualizer orbit delapan planet mengelilingi Matahari": "Orbit visualizer of the eight planets around the Sun",
    "Jeda": "Pause",
    "Lanjutkan": "Resume",
    "Ulangi": "Reset",
    "Kecepatan": "Speed",
    "Jejak orbit": "Orbit trails",
    "Nama planet": "Planet names",
    "Planet (klik untuk tampil/sembunyi)": "Planets (click to show/hide)",
    "Rotasi dan orbit planet": "Planet rotation and orbits",
    "Mengapa orbit planet berbentuk elips?": "Why are planetary orbits elliptical?",
    "Mengapa planet berputar?": "Why do planets spin?",
    "Tiga hukum Kepler untuk orbit": "Kepler's Three Laws of Orbits",
    "Pencet aku untuk penjelasan rumus elips & gravitasi lebih detailnya →": "Click me for a detailed formula breakdown of ellipses & gravity →",
    "Beranda": "Home",
    "Misi": "Missions",
    "Peta": "Star Map",
    "Belajar": "Learn",
    "Koleksi": "Collection",
    "Toko": "Shop",
    "Pencapaian": "Achievements",
    "Pelajaran": "Lessons",
    "Perpustakaan Buku": "Book Library",
    "Perpustakaan Buku Astronomi": "Astronomy Book Library",
    "Perpustakaan Digital · 7 Ruangan · Offline Ready": "Digital Library · 7 Rooms · Offline Ready",
    "Koleksi Utama": "Main Collection",
    "Ruangan Berdasarkan Jenjang Pendidikan": "Rooms by Education Level",
    "Ruangan Khusus": "Special Room",
    "Ruang Buku Astronomi": "Astronomy Books Room",
    "Ruangan TK": "Kindergarten Room",
    "Ruangan SD": "Elementary School Room",
    "Ruangan SMP": "Middle School Room",
    "Ruangan SMA": "High School Room",
    "Ruangan Kuliah": "University Room",
    "← Kembali ke Ruangan": "← Back to Room",
    "Semua Buku": "All Books",
    "Kosmologi & Semesta": "Cosmology & Universe",
    "Lubang Hitam & Astrofisika": "Black Holes & Astrophysics",
    "Tata Surya & Teleskop": "Solar System & Telescopes",
    "7 Ruangan: Khusus, Astronomi, TK, SD, SMP, SMA & Kuliah": "7 Rooms: Special, Astronomy, Kindergarten, Elementary, Middle, High School & University",
    "Buku": "Books",
    "Baca ringkasan lengkap Quantum & The Cosmos": "Read full Quantum & The Cosmos guides",
    "Buku Sains & Astronomi Pilihan": "Featured Science & Astronomy Books",
    "Perpustakaan Digital · Offline Ready": "Digital Library · Offline Ready",
    "← Semua Buku": "← All Books",
    "Daftar Bab": "Chapters",
    "Mode Fokus": "Focus Mode",
    "Tampilkan Bab": "Show Chapters",
    "Mulai Membaca": "Start Reading",
    "Lanjutkan Membaca": "Continue Reading",
    "Kuis Buku": "Book Quiz",
    "← Bab Sebelumnya": "← Previous Chapter",
    "Bab Selanjutnya →": "Next Chapter →",
    "Lanjut ke Kuis Buku →": "Continue to Book Quiz →",
    "Kembali ke Rak Buku": "Back to Bookshelf",
    "Ulangi Kuis": "Retry Quiz",
    "Member": "Members",
    "Jelajahi alam semesta.": "Explore the universe.",
    "Lihat semua misi": "View all missions",
    "Tantangan harian · +45 XP": "Daily challenge · +45 XP",
    "Tantangan harian selesai": "Daily challenge completed",
    "Tantangan harian": "Daily Challenge",
    "Mulai tantangan": "Start challenge",
    "Sudah diselesaikan hari ini": "Completed today",
    "Buka halaman Streak →": "Open Streak page →",
    "Klik untuk klaim & info hadiah →": "Click to claim & view rewards →",
    "LEVEL PEMAIN": "PLAYER LEVEL",
    "MISI SELESAI": "MISSIONS COMPLETED",
    "BENDA DITEMUKAN": "OBJECTS DISCOVERED",
    "STREAK HARIAN": "DAILY STREAK",
    "Peringkat astronot": "Astronaut Rank",
    "Jalur ekspedisi": "Expedition Path",
    "Pilih level": "Choose Level",
    "Selesai": "Completed",
    "Terkunci": "Locked",
    "Level berikutnya": "Next level",
    "Soal berikutnya": "Next question",
    "Selesaikan level": "Complete level",
    "Kembali ke jalur": "Back to path",
    "Kembali ke dashboard": "Back to dashboard",
    "Kembali ke Beranda": "Back to Home",
    "← Kembali ke Beranda": "← Back to Home",
    "← Kembali ke pembahasan": "← Back to topic",
    "Lihat semua rumus": "Show all formulas",
    "Toko astronot": "Astronaut Shop",
    "Toko nyawa": "Lives Shop",
    "Buka toko nyawa": "Open lives shop",
    "+1 Nyawa": "+1 Life",
    "+5 Nyawa": "+5 Lives",
    "Beli 1 nyawa": "Buy 1 life",
    "Beli 5 nyawa": "Buy 5 lives",
    "Ambil 1 nyawa (Gratis)": "Claim 1 life (Free)",
    "Ambil 5 nyawa (Gratis)": "Claim 5 lives (Free)",
    "Redeem Kode Diskon": "Redeem Discount Code",
    "Redeem Kode": "Redeem Code",
    "Tas": "Bag",
    "Gunakan Diskon": "Use Discount",
    "Buka Tas": "Open Bag",
    "💡 Lihat Klue (Admin)": "💡 View Clue (Admin)",
    "Panel Khusus Admin": "Admin Only Panel",
    "Daftar Member & Admin": "Members & Admins",
    "↻ Muat Ulang": "↻ Reload",
    "⬆ Angkat Admin": "⬆ Promote to Admin",
    "⬇ Jadikan Member": "⬇ Set as Member",
    "⚡ Kick (2 mnt)": "⚡ Kick (2 min)",
    "⛔ Ban": "⛔ Ban",
    "🔓 Unban": "🔓 Unban",
    "Owner Utama": "Primary Owner",
    "Pengaturan akun": "Account Settings",
    "Email atau nama pengguna": "Email or username",
    "Kata sandi": "Password",
    "Nama tampilan": "Display name",
    "Masuk": "Sign in",
    "Daftar dan masuk": "Sign up & sign in",
    "Buat akun baru": "Create new account",
    "Sudah punya akun? Masuk": "Already have an account? Sign in",
    "Simpan nama": "Save name",
    "Pilih foto profil": "Choose profile photo",
    "Keluar": "Sign out",
    "Kelola Member & Admin": "Manage Members & Admins",
    "Profil Pembuat": "Creator Profile",
    "Pilih backsound": "Choose Background Music",
    "1. Bawaan · Space ambient": "1. Built-in · Space ambient",
    "2. Pilih musik dari File Explorer": "2. Pick music from File Explorer",
    "+ Pilih / Tambah Musik dari File Explorer": "+ Pick / Add Music from File Explorer",
    "Putar": "Play",
    "Putar Ulang": "Replay",
    "Hapus": "Delete",
    "Berhenti": "Stop",
    "Sembunyikan": "Hide",
    "Musik": "Music",
    "Update Sekarang": "Update Now",
    "Nanti": "Later",
    "Tutup": "Close",
    "Update baru tersedia!": "New update available!",
    "📡 Mode Offline · Semua halaman & game tetap aktif": "📡 Offline Mode · All pages & games stay active",
    "Batal": "Cancel",
    "⛔ Terapkan Ban": "⛔ Apply Ban",
    "🗑️ Ban Selamanya & Hapus Akun": "🗑️ Ban Permanently & Delete Account",
    "⛔ Banned Akun": "⛔ Ban Account",
    "Mengerti": "Got it",
    "Jalur karier": "Career Path",
    "Ranking astronom": "Astronomer Ranking",
    "Hapus progress lokal": "Reset local progress",
    "Nyawa": "Lives",
    "Unlimited · Admin": "Unlimited · Admin",
    "Rotasi adalah putaran planet pada porosnya; orbit (revolusi) adalah perjalanan planet mengelilingi Matahari. Angka berikut merupakan perkiraan.": "Rotation is a planet spinning on its axis; orbit (revolution) is its journey around the Sun. Figures below are approximate.",
    "Jarak rata-rata dari Matahari dalam AU. Orbit dan ukuran planet disederhanakan agar mudah dilihat.": "Average distance from the Sun in AU. Orbits and planet sizes are simplified for clarity.",
    "Jadilah astronot muda, pecahkan teka-teki langit, temukan benda kosmik, dan buka wilayah baru. Progress tetap tersimpan di browser dan file lokal.": "Become a young astronaut, solve sky puzzles, discover cosmic objects, and unlock new worlds. Your progress stays saved locally.",
    "Level berikutnya terbuka berurutan": "Next levels unlock sequentially",
    "Koleksi observatorium": "Observatory collection",
    "Belum ada musik. Klik tombol di atas untuk memilih musik dari File Explorer (bebas tanpa batas).": "No music yet. Click the button above to pick music from File Explorer (unlimited).",
    "Gunakan backsound bawaan atau pilih musik dari perangkatmu (unlimited, bebas tambah dan putar berkali-kali).": "Use built-in space ambient or pick music from your device (unlimited, replay anytime).",
    "Buat akun lokal baru, atau pilih masuk jika sudah punya akun.": "Create a new local account, or choose sign in if you already have one.",
    "Akun lokal tersambung. Nama tampilan dan foto profil bisa diatur di sini.": "Local account connected. You can change your display name and profile photo here.",
    "Status: Admin aktif (nyawa unlimited, klue di setiap soal, dan akses kelola Member).": "Status: Admin active (unlimited lives, clues on every question, and Member management).",
    "Status: Member. Nama tampilan dan foto profil bisa diatur di sini.": "Status: Member. You can update your display name and profile photo here.",
    "Hadiah Streak Harian": "Daily Streak Rewards",
    "Kembali ke Cosmic Quest": "Back to Cosmic Quest",
    "← Kembali ke Cosmic Quest": "← Back to Cosmic Quest",
    "Klaim Hadiah 45 Koin Anda di Sini": "Claim Your 45 Coin Reward Here",
    "Mulai Game": "Start Game",
    "Main Lagi": "Play Again",
    "Universitas Astronomi": "Astronomy Universities",
    "Jelajahi kampus astronomi di seluruh dunia": "Explore astronomy universities around the world",
    "Panduan": "Guide",
    "Visualizer": "Visualizer",
    "Mode Kartu (Rapi)": "Card Mode (Clean)",
    "Mode Baca Semua": "Read All Mode",
    "← Semua Bab Panduan": "← All Guide Chapters",
    "← Semua Bab": "← All Chapters",
    "Merkurius": "Mercury",
    "Bumi": "Earth",
    "Saturnus": "Saturn",
    "Neptunus": "Neptune",
    "Matahari": "Sun",
    "Bulan": "Moon",
    "Peta Langit": "Star Map",
    "Orbit simulator": "Orbit Simulator",
    "Belajar astronomi": "Learn Astronomy",
    "Koleksi benda langit": "Celestial Collection",
    "Tandai Bab Selesai Dibaca": "Mark Chapter as Read",
    "✓ Tandai Bab Selesai Dibaca": "✓ Mark Chapter as Read",
    "✓ Sudah Dibaca (Batal)": "✓ Read (Undo)",
    "Rumus & Konsep Kunci": "Key Formulas & Concepts",
    "Bookmark": "Bookmark",
    "☆ Bookmark": "☆ Bookmark",
    "★ Tersimpan": "★ Saved",
    "Bab ini membahas tentang apa?": "What is this chapter about?",
    "Kunjungi Website Resmi SDSS": "Visit the Official SDSS Website",
    "Sumber & Video Pilihan": "Featured Sources & Videos",
    "Bacaan lanjutan": "Further Reading",
    "Tidak ada akun yang cocok.": "No matching accounts found.",
    "Belum ada buku yang cocok dengan pencarianmu di ruangan ini.": "No books match your search in this room.",
    "Catatan Pembaca:": "Reader's Note:",
    "Perpustakaan Buku Astronomy · Tersedia offline di Web & Aplikasi": "Astronomy Book Library · Available offline on Web & App",
    "Semua Negara": "All Countries",
    "Semua Wilayah": "All Regions",
  };

  const EN_PATTERNS = [
    [new RegExp("^Waktu simulasi: (.+) tahun$"), "Simulation time: $1 years"],
    [new RegExp("^Lanjutkan · Level (\\\\d+)$"), "Continue · Level $1"],
    [new RegExp("^(\\\\d+) / (\\\\d+) selesai$"), "$1 / $2 completed"],
    [new RegExp("^(\\\\d+) hari$"), "$1 days"],
    [new RegExp("^Streak (\\\\d+) hari$"), "Streak $1 days"],
    [new RegExp("^(\\\\d+) koin$"), "$1 coins"],
    [new RegExp("^(\\\\d+) bintang$"), "$1 stars"],
    [new RegExp("^❤️ (\\\\d+)/5 nyawa$"), "❤️ $1/5 lives"],
    [new RegExp("^❤️ (\\\\d+) nyawa$"), "❤️ $1 lives"],
    [new RegExp("^GRATIS \\\\(0 koin\\\\)$"), "FREE (0 coins)"],
    [new RegExp("^Update baru tersedia! \\\\((.+)\\\\)$"), "New update available! ($1)"],
    [new RegExp("^Astronomy berhasil diperbarui!$"), "Astronomy updated successfully!"],
    [new RegExp("^(\\\\d+) / 300 XP menuju level pemain berikutnya$"), "$1 / 300 XP to next player level"],
    [new RegExp("^(\\\\d+) Buku Utama$"), "$1 Featured Books"],
    [new RegExp("^(\\\\d+) Buku Astronomi$"), "$1 Astronomy Books"],
    [new RegExp("^(\\\\d+) Buku$"), "$1 Books"],
    [new RegExp("^Bab (\\\\d+) dari (\\\\d+)$"), "Chapter $1 of $2"],
    [new RegExp("^Bab (\\\\d+) / (\\\\d+)$"), "Chapter $1 / $2"],
    [new RegExp("^Bab (\\\\d+)$"), "Chapter $1"],
    [new RegExp("^Bab (\\\\d+) · Proyek$"), "Chapter $1 · Project"],
    [new RegExp("^Progres baca: (\\\\d+) dari (\\\\d+) bab$"), "Reading progress: $1 of $2 chapters"],
    [new RegExp("^Intisari Bab (\\\\d+)$"), "Chapter $1 Takeaways"],
    [new RegExp("^(\\\\d+) Soal$"), "$1 Questions"],
    [new RegExp("^Kuis Pemahaman \\\\((\\\\d+) Soal\\\\)$"), "Comprehension Quiz ($1 Questions)"],
    [new RegExp("^← Kembali ke Bab (\\\\d+)$"), "← Back to Chapter $1"],
    [new RegExp("^Penulis: (.+) · (\\\\d+) Bab \\\\+ Kuis$"), "Author: $1 · $2 Chapters + Quiz"],
    [new RegExp("^(\\\\d+) akun · (\\\\d+) Admin · (\\\\d+) Member$"), "$1 accounts · $2 Admin · $3 Members"],
    [new RegExp("^Skor saat ini: (\\\\d+) / (\\\\d+) benar \\\\((\\\\d+)/(\\\\d+) terjawab\\\\)$"), "Current score: $1 / $2 correct ($3/$4 answered)"],
    [new RegExp("^(\\\\d+) / (\\\\d+) ditemukan$"), "$1 / $2 discovered"],
    [new RegExp("^(\\\\d+)/(\\\\d+) ditemukan$"), "$1/$2 discovered"],
    [new RegExp("^(\\\\d+)/(\\\\d+) terbuka$"), "$1/$2 unlocked"],
  ];

  const EN_CACHE_KEY = "astronomy_en_cache_v1";
  const MAX_LOCAL_CACHE = 1800;
  const enCache = new Map();
  try {
    const rawCache = localStorage.getItem(EN_CACHE_KEY);
    if (rawCache) {
      const parsed = JSON.parse(rawCache);
      if (parsed && typeof parsed === "object") {
        Object.entries(parsed).forEach(([k, v]) => {
          if (typeof k === "string" && typeof v === "string") enCache.set(k, v);
        });
      }
    }
  } catch {}

  let cacheSaveTimer = null;
  const scheduleSaveCache = () => {
    if (cacheSaveTimer) return;
    cacheSaveTimer = setTimeout(() => {
      cacheSaveTimer = null;
      try {
        const entries = Array.from(enCache.entries());
        const sliced = entries.length > MAX_LOCAL_CACHE ? entries.slice(entries.length - MAX_LOCAL_CACHE) : entries;
        const obj = {};
        for (let i = 0; i < sliced.length; i++) obj[sliced[i][0]] = sliced[i][1];
        localStorage.setItem(EN_CACHE_KEY, JSON.stringify(obj));
      } catch {}
    }, 600);
  };

  const SKIP_EXACT = new Set([
    "ID", "EN", "AU", "XP", "MJD", "Plate", "Fiber ID", "SDSS", "NASA", "MAST",
    "ESA Gaia", "IAU", "JWST", "LIGO", "ISS", "ASTRONOMY", "ASTRONOMY PROJECT",
    "COSMIC QUEST", "SPACE EXPLORER", "Welcome", "Solar System", "Cosmic Quest",
    "Galaxy Strike", "Create Account", "Download App", "Admin", "ADMIN",
    "MEMBER", "OWNER · ADMIN", "Zoom", "Light", "Dark", "Python", "SQL", "FITS",
    "A−", "A+", "Q", "×", "✕", "✓", "★", "☆", "→", "←", "↗", "🔇", "🔊",
  ]);

  const shouldSkipElement = (el) => {
    if (!el) return true;
    const tag = el.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT" || tag === "TEXTAREA" || tag === "CODE" || tag === "PRE") {
      return true;
    }
    if (el.closest) {
      if (
        el.closest("#lang-dialog") ||
        el.closest("#lang-open-btn") ||
        el.closest(".book-cover") ||
        el.closest(".voucher-art") ||
        el.closest("#account-open-name") ||
        el.closest("#account-name") ||
        el.closest("#account-username") ||
        el.closest(".admin-member-info strong") ||
        el.closest(".admin-member-info small") ||
        el.closest(".member-meta strong") ||
        el.closest(".member-meta small") ||
        el.closest("[data-no-translate]")
      ) {
        return true;
      }
    }
    return false;
  };

  const needsAutoTranslate = (trimmed) => {
    if (!trimmed || trimmed.length < 2 || trimmed.length > 1350) return false;
    if (SKIP_EXACT.has(trimmed)) return false;
    if (!/[A-Za-zÀ-ÿ]/.test(trimmed)) return false;
    if (/^https?:\\/\\//i.test(trimmed)) return false;
    if (/^\\S+@\\S+\\.\\S+$/.test(trimmed)) return false;
    if (/^[\\d.,+\\-×÷=≈∝√^°′″%()\\s:\\/·–—]+(km|km\\/s|AU|K|Å|nm|Mpc|ly|th|M☉|g\\/cm³|m\\/s|s|h|j|m|d|c|Hz)?$/i.test(trimmed)) return false;
    if (/^v\\d+(\\.\\d+)+$/i.test(trimmed)) return false;
    if (/^@\\S+$/.test(trimmed)) return false;
    return true;
  };

  const origTextMap = new WeakMap();
  const origAttrMap = new WeakMap();
  const origDocTitle = document.title;
  const pendingSet = new Set();
  const failedSet = new Set();
  let langGen = 0;
  let inFlightCount = 0;
  let currentLang = "id";
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "en" || saved === "id") currentLang = saved;
  } catch {}

  const replaceTrimmed = (raw, replacement) => {
    const leadMatch = raw.match(/^\\s*/);
    const trailMatch = raw.match(/\\s*$/);
    const lead = leadMatch ? leadMatch[0] : "";
    const trail = trailMatch ? trailMatch[0] : "";
    return lead + replacement + trail;
  };

  const translateInstant = (raw, lang) => {
    if (lang !== "en") return { text: raw, resolved: true };
    const trimmed = raw.trim();
    if (!trimmed) return { text: raw, resolved: true };
    if (Object.prototype.hasOwnProperty.call(EN_EXACT, trimmed)) {
      return { text: replaceTrimmed(raw, EN_EXACT[trimmed]), resolved: true };
    }
    for (let i = 0; i < EN_PATTERNS.length; i++) {
      if (EN_PATTERNS[i][0].test(trimmed)) {
        return { text: replaceTrimmed(raw, trimmed.replace(EN_PATTERNS[i][0], EN_PATTERNS[i][1])), resolved: true };
      }
    }
    if (enCache.has(trimmed)) {
      return { text: replaceTrimmed(raw, enCache.get(trimmed)), resolved: true };
    }
    return { text: raw, resolved: false };
  };

  const syncLangBadge = () => {
    codeSpan.textContent = currentLang === "en"
      ? (inFlightCount > 0 ? "EN…" : "EN")
      : "ID";
  };

  const queueAutoTranslate = (strings, gen) => {
    if (currentLang !== "en" || !strings.length || navigator.onLine === false) return;
    const toFetch = [];
    for (let i = 0; i < strings.length; i++) {
      const s = strings[i];
      if (!enCache.has(s) && !pendingSet.has(s) && !failedSet.has(s)) {
        pendingSet.add(s);
        toFetch.push(s);
      }
    }
    if (!toFetch.length) return;

    const batches = [];
    for (let i = 0; i < toFetch.length; i += 32) {
      batches.push(toFetch.slice(i, i + 32));
    }

    let cursor = 0;
    const runWorker = async () => {
      while (cursor < batches.length) {
        if (gen !== langGen || currentLang !== "en") return;
        const batch = batches[cursor++];
        inFlightCount += 1;
        syncLangBadge();
        try {
          const res = await fetch("/api/translate", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ texts: batch }),
          });
          if (res.ok) {
            const data = await res.json();
            const map = data && data.translations && typeof data.translations === "object" ? data.translations : {};
            let gotAny = false;
            for (let j = 0; j < batch.length; j++) {
              const orig = batch[j];
              pendingSet.delete(orig);
              if (typeof map[orig] === "string" && map[orig].trim()) {
                enCache.set(orig, map[orig].trim());
                gotAny = true;
              } else {
                failedSet.add(orig);
              }
            }
            if (gotAny) {
              scheduleSaveCache();
              if (gen === langGen && currentLang === "en") {
                applyLanguage(document.body, false);
              }
            }
          } else {
            batch.forEach((orig) => { pendingSet.delete(orig); failedSet.add(orig); });
          }
        } catch {
          batch.forEach((orig) => pendingSet.delete(orig));
        } finally {
          inFlightCount = Math.max(0, inFlightCount - 1);
          syncLangBadge();
        }
      }
    };

    const workers = Math.min(2, batches.length);
    for (let w = 0; w < workers; w++) runWorker();
  };

  let applying = false;
  const applyLanguage = (root, allowRemote = true) => {
    if (applying) return;
    applying = true;
    const missingVisible = [];
    const missingHidden = [];
    const missingSeen = new Set();
    try {
      document.documentElement.lang = currentLang;
      syncLangBadge();
      titleEl.textContent = currentLang === "en" ? "Language Settings" : "Pengaturan Bahasa";
      descEl.textContent = currentLang === "en"
        ? "Choose the display language for Astronomy web & app."
        : "Pilih bahasa tampilan aplikasi & web Astronomy.";
      document.querySelectorAll("[data-set-lang]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.setLang === currentLang);
      });

      if (origDocTitle) {
        if (currentLang === "id") {
          if (document.title !== origDocTitle) document.title = origDocTitle;
        } else {
          const titleRes = translateInstant(origDocTitle, "en");
          if (titleRes.resolved) {
            if (document.title !== titleRes.text) document.title = titleRes.text;
          } else if (allowRemote && needsAutoTranslate(origDocTitle.trim())) {
            missingVisible.push(origDocTitle.trim());
            missingSeen.add(origDocTitle.trim());
          }
        }
      }

      const targetRoot = root || document.body;
      if (!targetRoot) return;
      const walker = document.createTreeWalker(targetRoot, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        const parent = node.parentElement;
        if (shouldSkipElement(parent)) continue;
        const val = node.nodeValue || "";
        if (!origTextMap.has(node)) {
          origTextMap.set(node, val);
        } else {
          const prevOrig = origTextMap.get(node);
          const expectedEn = translateInstant(prevOrig, "en").text;
          if (val !== prevOrig && val !== expectedEn) {
            origTextMap.set(node, val);
          }
        }
        const baseText = origTextMap.get(node);
        const res = translateInstant(baseText, currentLang);
        if (node.nodeValue !== res.text) {
          node.nodeValue = res.text;
        }
        if (currentLang === "en" && allowRemote && !res.resolved) {
          const trimmed = baseText.trim();
          if (needsAutoTranslate(trimmed) && !missingSeen.has(trimmed)) {
            missingSeen.add(trimmed);
            const isHidden = parent.hidden || (parent.closest && parent.closest("[hidden]"));
            if (isHidden) missingHidden.push(trimmed);
            else missingVisible.push(trimmed);
          }
        }
      }

      const inputs = targetRoot.querySelectorAll ? targetRoot.querySelectorAll("input[placeholder]") : [];
      inputs.forEach((inp) => {
        if (!origAttrMap.has(inp)) origAttrMap.set(inp, inp.getAttribute("placeholder") || "");
        const origPh = origAttrMap.get(inp);
        if (currentLang === "id") {
          if (inp.getAttribute("placeholder") !== origPh) inp.setAttribute("placeholder", origPh);
          return;
        }
        let nextPh = origPh
          .replace("Masukkan kode redeem…", "Enter redeem code…")
          .replace("Cari nama atau username/gmail…", "Search name or username/email…")
          .replace("Email atau nama pengguna", "Email or username")
          .replace("Minimal 8 karakter", "Minimum 8 characters")
          .replace("Nama yang ditampilkan", "Display name")
          .replace("Tulis nama akunmu", "Enter your display name")
          .replace("Contoh: Melanggar aturan…", "Example: Rule violation…")
          .replace("Cari bab atau topik…", "Search chapters or topics…")
          .replace("Cari judul atau penulis buku…", "Search book title or author…")
          .replace("Cari negara (mis. Russia, Jepang, USA) atau nama kampus…", "Search country (e.g. Russia, Japan, USA) or university…");
        if (nextPh === origPh) {
          const phRes = translateInstant(origPh, "en");
          if (phRes.resolved) {
            nextPh = phRes.text;
          } else if (allowRemote && needsAutoTranslate(origPh.trim()) && !missingSeen.has(origPh.trim())) {
            missingSeen.add(origPh.trim());
            missingVisible.push(origPh.trim());
          }
        }
        if (inp.getAttribute("placeholder") !== nextPh) {
          inp.setAttribute("placeholder", nextPh);
        }
      });
    } finally {
      applying = false;
    }

    if (currentLang === "en" && allowRemote) {
      const prioritized = missingVisible.concat(missingHidden);
      if (prioritized.length) {
        queueAutoTranslate(prioritized, langGen);
      }
    }
  };

  let moTimer = null;
  const observer = new MutationObserver(() => {
    if (applying || currentLang === "id") return;
    if (moTimer) clearTimeout(moTimer);
    moTimer = setTimeout(() => applyLanguage(document.body, true), 60);
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });

  openBtn.addEventListener("click", () => {
    applyLanguage(document.body, true);
    if (!dialog.open) dialog.showModal();
  });
  if (closeBtn) closeBtn.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  document.querySelectorAll("[data-set-lang]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.setLang === "en" ? "en" : "id";
      currentLang = next;
      langGen += 1;
      inFlightCount = 0;
      pendingSet.clear();
      try { localStorage.setItem(LANG_KEY, currentLang); } catch {}
      applyLanguage(document.body, true);
      dialog.close();
    });
  });

  applyLanguage(document.body, true);
})();
</script>`;

const GLOBAL_HOME_BUTTON = `
<style id="global-home-btn-style">
  #global-home-btn {
    position: fixed;
    top: 16px;
    right: 16px;
    z-index: 9998;
    width: 42px;
    height: 42px;
    display: grid;
    place-items: center;
    border: 1px solid #3c5273;
    border-radius: 50%;
    background: rgba(16, 28, 49, 0.92);
    color: #dbeaff;
    text-decoration: none;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.42);
    backdrop-filter: blur(8px);
    transition: background .16s ease, border-color .16s ease, color .16s ease, transform .16s ease;
  }
  #global-home-btn:hover {
    background: #1d3152;
    border-color: #79b8ff;
    color: #ffffff;
    transform: translateY(-1px);
  }
  #global-home-btn:focus-visible {
    outline: 2px solid #79b8ff;
    outline-offset: 2px;
  }
  #global-home-btn svg {
    width: 20px;
    height: 20px;
    display: block;
  }
  html[data-theme="light"] #global-home-btn {
    border-color: #b1bfd0;
    background: rgba(237, 243, 250, 0.94);
    color: #1b2940;
    box-shadow: 0 6px 18px rgba(45, 70, 105, 0.16);
  }
  html[data-theme="light"] #global-home-btn:hover {
    background: #dde9f5;
    border-color: #6b97bd;
    color: #0f1b2e;
  }
  body.page-game .topbar {
    padding-right: 76px !important;
  }
  @media (max-width: 1700px) {
    body:not(.page-welcome):not(.page-game) .topbar,
    body.page-solar header,
    body.page-galaxy-strike .head {
      padding-right: 64px;
    }
  }
  @media (max-width: 600px) {
    #global-home-btn { top: 10px; right: 10px; width: 38px; height: 38px; }
    #global-home-btn svg { width: 18px; height: 18px; }
    body.page-game .topbar {
      padding-right: 54px !important;
    }
    body:not(.page-welcome):not(.page-game) .topbar,
    body.page-solar header,
    body.page-galaxy-strike .head {
      padding-right: 52px;
    }
  }
</style>
<a id="global-home-btn" href="/" aria-label="Kembali ke Beranda" title="Kembali ke Beranda">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M3 10.5 12 3l9 7.5" />
    <path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5" />
  </svg>
</a>`;

export function renderHtmlPage(pageName: PageName): Response {
  let html = htmlCache.get(pageName);
  if (!html || process.env.NODE_ENV !== "production") {
    const pageHtml = loadTemplate(path.join("pages", `${pageName}.html`));
    const accountWidget = loadTemplate(path.join("widgets", "account.html"));
    const musicWidget = loadTemplate(path.join("widgets", "music.html"));
    const homeButton = pageName === "welcome" ? "" : GLOBAL_HOME_BUTTON;
    html = pageHtml
      .replace(
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
      )
      .replace("<head>", `<head>${SHARED_HEAD_TAGS}`)
      .replace("<body>", `<body class="page-${pageName}">${homeButton}`)
      .replace(
        "</body>",
        `${accountWidget}${musicWidget}${MOBILE_LANDSCAPE_FULLSCREEN_SCRIPT}\n</body>`
      );
    if (process.env.NODE_ENV === "production") {
      htmlCache.set(pageName, html);
    }
  }
  return new Response(html, {
    status: 200,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
    },
  });
}
