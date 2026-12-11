import {
  getAuthenticatedUser,
  getSessionToken,
  issueSessionCookie,
  readAccountStore,
  withAccountLock,
} from "@/lib/auth";
import { jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  let authenticated;
  try {
    authenticated = await getAuthenticatedUser(request);
  } catch (error) {
    return jsonResponse(500, {
      error: error instanceof Error ? error.message : String(error),
    });
  }

  if (!authenticated) {
    return jsonResponse(200, { authenticated: false });
  }

  const { userId, user } = authenticated;
  const rawToken = getSessionToken(request);
  let extraHeaders: Record<string, string> | undefined;
  if (rawToken && !rawToken.startsWith("v1.")) {
    try {
      const upgradedCookie = await withAccountLock(async () => {
        const store = await readAccountStore();
        return issueSessionCookie(store, userId, request, {
          username: user.username,
          name: user.name,
          photo: user.photo ?? null,
          role: user.role,
        });
      });
      extraHeaders = { "Set-Cookie": upgradedCookie };
    } catch {
      // Ignore upgrade error and still return authenticated user
    }
  }

  return jsonResponse(
    200,
    {
      authenticated: true,
      user: {
        id: userId,
        name: user.name,
        username: user.username,
        role: user.role,
        isOwner: user.isOwner,
        photo: Boolean(user.photo),
      },
    },
    extraHeaders
  );
}
