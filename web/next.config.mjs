/** The API runs on the Python backend. The app proxies /api to it, so the phone only needs one address. */
const api = process.env.CLIPPING_API_URL || "http://127.0.0.1:8787";

export default {
  // A second build can live beside the dev one (for measuring a production build without disturbing the running dev server).
  distDir: process.env.NEXT_DIST_DIR || ".next",
  reactStrictMode: true,
  // The phone reaches the laptop through Tailscale (https://<laptop>.<tailnet>.ts.net).
  allowedDevOrigins: ["*.ts.net", "*.trycloudflare.com"],
  // Phone uploads are proxied through /api when the app is opened through Tailscale or a tunnel.
  // Reading a brief calls the model once per page it finds, which takes minutes: the default 30 s proxy limit cut it with "socket hang up" (a 500 in the app).
  experimental: { optimizePackageImports: ["@mantine/core", "@mantine/hooks", "@mantine/notifications", "@tabler/icons-react"], proxyClientMaxBodySize: "2gb", proxyTimeout: 300_000 },
  // Old addresses keep working: one address per screen.
  async redirects() {
    return [
      { source: "/more", destination: "/profile", permanent: true },
      { source: "/more/add", destination: "/new", permanent: true },
      { source: "/more/alerts", destination: "/alerts", permanent: true },
      { source: "/more/ledger", destination: "/ledger", permanent: true },
      { source: "/more/settings", destination: "/settings", permanent: true },
      { source: "/more/review-later", destination: "/review?view=saved", permanent: true },
      { source: "/feed", destination: "/review", permanent: true },
      // The Library, the Posting queue and Review later were screens of their own; their clips are filters of Videos now.
      { source: "/library", destination: "/review?view=accepted", permanent: true },
      { source: "/queue", destination: "/review?view=accepted", permanent: true },
      { source: "/review-later", destination: "/review?view=saved", permanent: true },
    ];
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
  async headers() {
    return [{ source: "/sw.js", headers: [{ key: "Cache-Control", value: "no-cache" }, { key: "Service-Worker-Allowed", value: "/" }] }];
  },
};
