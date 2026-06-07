export interface CrawlJob {
  id: string;
  user_id: string;
  url: string;
  status: "pending" | "running" | "completed" | "failed";
  max_depth: number;
  pages_found: number;
  created_at: string;
  updated_at: string;
}

export interface Page {
  id: string;
  crawl_job_id: string;
  url: string;
  title: string | null;
  status_code: number | null;
  depth: number;
  headings: Record<string, string[]> | null;
  meta_description: string | null;
  has_alt_tags: boolean;
  word_count: number;
  created_at: string;
}

export interface Link {
  id: string;
  crawl_job_id: string;
  source_page_id: string;
  target_url: string;
  target_page_id: string | null;
  is_internal: boolean;
  is_broken: boolean;
}

export interface GraphNode {
  id: string;
  url: string;
  title: string | null;
  depth: number;
  status_code?: number | null;
  incoming_links: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  is_internal: boolean;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface SeoReport {
  missing_alt_count: number;
  broken_link_count: number;
  pages_without_meta: number;
  duplicate_titles: string[];
  overall_score: number;
  total_pages: number;
  total_links: number;
}

export interface WebSocketMessage {
  type: "state" | "progress" | "heartbeat" | "error";
  status?: string;
  pages_found?: number;
  current_url?: string;
  message?: string;
  error?: string;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
}
