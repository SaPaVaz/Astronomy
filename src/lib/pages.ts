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
    html = pageHtml.replace("</body>", `${accountWidget}${musicWidget}\n</body>`);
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
