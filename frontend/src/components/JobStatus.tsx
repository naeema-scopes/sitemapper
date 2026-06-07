import { useEffect } from "react";
import { useWebSocket } from "../hooks/useWebSocket";

interface JobStatusProps {
  jobId: string;
  onComplete?: () => void;
}

export default function JobStatus({ jobId, onComplete }: JobStatusProps) {
  const { status, pagesFound, currentUrl, connected, error } =
    useWebSocket(jobId);

  useEffect(() => {
    if (status === "completed" && onComplete) {
      onComplete();
    }
  }, [status, onComplete]);

  const getStatusColor = () => {
    switch (status) {
      case "running":
        return "text-blue-600";
      case "completed":
        return "text-green-600";
      case "failed":
        return "text-red-600";
      default:
        return "text-gray-600";
    }
  };

  const getProgressWidth = () => {
    if (status === "completed") return "100%";
    if (status === "running") return `${Math.min(pagesFound * 5, 95)}%`;
    return "0%";
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">Crawl Progress</h3>
        <div className="flex items-center gap-2">
          <span
            className={`inline-block w-2 h-2 rounded-full ${
              connected ? "bg-green-500" : "bg-red-500"
            }`}
          />
          <span className={`text-sm font-medium capitalize ${getStatusColor()}`}>
            {status}
          </span>
        </div>
      </div>

      {/* Progress bar */}
      <div className="w-full bg-gray-200 rounded-full h-3 mb-4">
        <div
          className="bg-blue-600 h-3 rounded-full transition-all duration-500 ease-out"
          style={{ width: getProgressWidth() }}
        />
      </div>

      <div className="grid grid-cols-2 gap-4 text-sm">
        <div>
          <span className="text-gray-500">Pages Found</span>
          <p className="text-2xl font-bold text-gray-900">{pagesFound}</p>
        </div>
        {currentUrl && (
          <div className="col-span-2">
            <span className="text-gray-500">Currently Crawling</span>
            <p className="text-gray-700 truncate">{currentUrl}</p>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-3 bg-red-50 text-red-700 rounded-lg text-sm">
          {error}
        </div>
      )}
    </div>
  );
}
