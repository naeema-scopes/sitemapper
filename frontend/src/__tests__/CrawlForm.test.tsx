import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { BrowserRouter } from "react-router-dom";
import CrawlForm from "../components/CrawlForm";

// Mock the API client
vi.mock("../api/client", () => ({
  createCrawlJob: vi.fn().mockResolvedValue({
    id: "test-job-id",
    url: "https://example.com",
    status: "pending",
    max_depth: 3,
    pages_found: 0,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  }),
}));

// Mock react-router-dom navigate
const mockNavigate = vi.fn();
vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual("react-router-dom");
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

describe("CrawlForm", () => {
  it("renders the form with URL input and submit button", () => {
    render(
      <BrowserRouter>
        <CrawlForm />
      </BrowserRouter>
    );

    expect(screen.getByLabelText(/website url/i)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /start crawling/i })
    ).toBeInTheDocument();
  });

  it("renders max depth selector", () => {
    render(
      <BrowserRouter>
        <CrawlForm />
      </BrowserRouter>
    );

    expect(screen.getByLabelText(/max depth/i)).toBeInTheDocument();
  });

  it("allows entering a URL", () => {
    render(
      <BrowserRouter>
        <CrawlForm />
      </BrowserRouter>
    );

    const input = screen.getByLabelText(/website url/i) as HTMLInputElement;
    fireEvent.change(input, { target: { value: "https://example.com" } });
    expect(input.value).toBe("https://example.com");
  });

  it("calls createCrawlJob on form submit", async () => {
    const { createCrawlJob } = await import("../api/client");

    render(
      <BrowserRouter>
        <CrawlForm />
      </BrowserRouter>
    );

    const input = screen.getByLabelText(/website url/i);
    fireEvent.change(input, { target: { value: "https://example.com" } });

    const button = screen.getByRole("button", { name: /start crawling/i });
    fireEvent.click(button);

    // Wait for async operation
    await vi.waitFor(() => {
      expect(createCrawlJob).toHaveBeenCalledWith("https://example.com", 3);
    });
  });
});
