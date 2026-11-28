import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The game is fully client-side, so it ships as static files on Cloudflare Workers.
  output: "export",
  agentRules: false,
};

export default nextConfig;
