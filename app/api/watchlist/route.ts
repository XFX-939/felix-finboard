import { proxyToBackend } from "@/lib/api-proxy";

export async function GET() {
  return proxyToBackend("/api/watchlist");
}

export async function POST(request: Request) {
  return proxyToBackend("/api/watchlist", {
    method: "POST",
    body: await request.text(),
  });
}
