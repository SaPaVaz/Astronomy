import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  outputFileTracingIncludes: {
    "/**": ["./src/templates/**/*", "./src/assets/**/*", "./data/**/*"],
  },
};

export default nextConfig;
