import { useCallback, useState } from "react";
import { useParams } from "react-router-dom";
import { useCrawlData } from "../hooks/useCrawlData";
import JobStatus from "./JobStatus";
import RelationalGraph from "./RelationalGraph";
import SeoPanel from "./SeoPanel";
import TreeSitemap from "./TreeSitemap";

type TabView = "graph" | "tree" | "seo";

export default function Dashboard() {
  const { id } = useParams<{ id: string }>();
  const { job, pages, graphData, seoReport, loading, error, refetch } =
    useCrawlData(id);
  const [activeTab, setActiveTab] = useState<TabView>("graph");

  const handleComplete = useCallback(() => {
    refetch();
  }, [refetch]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-pulse text-gray-600">Loading...</div>
      </div>
    );
  }

  const totalLinks = graphData ? graphData.edges.length : 0;
  const internalLinks = graphData
    ? graphData.edges.filter((e) => e.is_internal).length
    : 0;
  const externalLinks = totalLinks - internalLinks;
  const avgDepth =
    pages.length > 0
      ? (pages.reduce((sum, p) => sum + p.depth, 0) / pages.length).toFixed(1)
      : "0";

  const crawlDuration =
    job && job.created_at && job.updated_at
      ? Math.round(
          (new Date(job.updated_at).getTime() -
            new Date(job.created_at).getTime()) /
            1000
        )
      : 0;

  const formatDuration = (seconds: number): string => {
    if (seconds < 60) return `${seconds}s`;
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}m ${secs}s`;
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <a href="/" className="text-2xl font-bold text-gray-900">
              SiteMapper
            </a>
            {job && (
              <span className="text-sm text-gray-500 truncate max-w-md">
                {job.url}
              </span>
            )}
          </div>
          <button
            onClick={() => {
              localStorage.removeItem("token");
              window.location.href = "/login";
            }}
            className="text-sm text-gray-600 hover:text-gray-900"
          >
            Sign Out
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Job Status - shown when not completed */}
        {job && job.status !== "completed" && (
          <JobStatus jobId={job.id} onComplete={handleComplete} />
        )}

        {/* Stats Overview */}
        {job && job.status === "completed" && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <StatCard
                label="Pages Crawled"
                value={job.pages_found.toString()}
              />
              <StatCard
                label="Internal Links"
                value={internalLinks.toString()}
              />
              <StatCard
                label="External Links"
                value={externalLinks.toString()}
              />
              <StatCard label="Avg Depth" value={avgDepth} />
              <StatCard
                label="Duration"
                value={formatDuration(crawlDuration)}
              />
            </div>

            {/* SEO Score Banner */}
            {seoReport && (
              <div
                className={`rounded-xl p-4 flex items-center justify-between ${
                  seoReport.overall_score >= 80
                    ? "bg-green-50 border border-green-200"
                    : seoReport.overall_score >= 50
                    ? "bg-yellow-50 border border-yellow-200"
                    : "bg-red-50 border border-red-200"
                }`}
              >
                <div>
                  <p className="text-sm font-medium text-gray-700">
                    SEO Score
                  </p>
                  <p className="text-3xl font-bold mt-1">
                    {seoReport.overall_score}/100
                  </p>
                </div>
                <div className="text-right text-sm text-gray-600">
                  <p>{seoReport.missing_alt_count} missing alt tags</p>
                  <p>{seoReport.broken_link_count} broken links</p>
                  <p>{seoReport.pages_without_meta} pages without meta</p>
                </div>
              </div>
            )}

            {/* Tab Navigation */}
            <div className="border-b border-gray-200">
              <nav className="flex gap-4" role="tablist">
                {(["graph", "tree", "seo"] as TabView[]).map((tab) => (
                  <button
                    key={tab}
                    role="tab"
                    aria-selected={activeTab === tab}
                    onClick={() => setActiveTab(tab)}
                    className={`py-3 px-1 border-b-2 text-sm font-medium transition-colors ${
                      activeTab === tab
                        ? "border-blue-600 text-blue-600"
                        : "border-transparent text-gray-500 hover:text-gray-700"
                    }`}
                  >
                    {tab === "graph"
                      ? "Relational Graph"
                      : tab === "tree"
                      ? "Tree View"
                      : "SEO Analysis"}
                  </button>
                ))}
              </nav>
            </div>

            {/* Tab Content */}
            <div className="bg-white rounded-xl shadow-sm border min-h-[500px]">
              {activeTab === "graph" && graphData && (
                <RelationalGraph data={graphData} />
              )}
              {activeTab === "tree" && graphData && (
                <TreeSitemap data={graphData} rootUrl={job.url} />
              )}
              {activeTab === "seo" && seoReport && (
                <SeoPanel report={seoReport} pages={pages} />
              )}
            </div>
          </>
        )}

        {error && (
          <div className="p-4 bg-red-50 text-red-700 rounded-lg">{error}</div>
        )}
      </main>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-white rounded-xl shadow-sm border p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
    </div>
  );
}
