import type { NextConfig } from "next";

const API_BASE = (
  process.env.DATA360_API_BASE ||
  process.env.NEXT_PUBLIC_API_BASE ||
  "http://localhost:8000"
).replace(/\/$/, "");

const nextConfig: NextConfig = {
  eslint: {
    ignoreDuringBuilds: true,
  },
  async rewrites() {
    return [{ source: "/d360-api/:path*", destination: `${API_BASE}/api/:path*` }];
  },
};

export default nextConfig;
