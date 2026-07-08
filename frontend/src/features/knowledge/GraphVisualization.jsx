import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Network, ZoomIn, ZoomOut, Maximize } from 'lucide-react';
import { Button } from '../../components/ui/Button';

export function GraphVisualization({ data }) {
  const [selectedNode, setSelectedNode] = useState(null);
  const [zoom, setZoom] = useState(1);
  
  if (!data) return <div className="h-[400px] bg-slate-900 rounded-xl animate-pulse" />;

  // Simple static force-directed layout simulation for demo purposes
  const width = 600;
  const height = 400;
  
  const nodes = data.nodes.map((n, i) => {
    // Generate a somewhat deterministic position based on index to keep layout stable but spread out
    const angle = (i / data.nodes.length) * Math.PI * 2;
    const radius = 120 + (i % 2) * 50; 
    return {
      ...n,
      x: width/2 + Math.cos(angle) * radius,
      y: height/2 + Math.sin(angle) * radius
    };
  });

  const links = data.links.map(l => {
    const sourceNode = nodes.find(n => n.id === l.source);
    const targetNode = nodes.find(n => n.id === l.target);
    return { ...l, sourceNode, targetNode };
  }).filter(l => l.sourceNode && l.targetNode);

  const handleZoomIn = () => setZoom(prev => Math.min(prev + 0.2, 2.5));
  const handleZoomOut = () => setZoom(prev => Math.max(prev - 0.2, 0.5));
  
  return (
    <Card className="h-full flex flex-col relative overflow-hidden group">
      <CardHeader className="absolute top-0 left-0 right-0 z-10 pointer-events-none bg-gradient-to-b from-slate-900 via-slate-900/80 to-transparent pb-10">
        <div className="pointer-events-auto flex justify-between items-center">
          <CardTitle className="flex items-center gap-2">
            <Network className="h-5 w-5 text-indigo-400" />
            Knowledge Graph Explorer
          </CardTitle>
          <div className="flex gap-1 bg-slate-800 rounded-md border border-slate-700 p-1">
            <Button variant="ghost" size="icon" className="h-6 w-6 rounded text-slate-300" onClick={handleZoomOut}><ZoomOut className="h-4 w-4" /></Button>
            <Button variant="ghost" size="icon" className="h-6 w-6 rounded text-slate-300" onClick={() => setZoom(1)}><Maximize className="h-3 w-3" /></Button>
            <Button variant="ghost" size="icon" className="h-6 w-6 rounded text-slate-300" onClick={handleZoomIn}><ZoomIn className="h-4 w-4" /></Button>
          </div>
        </div>
      </CardHeader>
      
      <div className="flex-1 bg-slate-950 cursor-grab active:cursor-grabbing overflow-hidden relative">
        <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} className="w-full h-full touch-none">
          <g style={{ transform: `scale(${zoom})`, transformOrigin: 'center', transition: 'transform 0.2s ease' }}>
            
            {/* Draw Links */}
            {links.map((link, idx) => (
              <g key={`link-${idx}`}>
                <line 
                  x1={link.sourceNode.x} y1={link.sourceNode.y}
                  x2={link.targetNode.x} y2={link.targetNode.y}
                  stroke={selectedNode && (selectedNode.id === link.source || selectedNode.id === link.target) ? "#818cf8" : "#334155"}
                  strokeWidth={selectedNode && (selectedNode.id === link.source || selectedNode.id === link.target) ? 2 : 1}
                  className="transition-all duration-300"
                />
                <text 
                  x={(link.sourceNode.x + link.targetNode.x)/2} 
                  y={(link.sourceNode.y + link.targetNode.y)/2 - 5}
                  fill="#64748b"
                  fontSize="8"
                  textAnchor="middle"
                  className={selectedNode && (selectedNode.id === link.source || selectedNode.id === link.target) ? "opacity-100 font-bold" : "opacity-0 group-hover:opacity-100 transition-opacity"}
                >
                  {link.label}
                </text>
              </g>
            ))}

            {/* Draw Nodes */}
            {nodes.map((node) => {
              const isSelected = selectedNode?.id === node.id;
              let fill = "#3b82f6"; // default equipment
              if (node.group === 'Document') fill = "#10b981";
              if (node.group === 'RCA') fill = "#f59e0b";
              if (node.group === 'Concept') fill = "#8b5cf6";
              if (node.group === 'Person') fill = "#ec4899";

              return (
                <g 
                  key={node.id} 
                  transform={`translate(${node.x}, ${node.y})`}
                  onClick={() => setSelectedNode(node)}
                  className="cursor-pointer transition-transform duration-200 hover:scale-110"
                >
                  <circle 
                    r={node.val + (isSelected ? 4 : 0)} 
                    fill={fill}
                    stroke={isSelected ? "#fff" : "transparent"}
                    strokeWidth={isSelected ? 2 : 0}
                    className="transition-all duration-200 shadow-xl"
                  />
                  <text 
                    y={node.val + 12} 
                    fill={isSelected ? "#f8fafc" : "#94a3b8"} 
                    fontSize={isSelected ? "11" : "10"}
                    fontWeight={isSelected ? "bold" : "normal"}
                    textAnchor="middle"
                    className="pointer-events-none transition-colors"
                  >
                    {node.label}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>

        {/* Selected Node Details Panel overlay */}
        {selectedNode && (
          <div className="absolute right-4 bottom-4 w-64 bg-slate-900/90 backdrop-blur border border-slate-700 rounded-lg p-4 shadow-industrial-lg z-20">
            <div className="flex justify-between items-start mb-2">
              <h4 className="text-sm font-bold text-slate-100">{selectedNode.label}</h4>
              <Badge variant="outline" className="text-[10px]">{selectedNode.group}</Badge>
            </div>
            <p className="text-xs text-slate-400 mb-3 font-mono">ID: {selectedNode.id}</p>
            <div className="text-xs text-slate-300 mb-2">Connected Entities:</div>
            <ul className="space-y-1">
              {links.filter(l => l.source === selectedNode.id || l.target === selectedNode.id).map((l, i) => {
                const isSource = l.source === selectedNode.id;
                const other = isSource ? l.targetNode : l.sourceNode;
                return (
                  <li key={i} className="text-xs flex justify-between items-center bg-slate-800 rounded px-2 py-1">
                    <span className="text-slate-400 text-[10px] uppercase">{isSource ? 'Out' : 'In'}: {l.label}</span>
                    <span className="truncate ml-2 max-w-[100px] text-blue-300 cursor-pointer hover:underline" onClick={(e) => { e.stopPropagation(); setSelectedNode(other); }}>{other.label}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
}
