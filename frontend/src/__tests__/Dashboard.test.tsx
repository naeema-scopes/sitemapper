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
  ],
  entities: [
    {
      id: "ent-1",
      page_id: "page-1",
      crawl_job_id: "test-id",
      entity_type: "feature",
      name: "Online Payments",
      text: "Accept payments online",
      confidence: 0.9,
      created_at: "2024-01-01T00:00:00Z",
    },
    {
      id: "ent-2",
      page_id: "page-1",
      crawl_job_id: "test-id",
      entity_type: "cta",
      name: "Get Started",
      text: "Get Started Today",
      confidence: 0.85,
      created_at: "2024-01-01T00:00:00Z",
    },
    {
      id: "ent-3",
      page_id: "page-1",
      crawl_job_id: "test-id",
      entity_type: "feature",
      name: "Invoicing",
      text: "Send professional invoices",
      confidence: 0.8,
      created_at: "2024-01-01T00:00:00Z",
    },
  ],
  graphData: {
    nodes: [
      { id: "ent-1", name: "Online Payments", entity_type: "feature", text: "Accept payments online", page_url: "https://example.com", confidence: 0.9 },
      { id: "ent-2", name: "Get Started", entity_type: "cta", text: "Get Started Today", page_url: "https://example.com", confidence: 0.85 },
    ],
    edges: [
      { source: "ent-2", target: "ent-1", relationship_type: "supports" },
    ],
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

  it("renders entity stats", () => {
    renderDashboard();
    expect(screen.getByText("Entities Found")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("renders relationship count", () => {
    renderDashboard();
    expect(screen.getByText("Relationships")).toBeInTheDocument();
    expect(screen.getByText("1")).toBeInTheDocument();
  });

  it("renders tab navigation", () => {
    renderDashboard();
    expect(screen.getByText("Entity Graph")).toBeInTheDocument();
    expect(screen.getByText("Tree View")).toBeInTheDocument();
  });

  it("renders entity type breakdown", () => {
    renderDashboard();
    expect(screen.getByText("Entities by Type")).toBeInTheDocument();
    expect(screen.getByText("feature")).toBeInTheDocument();
    expect(screen.getByText("cta")).toBeInTheDocument();
  });
});
