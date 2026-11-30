import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: [{ find: "@", replacement: path.resolve(import.meta.dirname, ".") }, { find: /^@testing-library\/react$/, replacement: path.resolve(import.meta.dirname, "tests/rtl.tsx") }] },
  test: { environment: "jsdom", setupFiles: ["./tests/setup.ts"], include: ["tests/**/*.test.tsx", "tests/**/*.test.ts"] },
});
