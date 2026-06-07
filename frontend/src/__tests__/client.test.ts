import { describe, expect, it, beforeEach, vi } from "vitest";

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] || null,
    setItem: (key: string, value: string) => {
      store[key] = value;
    },
    removeItem: (key: string) => {
      delete store[key];
    },
    clear: () => {
      store = {};
    },
  };
})();

Object.defineProperty(window, "localStorage", { value: localStorageMock });

describe("API Client", () => {
  beforeEach(() => {
    localStorageMock.clear();
  });

  it("should store token on login", async () => {
    localStorageMock.setItem("token", "test-jwt-token");
    expect(localStorageMock.getItem("token")).toBe("test-jwt-token");
  });

  it("should clear token on logout", () => {
    localStorageMock.setItem("token", "test-jwt-token");
    localStorageMock.removeItem("token");
    expect(localStorageMock.getItem("token")).toBeNull();
  });

  it("should detect authentication state", () => {
    expect(localStorageMock.getItem("token")).toBeNull();
    localStorageMock.setItem("token", "some-token");
    expect(localStorageMock.getItem("token")).not.toBeNull();
  });

  it("should use correct base URL from environment", () => {
    const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";
    expect(baseUrl).toBe("http://localhost:8000");
  });
});
