import * as d3 from "d3";
import { useEffect, useRef, useState } from "react";
import type { GraphData, GraphNode } from "../types";

interface Props {
  data: GraphData;
}

interface SimNode extends d3.SimulationNodeDatum {
  id: string;
  name: string;
  entity_type: string;
  text: string;
  page_url: string;
  confidence: number;
}

interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  relationship_type: string;
}

const entityTypeColorMap: Record<string, string> = {
  product: "#3b82f6",     // blue
  feature: "#22c55e",     // green
  benefit: "#a855f7",     // purple
  cta: "#f97316",         // orange
  heading: "#6b7280",     // gray
  description: "#14b8a6", // teal
  testimonial: "#ec4899", // pink
  pricing: "#eab308",     // yellow
  statistic: "#6366f1",   // indigo
};

export default function RelationalGraph({ data }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [typeFilter, setTypeFilter] = useState<string | null>(null);

  const entityTypes = [...new Set(data.nodes.map((n) => n.entity_type))];

  useEffect(() => {
    if (!svgRef.current || !containerRef.current) return;

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = 500;

    // Filter nodes by type
    let filteredNodes = data.nodes;
    if (typeFilter) {
      filteredNodes = data.nodes.filter((n) => n.entity_type === typeFilter);
    }
    const nodeIds = new Set(filteredNodes.map((n) => n.id));

    const filteredEdges = data.edges.filter(
      (e) => nodeIds.has(e.source) && nodeIds.has(e.target)
    );

    // Create simulation data
    const nodes: SimNode[] = filteredNodes.map((n) => ({
      ...n,
      x: undefined,
      y: undefined,
    }));
    const links: SimLink[] = filteredEdges.map((e) => ({
      source: e.source,
      target: e.target,
      relationship_type: e.relationship_type,
    }));

    // Clear previous
    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    svg.attr("width", width).attr("height", height);

    const g = svg.append("g");

    // Zoom
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.1, 4])
      .on("zoom", (event) => {
        g.attr("transform", event.transform);
      });
    svg.call(zoom);

    // Size scale by confidence
    const sizeScale = d3.scaleLinear().domain([0, 1]).range([5, 16]);

    // Force simulation
    const simulation = d3
      .forceSimulation<SimNode>(nodes)
      .force(
        "link",
        d3
          .forceLink<SimNode, SimLink>(links)
          .id((d) => d.id)
          .distance(80)
      )
      .force("charge", d3.forceManyBody().strength(-120))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide().radius(15));

    // Edge color by relationship type
    const relColorMap: Record<string, string> = {
      belongs_to: "#94a3b8",
      appears_with: "#cbd5e1",
      references: "#60a5fa",
      supports: "#f97316",
    };

    // Draw links
    const link = g
      .append("g")
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke", (d) => relColorMap[d.relationship_type] || "#94a3b8")
      .attr("stroke-opacity", 0.4)
      .attr("stroke-width", 1);

    // Draw nodes
    const node = g
      .append("g")
      .selectAll("circle")
      .data(nodes)
      .join("circle")
      .attr("r", (d) => sizeScale(d.confidence))
      .attr("fill", (d) => entityTypeColorMap[d.entity_type] || "#6b7280")
      .attr("stroke", "#fff")
      .attr("stroke-width", 1.5)
      .attr("cursor", "pointer")
      .on("click", (_, d) => {
        const original = data.nodes.find((n) => n.id === d.id);
        setSelectedNode(original || null);
      })
      .call(
        d3
          .drag<SVGCircleElement, SimNode>()
          .on("start", (event, d) => {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on("drag", (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on("end", (event, d) => {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          })
      );

    // Tooltips
    node.append("title").text((d) => `${d.entity_type}: ${d.name}`);

    // Update positions on tick
    simulation.on("tick", () => {
      link
        .attr("x1", (d: any) => d.source.x)
        .attr("y1", (d: any) => d.source.y)
        .attr("x2", (d: any) => d.target.x)
        .attr("y2", (d: any) => d.target.y);

      node.attr("cx", (d) => d.x!).attr("cy", (d) => d.y!);
    });

    // Cleanup on unmount
    return () => {
      simulation.stop();
    };
  }, [data, typeFilter]);

  return (
    <div ref={containerRef} className="relative">
      {/* Filter Controls */}
      <div className="absolute top-4 left-4 z-10 bg-white/90 backdrop-blur rounded-lg shadow p-3 space-y-2">
        <div className="text-sm font-medium text-gray-700 mb-1">
          Filter by type
        </div>
        <div className="flex flex-wrap gap-1">
          <button
            onClick={() => setTypeFilter(null)}
            className={`px-2 py-1 rounded text-xs font-medium transition-colors ${
              typeFilter === null
                ? "bg-gray-800 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            All
          </button>
          {entityTypes.map((type) => (
            <button
              key={type}
              onClick={() => setTypeFilter(type === typeFilter ? null : type)}
              className={`px-2 py-1 rounded text-xs font-medium transition-colors ${
                typeFilter === type
                  ? "bg-gray-800 text-white"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {type}
            </button>
          ))}
        </div>
      </div>

      {/* Legend */}
      <div className="absolute top-4 right-4 z-10 bg-white/90 backdrop-blur rounded-lg shadow p-3 text-xs space-y-1">
        {Object.entries(entityTypeColorMap).map(([type, color]) => (
          <div key={type} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: color }}
            />
            <span className="capitalize">{type}</span>
          </div>
        ))}
      </div>

      <svg ref={svgRef} className="w-full" />

      {/* Node Detail Panel */}
      {selectedNode && (
        <div className="absolute bottom-4 left-4 z-10 bg-white rounded-lg shadow-lg p-4 max-w-sm">
          <div className="flex justify-between items-start">
            <h4 className="font-semibold text-gray-900 truncate pr-2">
              {selectedNode.name}
            </h4>
            <button
              onClick={() => setSelectedNode(null)}
              className="text-gray-400 hover:text-gray-600"
            >
              x
            </button>
          </div>
          <div className="flex items-center gap-2 mt-1">
            <span
              className="px-2 py-0.5 rounded text-xs font-medium"
              style={{
                backgroundColor: entityTypeColorMap[selectedNode.entity_type] + "20",
                color: entityTypeColorMap[selectedNode.entity_type],
              }}
            >
              {selectedNode.entity_type}
            </span>
            <span className="text-xs text-gray-400">
              {Math.round(selectedNode.confidence * 100)}% confidence
            </span>
          </div>
          <p className="text-sm text-gray-600 mt-2 line-clamp-3">
            {selectedNode.text}
          </p>
          <p className="text-xs text-blue-600 truncate mt-2">
            {selectedNode.page_url}
          </p>
        </div>
      )}
    </div>
  );
}
