import type { NextConfig } from "next";

// Read at build time. A missing value on Vercel would silently point at localhost.
const backend = process.env.BACKEND_URL ?? (process.env.VERCEL ? undefined : "http://127.0.0.1:8000");
if (!backend) throw new Error("Set BACKEND_URL to the address of the FastAPI service.");

const config: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend.replace(/\/$/, "")}/api/:path*` }];
  },
};

export default config;
