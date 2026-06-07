import { useState } from "react";
import type { Page, SeoReport } from "../types";

interface Props {
  report: SeoReport;
  pages: Page[];
}

function ScoreGauge({ score }: { score: number }) {
  const color =
    score >= 80
      ? "text-green-600"
      : score >= 50
      ? "text-yellow-600"
      : "text-red-600";

  const bgColor =
    score >= 80
      ? "bg-green-100"
      : score >= 50
      ? "bg-yellow-100"
      : "bg-red-100";

  return (
    <div className="flex flex-col items-center justify-center p-6">
      <div
        className={`${bgColor} rounded-full w-32 h-32 flex items-center justify-center`}
      >
        <span className={`text-4xl font-bold ${color}`}>{score}</span>
      </div>
      <p className="text-sm text-gray-500 mt-2">out of 100</p>
    </div>
  );
}

function IssueCard({
  title,
  count,
  severity,
  children,
}: {
  title: string;
  count: number;
  severity: "high" | "medium" | "low";
  children?: React.ReactNode;
}) {
  const [expanded, setExpanded] = useState(false);

  const borderColor =
    severity === "high"
      ? "border-red-200"
      : severity === "medium"
      ? "border-yellow-200"
      : "border-green-200";

  const badgeColor =
    severity === "high"
      ? "bg-red-100 text-red-700"
      : severity === "medium"
      ? "bg-yellow-100 text-yellow-700"
      : "bg-green-100 text-green-700";

  return (
    <div className={`border rounded-lg ${borderColor}`}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 flex items-center justify-between hover:bg-gray-50"
      >
        <div className="flex items-center gap-3">
          <span className={`px-2 py-1 rounded text-xs font-medium ${badgeColor}`}>
            {count}
          </span>
          <span className="font-medium text-gray-900">{title}</span>
        </div>
        <span className="text-gray-400 text-sm">
          {expanded ? "Hide" : "Show"}
        </span>
      </button>

      {expanded && children && (
        <div className="px-4 pb-4 border-t">{children}</div>
      )}
    </div>
  );
}

export default function SeoPanel({ report, pages }: Props) {
  const pagesWithoutMeta = pages.filter((p) => !p.meta_description);
  const pagesWithoutAlt = pages.filter((p) => !p.has_alt_tags);

  // Find duplicate titles
  const titleCounts: Record<string, Page[]> = {};
  pages.forEach((p) => {
    if (p.title) {
      if (!titleCounts[p.title]) titleCounts[p.title] = [];
      titleCounts[p.title].push(p);
    }
  });
  const duplicateTitleGroups = Object.entries(titleCounts).filter(
    ([, pgs]) => pgs.length > 1
  );

  return (
    <div className="p-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Score Gauge */}
        <div className="flex justify-center">
          <ScoreGauge score={report.overall_score} />
        </div>

        {/* Summary Stats */}
        <div className="col-span-2 grid grid-cols-2 gap-4">
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-500">Total Pages</p>
            <p className="text-2xl font-bold">{report.total_pages}</p>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-500">Total Links</p>
            <p className="text-2xl font-bold">{report.total_links}</p>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-500">Broken Links</p>
            <p className="text-2xl font-bold text-red-600">
              {report.broken_link_count}
            </p>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-500">Missing Alt Tags</p>
            <p className="text-2xl font-bold text-yellow-600">
              {report.missing_alt_count}
            </p>
          </div>
        </div>
      </div>

      {/* Issue Cards */}
      <div className="space-y-3">
        <h3 className="text-lg font-semibold text-gray-900 mb-2">Issues</h3>

        <IssueCard
          title="Pages Without Meta Description"
          count={report.pages_without_meta}
          severity={
            report.pages_without_meta > 5
              ? "high"
              : report.pages_without_meta > 0
              ? "medium"
              : "low"
          }
        >
          <ul className="mt-3 space-y-2">
            {pagesWithoutMeta.map((p) => (
              <li
                key={p.id}
                className="text-sm text-gray-700 flex items-center gap-2"
              >
                <span className="w-2 h-2 bg-yellow-400 rounded-full flex-shrink-0" />
                <span className="truncate">{p.url}</span>
                <span className="text-gray-400 text-xs ml-auto flex-shrink-0">
                  depth: {p.depth}
                </span>
              </li>
            ))}
          </ul>
        </IssueCard>

        <IssueCard
          title="Missing Alt Tags"
          count={report.missing_alt_count}
          severity={
            report.missing_alt_count > 5
              ? "high"
              : report.missing_alt_count > 0
              ? "medium"
              : "low"
          }
        >
          <ul className="mt-3 space-y-2">
            {pagesWithoutAlt.map((p) => (
              <li
                key={p.id}
                className="text-sm text-gray-700 flex items-center gap-2"
              >
                <span className="w-2 h-2 bg-red-400 rounded-full flex-shrink-0" />
                <span className="truncate">{p.url}</span>
              </li>
            ))}
          </ul>
        </IssueCard>

        <IssueCard
          title="Broken Links"
          count={report.broken_link_count}
          severity={report.broken_link_count > 0 ? "high" : "low"}
        >
          <p className="mt-3 text-sm text-gray-500">
            {report.broken_link_count > 0
              ? "Broken links detected. Check the graph view for details."
              : "No broken links found."}
          </p>
        </IssueCard>

        <IssueCard
          title="Duplicate Titles"
          count={report.duplicate_titles.length}
          severity={
            report.duplicate_titles.length > 0 ? "medium" : "low"
          }
        >
          <ul className="mt-3 space-y-3">
            {duplicateTitleGroups.map(([title, pgs]) => (
              <li key={title}>
                <p className="text-sm font-medium text-gray-900">
                  &ldquo;{title}&rdquo;
                </p>
                <ul className="ml-4 mt-1 space-y-1">
                  {pgs.map((p) => (
                    <li
                      key={p.id}
                      className="text-xs text-gray-500 truncate"
                    >
                      {p.url}
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </IssueCard>
      </div>
    </div>
  );
}
