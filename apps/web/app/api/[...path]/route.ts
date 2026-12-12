import { NextRequest } from "next/server";
import { timingSafeEqual } from "node:crypto";
export const dynamic = "force-dynamic";
type Context = { params: Promise<{ path: string[] }> };
const writable =
  /^(service\/enroll|simulator\/(start|stop|advance|snapshot|disconnect|reconnect|scenario)|billing\/(close-period|reconcile|finalize|verify))$/;
async function proxy(req: NextRequest, ctx: Context) {
  const path = (await ctx.params).path.join("/");
  if (
    !/^[a-zA-Z0-9/-]+$/.test(path) ||
    path.includes("//") ||
    path.startsWith("webhooks/")
  )
    return new Response(null, { status: 404 });
  const headers: Record<string, string> = {};
  if (req.method === "POST") {
    const origin = req.headers.get("origin");
    const host = req.headers.get("host");
    let originHost = "";
    try {
      originHost = origin ? new URL(origin).host : "";
    } catch {
      originHost = "";
    }
    if (
      !origin ||
      !host ||
      originHost !== host ||
      (!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host) && origin !== process.env.PUBLIC_ORIGIN) ||
      !writable.test(path)
    )
      return Response.json(
        { detail: "This action requires the local operator console." },
        { status: 403 },
      );
    if (origin === process.env.PUBLIC_ORIGIN && path !== "billing/verify") {
      const password = process.env.ODO_OPERATOR_PASSWORD;
      const expected = Buffer.from("Basic " + Buffer.from("operator:" + password).toString("base64"));
      const actual = Buffer.from(req.headers.get("authorization") || "");
      if (!password || actual.length !== expected.length || !timingSafeEqual(actual, expected))
        return Response.json(
          { detail: "Sign in with the showcase operator credentials to use this control." },
          { status: 401 },
        );
    }
    headers.Authorization = "Bearer " + process.env.ODO_TOKEN;
    headers["Content-Type"] = "application/json";
  }
  try {
    const upstream = await fetch(
      (process.env.INTERNAL_API_URL || "http://api:8000") + "/api/" + path + req.nextUrl.search,
      {
        method: req.method,
        headers,
        body: req.method === "POST" ? await req.text() : undefined,
        cache: "no-store",
      },
    );
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return Response.json(
      { detail: "API unavailable. Check Docker Compose." },
      { status: 503 },
    );
  }
}
export const GET = proxy;
export const POST = proxy;
