import { renderHtmlPage } from "@/lib/pages";

export const runtime = "nodejs";
export const dynamic = "force-static";

export function GET() {
  return renderHtmlPage("galaxy-strike");
}
