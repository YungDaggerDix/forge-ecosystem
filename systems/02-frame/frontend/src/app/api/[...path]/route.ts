import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

async function proxyToBackend(req: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const backendBase = (process.env.INTERNAL_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const query = req.nextUrl.search || "";
  const targetUrl = `${backendBase}/api/${path.join("/")}${query}`;

  const headers = new Headers();
  for (const h of ["content-type", "accept", "user-agent", "x-forge-license"]) {
    const v = req.headers.get(h);
    if (v) headers.set(h, v);
  }

  const hasBody = !["GET", "HEAD"].includes(req.method.toUpperCase());
  const body = hasBody ? await req.arrayBuffer() : undefined;

  try {
    const upstream = await fetch(targetUrl, {
      method: req.method,
      headers,
      body: body && body.byteLength > 0 ? body : undefined,
      cache: "no-store",
    });

    const respHeaders = new Headers();
    for (const h of ["content-type", "content-disposition"]) {
      const val = upstream.headers.get(h);
      if (val) respHeaders.set(h, val);
    }

    return new NextResponse(upstream.body, {
      status: upstream.status,
      statusText: upstream.statusText,
      headers: respHeaders,
    });
  } catch (err) {
    return NextResponse.json(
      { detail: `Upstream Frame API unreachable: ${err instanceof Error ? err.message : String(err)}` },
      { status: 502 }
    );
  }
}

export const GET = proxyToBackend;
export const POST = proxyToBackend;
export const PUT = proxyToBackend;
export const PATCH = proxyToBackend;
export const DELETE = proxyToBackend;
