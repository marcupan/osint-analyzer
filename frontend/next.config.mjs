/** @type {import('next').NextConfig} */
const nextConfig = {
    // Emit a minimal standalone server for a small Docker runtime image.
    output: "standalone",
};

export default nextConfig;
