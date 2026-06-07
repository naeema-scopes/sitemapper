import { useState } from "react";
import type { GraphData, GraphNode } from "../types";

interface Props {
  data: GraphData;
  rootUrl: string;
}

const entityTypeColorMap: Record<string, string> = {
  product: "bg-blue-500",
  feature: "bg-green-500",
  benefit: "bg-purple-500",
  cta: "bg-orange-500",
  heading: "bg-gray-500",
  description: "bg-teal-500",
  testimonial: "bg-pink-500",
  pricing: "bg-yellow-500",
  statistic: "bg-indigo-500",
};

interface TreeNode {
  name: string;
  type: string;
  node?: GraphNode;
  children: TreeNode[];
  expanded: boolean;
}

function buildTree(nodes: GraphNode[], rootUrl: string): TreeNode {
  // Group nodes by page_url, then by entity_type
  const byPage = new Map<string, GraphNode[]>();
  for (const node of nodes) {
    const list = byPage.get(node.page_url) || [];
    list.push(node);
    byPage.set(node.page_url, list);
  }

  const root: TreeNode = {
    name: rootUrl,
    type: "page",
    children: [],
    expanded: true,
  };

  for (const [pageUrl, pageNodes] of byPage) {
    const pageTreeNode: TreeNode = {
      name: pageUrl,
      type: "page",
      children: [],
      expanded: true,
    };

    // Group by entity type
    const byType = new Map<string, GraphNode[]>();
    for (const node of pageNodes) {
      const list = byType.get(node.entity_type) || [];
      list.push(node);
      byType.set(node.entity_type, list);
    }

    for (const [entityType, typeNodes] of byType) {
      const typeTreeNode: TreeNode = {
        name: `${entityType} (${typeNodes.length})`,
        type: entityType,
        children: typeNodes.map((n) => ({
          name: n.name,
          type: n.entity_type,
          node: n,
          children: [],
          expanded: false,
        })),
        expanded: false,
      };
      pageTreeNode.children.push(typeTreeNode);
    }

    root.children.push(pageTreeNode);
  }

  return root;
}

function TreeNodeComponent({
  node,
  onSelect,
}: {
  node: TreeNode;
  onSelect: (node: GraphNode) => void;
}) {
  const [expanded, setExpanded] = useState(node.expanded);
  const hasChildren = node.children.length > 0;

  return (
    <div className="ml-4">
      <div
        className="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 cursor-pointer group"
        onClick={() => {
          if (hasChildren) setExpanded(!expanded);
          if (node.node) onSelect(node.node);
        }}
      >
        {/* Expand/collapse indicator */}
        <span className="w-4 text-center text-gray-400 text-xs">
          {hasChildren ? (expanded ? "v" : ">") : "-"}
        </span>

        {/* Type indicator */}
        <span
          className={`w-2 h-2 rounded-full flex-shrink-0 ${entityTypeColorMap[node.type] || "bg-gray-300"}`}
        />

        {/* Name */}
        <span className="text-sm text-gray-800 truncate">{node.name}</span>

        {/* Confidence badge */}
        {node.node && (
          <span className="text-xs text-gray-400 ml-auto flex-shrink-0">
            {Math.round(node.node.confidence * 100)}%
          </span>
        )}
      </div>

      {/* Children */}
      {expanded &&
        hasChildren &&
        node.children.map((child, i) => (
          <TreeNodeComponent
            key={`${child.name}-${i}`}
            node={child}
            onSelect={onSelect}
          />
        ))}
    </div>
  );
}

export default function TreeSitemap({ data, rootUrl }: Props) {
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

  const tree = buildTree(data.nodes, rootUrl);

  return (
    <div className="flex h-[500px]">
      {/* Tree View */}
      <div className="flex-1 overflow-auto p-4 border-r">
        <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wide mb-3">
          Entity Structure
        </h3>
        <TreeNodeComponent node={tree} onSelect={setSelectedNode} />
      </div>

      {/* Detail Panel */}
      <div className="w-72 p-4 overflow-auto">
        {selectedNode ? (
          <div>
            <h3 className="font-semibold text-gray-900 mb-3">Entity Details</h3>
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-gray-500">Name</dt>
                <dd className="font-medium">{selectedNode.name}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Type</dt>
                <dd className="font-medium capitalize">
                  {selectedNode.entity_type}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500">Text</dt>
                <dd className="text-gray-700">{selectedNode.text}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Source Page</dt>
                <dd className="text-blue-600 break-all">
                  {selectedNode.page_url}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500">Confidence</dt>
                <dd className="font-medium">
                  {Math.round(selectedNode.confidence * 100)}%
                </dd>
              </div>
            </dl>
          </div>
        ) : (
          <div className="text-gray-400 text-sm text-center mt-12">
            Click an entity to view details
          </div>
        )}
      </div>
    </div>
  );
}
