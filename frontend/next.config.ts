import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Development only: lets Next.js serve _next assets cleanly when you open
  // the app through a LAN IP such as http://172.16.x.x:3000.
  allowedDevOrigins: [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://172.16.126.44:3000',
  ],
};

export default nextConfig;
