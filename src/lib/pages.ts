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
  | "game"
  | "streak"
  | "galaxy-strike"
  | "satellite";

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
    #pwa-install-toast {
      position: fixed;
      top: max(62px, calc(env(safe-area-inset-top) + 52px));
      right: 16px;
      z-index: 10003;
      max-width: min(360px, calc(100vw - 32px));
      padding: 11px 14px;
      border: 1px solid #3ca6ff;
      border-radius: 14px;
      background: rgba(9, 20, 42, 0.96);
      color: #eef6ff;
      font: 500 13px/1.5 "Segoe UI", sans-serif;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
      backdrop-filter: blur(10px);
      cursor: pointer;
    }
    #pwa-install-toast[hidden] { display: none !important; }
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
<button id="pwa-install-btn" type="button" hidden aria-label="Download Aplikasi Astronomy untuk HP dan Laptop">
  <img src="/icons/icon-192.png?v=2" alt="">
  <span>Download App</span>
</button>
<div id="pwa-install-toast" hidden role="status"></div>
<script>
(() => {
  window.__astronomyDeferredInstallPrompt = window.__astronomyDeferredInstallPrompt || null;
  const isWelcome = document.body.classList.contains("page-welcome");
  const btn = document.getElementById("pwa-install-btn");
  const toast = document.getElementById("pwa-install-toast");
  let toastTimer = null;
  const showInstallToast = (text) => {
    if (!toast) return;
    toast.textContent = text;
    toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 7500);
  };
  if (toast) {
    toast.addEventListener("click", () => { toast.hidden = true; });
  }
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

  if (btn && isWelcome && !isStandalone) {
    btn.hidden = false;
  }

  window.addEventListener("astronomy-install-ready", () => {
    if (btn && isWelcome && !isStandalone) btn.hidden = false;
  });

  window.addEventListener("appinstalled", () => {
    window.__astronomyDeferredInstallPrompt = null;
    window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
    window.dispatchEvent(new Event("astronomy-installed"));
    if (toast) toast.hidden = true;
  });

  window.__astronomyTriggerDownload = async () => {
    const promptEvent = window.__astronomyDeferredInstallPrompt;
    if (promptEvent) {
      window.__astronomyDeferredInstallPrompt = null;
      try {
        promptEvent.prompt();
        const choice = await promptEvent.userChoice;
        if (choice && choice.outcome === "accepted") {
          window.__astronomyFreshResetPromise = window.__astronomyResetFreshStart(false);
          showInstallToast("Memasang Astronomy… Akun otomatis log out agar mulai dari awal.");
        }
      } catch {}
      return true;
    }
    const ua = navigator.userAgent || "";
    const isIOS = /iPhone|iPad|iPod/i.test(ua);
    const isAndroid = /Android/i.test(ua);
    if (isIOS) {
      showInstallToast("Di iPhone/iPad: ketuk Share (↑) di bawah → Tambahkan ke Layar Utama (Add to Home Screen).");
    } else if (isAndroid) {
      showInstallToast("Ketuk titik tiga (⋮) di pojok kanan atas browser → Install App (jika sudah terpasang, hapus dulu lalu refresh).");
    } else {
      showInstallToast("Klik ikon Install (⊕) di ujung kanan kotak URL di atas, atau buka menu ⋮ → Install Astronomy.");
    }
    return false;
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
</script>`;

export function renderHtmlPage(pageName: PageName): Response {
  let html = htmlCache.get(pageName);
  if (!html || process.env.NODE_ENV !== "production") {
    const pageHtml = loadTemplate(path.join("pages", `${pageName}.html`));
    const accountWidget = loadTemplate(path.join("widgets", "account.html"));
    const musicWidget = loadTemplate(path.join("widgets", "music.html"));
    html = pageHtml
      .replace(
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
      )
      .replace("<head>", `<head>${SHARED_HEAD_TAGS}`)
      .replace("<body>", `<body class="page-${pageName}">`)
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
