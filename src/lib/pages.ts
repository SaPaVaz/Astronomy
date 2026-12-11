import fs from "node:fs";
import path from "node:path";

const TEMPLATES_DIR = path.join(process.cwd(), "src", "templates");

export type PageName =
  | "welcome"
  | "solar"
  | "learn"
  | "lessons"
  | "game"
  | "galaxy-strike"
  | "satellite";

const htmlCache = new Map<PageName, string>();

function loadTemplate(relativePath: string): string {
  return fs.readFileSync(path.join(TEMPLATES_DIR, relativePath), "utf-8");
}

export function renderHtmlPage(pageName: PageName): Response {
  let html = htmlCache.get(pageName);
  if (!html || process.env.NODE_ENV !== "production") {
    const pageHtml = loadTemplate(path.join("pages", `${pageName}.html`));
    const accountWidget = loadTemplate(path.join("widgets", "account.html"));
    const musicWidget = loadTemplate(path.join("widgets", "music.html"));
    const sharedResponsiveCss = `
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
</style>`;
    html = pageHtml
      .replace("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">", "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">")
      .replace("<head>", `<head>${sharedResponsiveCss}`)
      .replace("<body>", `<body class="page-${pageName}">`)
      .replace("</body>", `${accountWidget}${musicWidget}\n</body>`);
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
