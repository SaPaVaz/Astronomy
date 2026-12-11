import fs from "node:fs";
import path from "node:path";

const TEMPLATES_DIR = path.join(process.cwd(), "src", "templates");

export type PageName =
  | "welcome"
  | "solar"
  | "learn"
  | "formulas"
  | "lessons"
  | "game"
  | "galaxy-strike"
  | "satellite";

const htmlCache = new Map<PageName, string>();

function loadTemplate(relativePath: string): string {
  return fs.readFileSync(path.join(TEMPLATES_DIR, relativePath), "utf-8");
}

const SHARED_HEAD_TAGS = `
  <link rel="manifest" href="/manifest.json">
  <meta name="theme-color" content="#050916">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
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
    @media (min-width: 561px) {
      body.page-welcome #account-open {
        left: 18px;
        top: 18px;
        bottom: auto;
      }
      body.page-welcome #ambient-sound {
        right: 18px;
        top: 18px;
        bottom: auto;
      }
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
