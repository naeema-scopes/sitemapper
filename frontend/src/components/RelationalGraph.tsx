import * as d3 from "d3";
import { useEffect, useRef, useState } from "react";
import type { GraphData, GraphNode } from "../types";

interface Props {
  data: GraphData;
}

interface SimNode extends d3.SimulationNodeDatum {
  id: string;
  url: string;
  title: string | null;
  depth: number;
  incoming_links: number;
}

interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  is_internal: boolean;
}

export default function RelationalGraph({ data }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [showExternal, setShowExternal] = useState(true);
  const [maxDepthFilter, setMaxDepthFilter] = useState<number | null>(null);

  const maxDepth = Math.max(...data.nodes.map((n) => n.depth), 0);

  useEffect(() => {
    if (!svgRef.current || !containerRef.current) return;

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = 500;

    // Filter nodes and edges
    let filteredNodes = data.nodes;
    if (maxDepthFilter !== null) {
      filteredNodes = data.nodes.filter((n) => n.depth <= maxDepthFilter);
    }
    const nodeIds = new Set(filteredNodes.map((n) => n.id));

    let filteredEdges = data.edges.filter(
      (e) => nodeIds.has(e.source) && nodeIds.has(e.target)
    );
    if (!showExternal) {
      filteredEdges = filteredEdges.filter((e) => e.is_internal);
    }

    // Create simulation data
    const nodes: SimNode[] = filteredNodes.map((n) => ({
      ...n,
      x: undefined,
      y: undefined,
    }));
    const links: SimLink[] = filteredEdges.map((e) => ({
      source: e.source,
      target: e.target,
      is_internal: e.is_internal,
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

    // Color scale by depth
    const colorScale = d3
      .scaleSequential(d3.interpolateBlues)
      .domain([0, maxDepth + 1]);

    // Size scale by incoming links
    const maxLinks = Math.max(...filteredNodes.map((n) => n.incoming_links), 1);
    const sizeScale = d3.scaleLinear().domain([0, maxLinks]).range([5, 20]);

    // Force simulation
    const simulation = d3
      .forceSimulation<SimNode>(nodes)
      .force(
        "link",
        d3
          .forceLink<SimNode, SimLink>(links)
          .id((d) => d.id)
          .distance((d) => 80 + (d.is_internal ? 0 : 40))
      )
      .force("charge", d3.forceManyBody().strength(-150))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide().radius(15));

    // Draw links
    const link = g
      .append("g")
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke", (d) => (d.is_internal ? "#94a3b8" : "#f97316"))
      .attr("stroke-opacity", 0.5)
      .attr("stroke-width", 1)
      .attr("stroke-dasharray", (d) => (d.is_internal ? "none" : "4,2"));

    // Draw nodes
    const node = g
      .append("g")
      .selectAll("circle")
      .data(nodes)
      .join("circle")
      .attr("r", (d) => sizeScale(d.incoming_links))
      .attr("fill", (d) => colorScale(d.depth))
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
    node.append("title").text((d) => d.title || d.url);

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
  }, [data, showExternal, maxDepthFilter, maxDepth]);

  return (
    <div ref={containerRef} className="relative">
      {/* Filter Controls */}
      <div className="absolute top-4 left-4 z-10 bg-white/90 backdrop-blur rounded-lg shadow p-3 space-y-2">
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={showExternal}
            onChange={(e) => setShowExternal(e.target.checked)}
            className="rounded"
          />
          Show external links
        </label>
        <div className="text-sm">
          <label className="block text-gray-600 mb-1">
            Max depth: {maxDepthFilter ?? "all"}
          </label>
          <input
            type="range"
            min={0}
            max={maxDepth}
            value={maxDepthFilter ?? maxDepth}
            onChange={(e) => {
              const val = parseInt(e.target.value);
              setMaxDepthFilter(val === maxDepth ? null : val);
            }}
            className="w-32"
          />
        </div>
      </div>

      {/* Legend */}
      <div className="absolute top-4 right-4 z-10 bg-white/90 backdrop-blur rounded-lg shadow p-3 text-xs space-y-1">
        <div className="flex items-center gap-2">
          <div className="w-3 h-0.5 bg-gray-400" />
          <span>Internal link</span>
        </div>
        <div className="flex items-center gap-2">
          <div
            className="w-3 h-0.5 border-t border-dashed border-orange-500"
          />
          <span>External link</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-blue-300" />
          <span>Shallow depth</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-blue-800" />
          <span>Deep depth</span>
        </div>
      </div>

      <svg ref={svgRef} className="w-full" />

      {/* Node Detail Panel */}
      {selectedNode && (
        <div className="absolute bottom-4 left-4 z-10 bg-white rounded-lg shadow-lg p-4 max-w-sm">
          <div className="flex justify-between items-start">
            <h4 className="font-semibold text-gray-900 truncate pr-2">
              {selectedNode.title || "Untitled"}
            </h4>
            <button
              onClick={() => setSelectedNode(null)}
              className="text-gray-400 hover:text-gray-600"
            >
              x
            </button>
          </div>
          <p className="text-sm text-blue-600 truncate mt-1">
            {selectedNode.url}
          </p>
          <div className="grid grid-cols-2 gap-2 mt-3 text-sm">
            <div>
              <span className="text-gray-500">Depth</span>
              <p className="font-medium">{selectedNode.depth}</p>
            </div>
            <div>
              <span className="text-gray-500">Status</span>
              <p className="font-medium">{selectedNode.status_code || "N/A"}</p>
            </div>
            <div>
              <span className="text-gray-500">Incoming Links</span>
              <p className="font-medium">{selectedNode.incoming_links}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
