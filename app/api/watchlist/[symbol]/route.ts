import { proxyToBackend } from "@/lib/api-proxy";

type RouteContext = {
  params: Promise<{ symbol: string }>;
};

export async function DELETE(_request: Request, context: RouteContext) {
  const params = await context.params;
  return proxyToBackend(`/api/watchlist/${encodeURIComponent(params.symbol)}`, {
    method: "DELETE",
  });
}
