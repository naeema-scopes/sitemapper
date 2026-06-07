import { useCallback, useState } from "react";
import { useParams } from "react-router-dom";
import { useCrawlData } from "../hooks/useCrawlData";
import JobStatus from "./JobStatus";
import RelationalGraph from "./RelationalGraph";
import TreeSitemap from "./TreeSitemap";

type TabView = "graph" | "tree";

const entityTypeColors: Record<string, string> = {
  product: "text-blue-600",
  feature: "text-green-600",
  benefit: "text-purple-600",
  cta: "text-orange-600",
  heading: "text-gray-600",
  description: "text-teal-600",
  testimonial: "text-pink-600",
  pricing: "text-yellow-600",
  statistic: "text-indigo-600",
};

export default function Dashboard() {
  const { id } = useParams<{ id: string }>();
  const { job, pages, entities, graphData, loading, error, refetch } =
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

  // Entity counts by type
  const entityCounts: Record<string, number> = {};
  for (const entity of entities) {
    entityCounts[entity.entity_type] =
      (entityCounts[entity.entity_type] || 0) + 1;
  }
  const totalEntities = entities.length;
  const totalRelationships = graphData ? graphData.edges.length : 0;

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
                label="Entities Found"
                value={totalEntities.toString()}
              />
              <StatCard
                label="Relationships"
                value={totalRelationships.toString()}
              />
              <StatCard
                label="Entity Types"
                value={Object.keys(entityCounts).length.toString()}
              />
              <StatCard
                label="Duration"
                value={formatDuration(crawlDuration)}
              />
            </div>

            {/* Entity Type Breakdown */}
            {Object.keys(entityCounts).length > 0 && (
              <div className="bg-white rounded-xl shadow-sm border p-4">
                <h3 className="text-sm font-medium text-gray-700 mb-3">
                  Entities by Type
                </h3>
                <div className="flex flex-wrap gap-3">
                  {Object.entries(entityCounts)
                    .sort(([, a], [, b]) => b - a)
                    .map(([type, count]) => (
                      <div
                        key={type}
                        className="flex items-center gap-2 bg-gray-50 rounded-lg px-3 py-2"
                      >
                        <span
                          className={`text-lg font-bold ${entityTypeColors[type] || "text-gray-600"}`}
                        >
                          {count}
                        </span>
                        <span className="text-sm text-gray-600 capitalize">
                          {type}
                        </span>
                      </div>
                    ))}
                </div>
              </div>
            )}

            {/* Tab Navigation */}
            <div className="border-b border-gray-200">
              <nav className="flex gap-4" role="tablist">
                {(["graph", "tree"] as TabView[]).map((tab) => (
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
                    {tab === "graph" ? "Entity Graph" : "Tree View"}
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
