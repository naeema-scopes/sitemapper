import { useCallback, useState } from "react";
import { useParams } from "react-router-dom";
import { useCrawlData } from "../hooks/useCrawlData";
import JobStatus from "./JobStatus";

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
        <div className="text-gray-600">Loading...</div>
      </div>
    );
  }

  const internalLinks = pages.reduce(
    (sum) => sum,
    0
  );
  const avgDepth =
    pages.length > 0
      ? (pages.reduce((sum, p) => sum + p.depth, 0) / pages.length).toFixed(1)
      : "0";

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
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Job Status */}
        {job && job.status !== "completed" && (
          <JobStatus jobId={job.id} onComplete={handleComplete} />
        )}

        {/* Stats Overview */}
        {job && job.status === "completed" && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard
                label="Pages Crawled"
                value={job.pages_found.toString()}
              />
              <StatCard
                label="Total Links"
                value={
                  graphData
                    ? graphData.edges.length.toString()
                    : "0"
                }
              />
              <StatCard label="Avg Depth" value={avgDepth} />
              <StatCard
                label="SEO Score"
                value={seoReport ? `${seoReport.overall_score}/100` : "N/A"}
              />
            </div>

            {/* Tab Navigation */}
            <div className="border-b border-gray-200">
              <nav className="flex gap-4">
                {(["graph", "tree", "seo"] as TabView[]).map((tab) => (
                  <button
                    key={tab}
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
            <div className="bg-white rounded-xl shadow-sm border p-6 min-h-[400px]">
              {activeTab === "graph" && (
                <div className="text-center text-gray-500 py-20">
                  Graph visualization will be rendered here
                </div>
              )}
              {activeTab === "tree" && (
                <div className="text-center text-gray-500 py-20">
                  Tree sitemap view will be rendered here
                </div>
              )}
              {activeTab === "seo" && (
                <div className="text-center text-gray-500 py-20">
                  SEO analysis panel will be rendered here
                </div>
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
