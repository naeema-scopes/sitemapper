import axios from "axios";
import type {
  AuthTokens,
  CrawlJob,
  Entity,
  GraphData,
  Page,
  Relationship,
} from "../types";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Auth interceptor
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor for auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

// Auth
export const register = async (
  email: string,
  password: string
): Promise<AuthTokens> => {
  const { data } = await api.post<AuthTokens>("/auth/register", {
    email,
    password,
  });
  localStorage.setItem("token", data.access_token);
  return data;
};

export const login = async (
  email: string,
  password: string
): Promise<AuthTokens> => {
  const { data } = await api.post<AuthTokens>("/auth/login", {
    email,
    password,
  });
  localStorage.setItem("token", data.access_token);
  return data;
};

export const logout = () => {
  localStorage.removeItem("token");
};

export const isAuthenticated = (): boolean => {
  return !!localStorage.getItem("token");
};

// Crawl Jobs
export const createCrawlJob = async (
  url: string,
  maxDepth: number
): Promise<CrawlJob> => {
  const { data } = await api.post<CrawlJob>("/crawl", {
    url,
    max_depth: maxDepth,
  });
  return data;
};

export const getCrawlJob = async (jobId: string): Promise<CrawlJob> => {
  const { data } = await api.get<CrawlJob>(`/crawl/${jobId}`);
  return data;
};

export const listCrawlJobs = async (
  limit = 20,
  offset = 0
): Promise<CrawlJob[]> => {
  const { data } = await api.get<CrawlJob[]>("/crawl", {
    params: { limit, offset },
  });
  return data;
};

// Pages
export const getPages = async (
  jobId: string,
  limit = 50,
  offset = 0
): Promise<Page[]> => {
  const { data } = await api.get<Page[]>(`/crawl/${jobId}/pages`, {
    params: { limit, offset },
  });
  return data;
};

// Entities
export const getEntities = async (
  jobId: string,
  type?: string,
  limit = 50,
  offset = 0
): Promise<Entity[]> => {
  const params: Record<string, string | number> = { limit, offset };
  if (type) params.type = type;
  const { data } = await api.get<Entity[]>(`/crawl/${jobId}/entities`, {
    params,
  });
  return data;
};

// Relationships
export const getRelationships = async (
  jobId: string,
  limit = 100,
  offset = 0
): Promise<Relationship[]> => {
  const { data } = await api.get<Relationship[]>(
    `/crawl/${jobId}/relationships`,
    { params: { limit, offset } }
  );
  return data;
};

// Graph
export const getGraphData = async (jobId: string): Promise<GraphData> => {
  const { data } = await api.get<GraphData>(`/crawl/${jobId}/graph`);
  return data;
};

export const getToken = (): string | null => {
  return localStorage.getItem("token");
};

export default api;
