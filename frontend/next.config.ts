import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  distDir: process.env.PW_ISOLATED ? ".next/playwright" : ".next",
  reactStrictMode: true,
  devIndicators: false,
  poweredByHeader: false,
};

export default nextConfig;
