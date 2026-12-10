import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  outputFileTracingIncludes: {
    "/**": ["./src/templates/**/*", "./data/**/*"],
  },
};

export default nextConfig;
