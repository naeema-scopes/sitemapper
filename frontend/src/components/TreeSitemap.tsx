import { useState } from "react";
import type { GraphData, GraphNode } from "../types";

interface Props {
  data: GraphData;
  rootUrl: string;
}

interface TreeNode {
  name: string;
  url: string;
  node?: GraphNode;
  children: TreeNode[];
  expanded: boolean;
  depth: number;
}

function buildTree(nodes: GraphNode[], rootUrl: string): TreeNode {
  const urlToNode = new Map<string, GraphNode>();
  nodes.forEach((n) => urlToNode.set(n.url, n));

  // Parse URL path segments
  const root: TreeNode = {
    name: new URL(rootUrl).hostname,
    url: rootUrl,
    node: urlToNode.get(rootUrl),
    children: [],
    expanded: true,
    depth: 0,
  };

  const sortedNodes = [...nodes]
    .filter((n) => n.url !== rootUrl)
    .sort((a, b) => a.url.localeCompare(b.url));

  for (const graphNode of sortedNodes) {
    try {
      const url = new URL(graphNode.url);
      const pathSegments = url.pathname
        .split("/")
        .filter((s) => s.length > 0);

      let current = root;
      let currentPath = `${url.protocol}//${url.host}`;

      for (let i = 0; i < pathSegments.length; i++) {
        const segment = pathSegments[i];
        currentPath += `/${segment}`;

        let child = current.children.find((c) => c.name === segment);
        if (!child) {
          child = {
            name: segment,
            url: currentPath,
            node:
              i === pathSegments.length - 1
                ? graphNode
                : urlToNode.get(currentPath),
            children: [],
            expanded: current.depth < 2,
            depth: current.depth + 1,
          };
          current.children.push(child);
        }
        current = child;
      }

      // Handle root path nodes
      if (pathSegments.length === 0 && graphNode.url !== rootUrl) {
        root.children.push({
          name: graphNode.url,
          url: graphNode.url,
          node: graphNode,
          children: [],
          expanded: false,
          depth: 1,
        });
      }
    } catch {
      // Skip invalid URLs
    }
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

        {/* Status indicator */}
        <span
          className={`w-2 h-2 rounded-full flex-shrink-0 ${
            node.node?.status_code === 200
              ? "bg-green-500"
              : node.node?.status_code
              ? "bg-red-500"
              : "bg-gray-300"
          }`}
        />

        {/* Name */}
        <span className="text-sm text-gray-800 truncate">{node.name}</span>

        {/* Depth badge */}
        {node.node && (
          <span className="text-xs text-gray-400 ml-auto flex-shrink-0">
            d:{node.node.depth}
          </span>
        )}
      </div>

      {/* Children */}
      {expanded &&
        hasChildren &&
        node.children.map((child, i) => (
          <TreeNodeComponent key={`${child.url}-${i}`} node={child} onSelect={onSelect} />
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
          Site Structure
        </h3>
        <TreeNodeComponent node={tree} onSelect={setSelectedNode} />
      </div>

      {/* Detail Panel */}
      <div className="w-72 p-4 overflow-auto">
        {selectedNode ? (
          <div>
            <h3 className="font-semibold text-gray-900 mb-3">Page Details</h3>
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-gray-500">Title</dt>
                <dd className="font-medium">
                  {selectedNode.title || "Untitled"}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500">URL</dt>
                <dd className="text-blue-600 break-all">{selectedNode.url}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Depth</dt>
                <dd className="font-medium">{selectedNode.depth}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Status Code</dt>
                <dd
                  className={`font-medium ${
                    selectedNode.status_code === 200
                      ? "text-green-600"
                      : "text-red-600"
                  }`}
                >
                  {selectedNode.status_code || "N/A"}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500">Incoming Links</dt>
                <dd className="font-medium">{selectedNode.incoming_links}</dd>
              </div>
            </dl>
          </div>
        ) : (
          <div className="text-gray-400 text-sm text-center mt-12">
            Click a page to view details
          </div>
        )}
      </div>
    </div>
  );
}
