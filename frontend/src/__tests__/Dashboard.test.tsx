import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";

// Mock the hooks
const mockCrawlData = {
  job: {
    id: "test-id",
    user_id: "user-1",
    url: "https://example.com",
    status: "completed" as const,
    max_depth: 3,
    pages_found: 10,
    created_at: "2024-01-01T00:00:00Z",
    updated_at: "2024-01-01T00:05:00Z",
  },
  pages: [
    {
      id: "page-1",
      crawl_job_id: "test-id",
      url: "https://example.com",
      title: "Home",
      status_code: 200,
      depth: 0,
      headings: null,
      meta_description: "Test",
      has_alt_tags: true,
      word_count: 100,
      created_at: "2024-01-01T00:00:00Z",
    },
    {
      id: "page-2",
      crawl_job_id: "test-id",
      url: "https://example.com/about",
      title: "About",
      status_code: 200,
      depth: 1,
      headings: null,
      meta_description: null,
      has_alt_tags: false,
      word_count: 50,
      created_at: "2024-01-01T00:00:00Z",
    },
  ],
  graphData: {
    nodes: [
      { id: "page-1", url: "https://example.com", title: "Home", depth: 0, incoming_links: 0 },
      { id: "page-2", url: "https://example.com/about", title: "About", depth: 1, incoming_links: 1 },
    ],
    edges: [
      { source: "page-1", target: "page-2", is_internal: true },
    ],
  },
  seoReport: {
    missing_alt_count: 1,
    broken_link_count: 0,
    pages_without_meta: 1,
    duplicate_titles: [],
    overall_score: 75,
    total_pages: 2,
    total_links: 1,
  },
  loading: false,
  error: null,
  refetch: vi.fn(),
};

vi.mock("../hooks/useCrawlData", () => ({
  useCrawlData: () => mockCrawlData,
}));

vi.mock("../hooks/useWebSocket", () => ({
  useWebSocket: () => ({
    status: "completed",
    pagesFound: 10,
    currentUrl: "",
    connected: false,
    error: null,
  }),
}));

// Mock D3-dependent components to avoid canvas/SVG issues in jsdom
vi.mock("../components/RelationalGraph", () => ({
  default: () => <div data-testid="relational-graph">Graph</div>,
}));

vi.mock("../components/TreeSitemap", () => ({
  default: () => <div data-testid="tree-sitemap">Tree</div>,
}));

vi.mock("../components/SeoPanel", () => ({
  default: () => <div data-testid="seo-panel">SEO</div>,
}));

import Dashboard from "../components/Dashboard";

describe("Dashboard", () => {
  const renderDashboard = () => {
    return render(
      <MemoryRouter initialEntries={["/crawl/test-id"]}>
        <Routes>
          <Route path="/crawl/:id" element={<Dashboard />} />
        </Routes>
      </MemoryRouter>
    );
  };

  it("renders page count stat", () => {
    renderDashboard();
    expect(screen.getByText("Pages Crawled")).toBeInTheDocument();
    expect(screen.getByText("10")).toBeInTheDocument();
  });

  it("renders link stats", () => {
    renderDashboard();
    expect(screen.getByText("Internal Links")).toBeInTheDocument();
    expect(screen.getByText("External Links")).toBeInTheDocument();
  });

  it("renders SEO score", () => {
    renderDashboard();
    expect(screen.getByText("75/100")).toBeInTheDocument();
  });

  it("renders tab navigation", () => {
    renderDashboard();
    expect(screen.getByText("Relational Graph")).toBeInTheDocument();
    expect(screen.getByText("Tree View")).toBeInTheDocument();
    expect(screen.getByText("SEO Analysis")).toBeInTheDocument();
  });

  it("renders average depth", () => {
    renderDashboard();
    expect(screen.getByText("Avg Depth")).toBeInTheDocument();
    expect(screen.getByText("0.5")).toBeInTheDocument();
  });
});
