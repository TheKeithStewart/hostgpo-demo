/** @type {import('next').NextConfig} */
const nextConfig = {
  // Allow product images from CB2, Rugs USA, and Shopify CDNs
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "cb2.scene7.com" },
      { protocol: "https", hostname: "cdn.rugsusa.com" },
      { protocol: "https", hostname: "cdn.shopify.com" },
      { protocol: "https", hostname: "picsum.photos" },
      { protocol: "https", hostname: "fastly.picsum.photos" },
    ],
  },
};

export default nextConfig;
