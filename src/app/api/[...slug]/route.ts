import * as accountHandler from "@/lib/api/account";
import * as accountPhotoHandler from "@/lib/api/account-photo";
import * as accountProfileHandler from "@/lib/api/account-profile";
import * as adminCreatorHandler from "@/lib/api/admin-creator";
import * as adminMemberPhotoHandler from "@/lib/api/admin-member-photo";
import * as adminMembersHandler from "@/lib/api/admin-members";
import * as adminModerateHandler from "@/lib/api/admin-moderate";
import * as adminRoleHandler from "@/lib/api/admin-role";
import * as authLoginHandler from "@/lib/api/auth-login";
import * as authLogoutHandler from "@/lib/api/auth-logout";
import * as authRegisterHandler from "@/lib/api/auth-register";
import * as downloadAppHandler from "@/lib/api/download-app";
import * as musicHandler from "@/lib/api/music";
import * as musicIdHandler from "@/lib/api/music-id";
import * as progressHandler from "@/lib/api/progress";
import * as sdssDownloadHandler from "@/lib/api/sdss-download";
import * as sdssSpectrumHandler from "@/lib/api/sdss-spectrum";
import * as translateHandler from "@/lib/api/translate";
import * as versionHandler from "@/lib/api/version";
import { jsonResponse } from "@/lib/storage";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type RouteContext = { params: Promise<{ slug: string[] }> };

export async function GET(request: Request, context: RouteContext) {
  const { slug } = await context.params;
  const route = slug.join("/");

  if (route === "account") return accountHandler.GET(request);
  if (route === "account/photo") return accountPhotoHandler.GET(request);
  if (route === "admin/creator") return adminCreatorHandler.GET_INFO(request);
  if (route === "admin/creator/photo") return adminCreatorHandler.GET_PHOTO(request);
  if (route === "admin/members") return adminMembersHandler.GET(request);
  if (slug.length === 4 && slug[0] === "admin" && slug[1] === "members" && slug[3] === "photo") {
    return adminMemberPhotoHandler.GET(request, { params: Promise.resolve({ id: slug[2] }) });
  }
  if (route === "progress") return progressHandler.GET(request);
  if (route === "music") return musicHandler.GET(request);
  if (slug.length === 2 && slug[0] === "music") {
    return musicIdHandler.GET(request, { params: Promise.resolve({ id: slug[1] }) });
  }
  if (route === "version") return versionHandler.GET();
  if (route === "download-app") return downloadAppHandler.GET();
  if (route === "sdss/spectrum") return sdssSpectrumHandler.GET(request);
  if (route === "sdss/download") return sdssDownloadHandler.GET();

  return jsonResponse(404, { error: "Endpoint tidak ditemukan." });
}

export async function POST(request: Request, context: RouteContext) {
  const { slug } = await context.params;
  const route = slug.join("/");

  if (route === "account/profile") return accountProfileHandler.POST(request);
  if (route === "account/photo") return accountPhotoHandler.POST(request);
  if (route === "auth/login") return authLoginHandler.POST(request);
  if (route === "auth/register") return authRegisterHandler.POST(request);
  if (route === "auth/logout") return authLogoutHandler.POST(request);
  if (route === "admin/members/role") return adminRoleHandler.POST(request);
  if (route === "admin/members/moderate") return adminModerateHandler.POST(request);
  if (route === "progress") return progressHandler.POST(request);
  if (route === "music") return musicHandler.POST(request);
  if (route === "translate") return translateHandler.POST(request);

  return jsonResponse(404, { error: "Endpoint tidak ditemukan." });
}

export async function DELETE(request: Request, context: RouteContext) {
  const { slug } = await context.params;
  if (slug.length === 2 && slug[0] === "music") {
    return musicIdHandler.DELETE(request, { params: Promise.resolve({ id: slug[1] }) });
  }
  return jsonResponse(404, { error: "Endpoint tidak ditemukan." });
}
