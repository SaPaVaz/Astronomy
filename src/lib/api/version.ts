import { getCloudKvStatus } from "@/lib/cloud-kv";
import { APP_RELEASE_NOTE, APP_VERSION } from "@/lib/version";

export async function GET() {
  const kv = getCloudKvStatus();
  return new Response(
    JSON.stringify({
      version: APP_VERSION,
      note: APP_RELEASE_NOTE,
      cloudDb: kv.enabled,
    }),
    {
      status: 200,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
      },
    }
  );
}
