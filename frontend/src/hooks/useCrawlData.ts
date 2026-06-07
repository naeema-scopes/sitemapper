import { useCallback, useEffect, useState } from "react";
import {
  getCrawlJob,
  getGraphData,
  getPages,
  getSeoReport,
} from "../api/client";
import type { CrawlJob, GraphData, Page, SeoReport } from "../types";

export function useCrawlData(jobId: string | undefined) {
  const [job, setJob] = useState<CrawlJob | null>(null);
  const [pages, setPages] = useState<Page[]>([]);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [seoReport, setSeoReport] = useState<SeoReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchJob = useCallback(async () => {
    if (!jobId) return;
    try {
      const data = await getCrawlJob(jobId);
      setJob(data);
      return data;
    } catch (err) {
      setError("Failed to fetch job");
      return null;
    }
  }, [jobId]);

  const fetchPages = useCallback(async () => {
    if (!jobId) return;
    try {
      const data = await getPages(jobId);
      setPages(data);
    } catch {
      // Pages may not be ready yet
    }
  }, [jobId]);

  const fetchGraph = useCallback(async () => {
    if (!jobId) return;
    try {
      const data = await getGraphData(jobId);
      setGraphData(data);
    } catch {
      // Graph may not be ready yet
    }
  }, [jobId]);

  const fetchSeo = useCallback(async () => {
    if (!jobId) return;
    try {
      const data = await getSeoReport(jobId);
      setSeoReport(data);
    } catch {
      // SEO report may not be ready yet
    }
  }, [jobId]);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    const jobData = await fetchJob();
    if (jobData?.status === "completed") {
      await Promise.all([fetchPages(), fetchGraph(), fetchSeo()]);
    }
    setLoading(false);
  }, [fetchJob, fetchPages, fetchGraph, fetchSeo]);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  return {
    job,
    pages,
    graphData,
    seoReport,
    loading,
    error,
    refetch: fetchAll,
  };
}
