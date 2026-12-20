import {
  clearSessionCookie,
  formatModerationMessage,
  getAuthenticatedUser,
  getSessionModeration,
  getSessionToken,
  getSignedSessionPayload,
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
    try {
      const moderation = await getSessionModeration(request);
      if (moderation) {
        return jsonResponse(
          200,
          {
            authenticated: false,
            blocked: true,
            moderation,
            message: formatModerationMessage(moderation),
          },
          { "Set-Cookie": clearSessionCookie(request) }
        );
      }
    } catch {
      // Fall through to unauthenticated response
    }
    return jsonResponse(200, { authenticated: false });
  }

  const { userId, user } = authenticated;
  const rawToken = getSessionToken(request);
  const signedPayload = getSignedSessionPayload(request);
  const needsCookieRefresh = Boolean(
    rawToken &&
      (!rawToken.startsWith("v1.") ||
        !signedPayload ||
        signedPayload.rl !== user.role ||
        signedPayload.nm !== user.name)
  );
  let extraHeaders: Record<string, string> | undefined;
  if (needsCookieRefresh) {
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
