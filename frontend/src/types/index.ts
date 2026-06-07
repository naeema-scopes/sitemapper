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

export interface Entity {
  id: string;
  page_id: string;
  crawl_job_id: string;
  entity_type: string;
  name: string;
  text: string;
  confidence: number;
  created_at: string;
}

export interface Relationship {
  id: string;
  source_entity_id: string;
  target_entity_id: string;
  relationship_type: string;
  crawl_job_id: string;
  created_at: string;
}

export interface GraphNode {
  id: string;
  name: string;
  entity_type: string;
  text: string;
  page_url: string;
  confidence: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  relationship_type: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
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
