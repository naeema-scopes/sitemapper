import type { Page } from "../types";

interface Props {
  page: Page;
}

export default function PageDetail({ page }: Props) {
  return (
    <div className="bg-white rounded-lg shadow-lg p-6 max-w-lg">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">
        {page.title || "Untitled Page"}
      </h3>

      <dl className="space-y-3 text-sm">
        <div>
          <dt className="text-gray-500">URL</dt>
          <dd className="text-blue-600 break-all">{page.url}</dd>
        </div>

        <div className="grid grid-cols-3 gap-4">
          <div>
            <dt className="text-gray-500">Status</dt>
            <dd
              className={`font-medium ${
                page.status_code === 200 ? "text-green-600" : "text-red-600"
              }`}
            >
              {page.status_code || "N/A"}
            </dd>
          </div>
          <div>
            <dt className="text-gray-500">Depth</dt>
            <dd className="font-medium">{page.depth}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Words</dt>
            <dd className="font-medium">{page.word_count}</dd>
          </div>
        </div>

        {page.meta_description && (
          <div>
            <dt className="text-gray-500">Meta Description</dt>
            <dd className="text-gray-700">{page.meta_description}</dd>
          </div>
        )}

        {page.headings && Object.keys(page.headings).length > 0 && (
          <div>
            <dt className="text-gray-500 mb-1">Headings</dt>
            <dd>
              {Object.entries(page.headings).map(([level, texts]) => (
                <div key={level} className="ml-2">
                  <span className="text-xs font-mono text-gray-400">
                    {level}:
                  </span>
                  {(texts as string[]).map((t, i) => (
                    <span key={i} className="ml-2 text-gray-700">
                      {t}
                    </span>
                  ))}
                </div>
              ))}
            </dd>
          </div>
        )}

        <div className="flex items-center gap-2">
          <dt className="text-gray-500">Alt Tags</dt>
          <dd>
            {page.has_alt_tags ? (
              <span className="text-green-600 text-xs font-medium bg-green-50 px-2 py-0.5 rounded">
                OK
              </span>
            ) : (
              <span className="text-red-600 text-xs font-medium bg-red-50 px-2 py-0.5 rounded">
                Missing
              </span>
            )}
          </dd>
        </div>
      </dl>
    </div>
  );
}
