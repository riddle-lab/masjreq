import { NextResponse, type NextRequest } from "next/server";

function isPublicDemo(): boolean {
  const flag = process.env.DATA360_PUBLIC_DEMO ?? process.env.NEXT_PUBLIC_PUBLIC_DEMO ?? "";
  return flag === "1" || flag.toLowerCase() === "true";
}

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (pathname.startsWith("/d360-api")) return NextResponse.next();
  if (pathname === "/home" || pathname === "/login") return NextResponse.next();
  if (isPublicDemo()) return NextResponse.next();

  // Foundation: allow shell without hard auth gate so local demo always opens.
  // Workstreams can tighten this once JWT verification is restored.
  if (pathname === "/") {
    return NextResponse.redirect(new URL("/home", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\..*).*)"],
};
