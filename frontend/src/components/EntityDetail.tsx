import type { Entity, GraphData } from "../types";

interface Props {
  entity: Entity;
  graphData: GraphData | null;
  pageUrl?: string;
}

const entityTypeColors: Record<string, string> = {
  product: "bg-blue-100 text-blue-700",
  feature: "bg-green-100 text-green-700",
  benefit: "bg-purple-100 text-purple-700",
  cta: "bg-orange-100 text-orange-700",
  heading: "bg-gray-100 text-gray-700",
  description: "bg-teal-100 text-teal-700",
  testimonial: "bg-pink-100 text-pink-700",
  pricing: "bg-yellow-100 text-yellow-700",
  statistic: "bg-indigo-100 text-indigo-700",
};

export default function EntityDetail({ entity, graphData, pageUrl }: Props) {
  const badgeColor = entityTypeColors[entity.entity_type] || "bg-gray-100 text-gray-700";

  // Find related entities through graph edges
  const relatedEntities: { name: string; type: string; relationship: string }[] = [];
  if (graphData) {
    for (const edge of graphData.edges) {
      let relatedNodeId: string | null = null;
      let relationship = edge.relationship_type;

      if (edge.source === entity.id) {
        relatedNodeId = edge.target;
      } else if (edge.target === entity.id) {
        relatedNodeId = edge.source;
      }

      if (relatedNodeId) {
        const relatedNode = graphData.nodes.find((n) => n.id === relatedNodeId);
        if (relatedNode) {
          relatedEntities.push({
            name: relatedNode.name,
            type: relatedNode.entity_type,
            relationship,
          });
        }
      }
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 max-w-lg">
      <div className="flex items-start justify-between gap-3 mb-4">
        <h3 className="text-lg font-semibold text-gray-900">
          {entity.name}
        </h3>
        <span className={`px-2 py-1 rounded text-xs font-medium whitespace-nowrap ${badgeColor}`}>
          {entity.entity_type}
        </span>
      </div>

      <dl className="space-y-3 text-sm">
        <div>
          <dt className="text-gray-500">Text</dt>
          <dd className="text-gray-700 mt-1">{entity.text}</dd>
        </div>

        {pageUrl && (
          <div>
            <dt className="text-gray-500">Source Page</dt>
            <dd className="text-blue-600 break-all">{pageUrl}</dd>
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <dt className="text-gray-500">Confidence</dt>
            <dd className="font-medium">
              {Math.round(entity.confidence * 100)}%
            </dd>
          </div>
          <div>
            <dt className="text-gray-500">Related Entities</dt>
            <dd className="font-medium">{relatedEntities.length}</dd>
          </div>
        </div>

        {relatedEntities.length > 0 && (
          <div>
            <dt className="text-gray-500 mb-2">Related Entities</dt>
            <dd>
              <ul className="space-y-1">
                {relatedEntities.slice(0, 10).map((rel, idx) => (
                  <li
                    key={idx}
                    className="flex items-center gap-2 text-xs"
                  >
                    <span className={`px-1.5 py-0.5 rounded ${entityTypeColors[rel.type] || "bg-gray-100 text-gray-600"}`}>
                      {rel.type}
                    </span>
                    <span className="text-gray-700 truncate">{rel.name}</span>
                    <span className="text-gray-400 ml-auto flex-shrink-0">
                      {rel.relationship}
                    </span>
                  </li>
                ))}
                {relatedEntities.length > 10 && (
                  <li className="text-xs text-gray-400">
                    +{relatedEntities.length - 10} more
                  </li>
                )}
              </ul>
            </dd>
          </div>
        )}
      </dl>
    </div>
  );
}
