import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Standalone output bundles a minimal server + only the deps actually used,
  // so the production Docker image doesn't need node_modules or the source tree.
  output: "standalone",
};

export default nextConfig;
