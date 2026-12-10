import { getAuthenticatedUser } from "@/lib/auth";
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
  return jsonResponse(200, {
    authenticated: true,
    user: {
      id: userId,
      name: user.name,
      username: user.username,
      photo: Boolean(user.photo),
    },
  });
}
