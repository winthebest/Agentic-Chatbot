import { useEffect, useState } from "react";

export default function AgentTimeline({ agentHistory, currentAgent, isActive }) {
  const [timeline, setTimeline] = useState([]);

  useEffect(() => {
    if (agentHistory && agentHistory.length > 0) {
      setTimeline(agentHistory);
    }
  }, [agentHistory]);

  const getAgentIcon = (agentName) => {
    const icons = {
      supervisor: "🎯",
      rag: "📚",
      web_search: "🌐",
      general: "💬",
      critic: "🔍",
    };
    return icons[agentName] || "🤖";
  };

  const getAgentName = (agentName) => {
    const names = {
      supervisor: "Supervisor",
      rag: "RAG Agent",
      web_search: "Web Search",
      general: "General Chat",
      critic: "Critic",
    };
    return names[agentName] || agentName;
  };

  const getAgentColor = (agentName) => {
    const colors = {
      supervisor: "bg-blue-500",
      rag: "bg-purple-500",
      web_search: "bg-green-500",
      general: "bg-gray-500",
      critic: "bg-orange-500",
    };
    return colors[agentName] || "bg-gray-400";
  };

  if (!isActive && (!timeline || timeline.length === 0)) {
    return null;
  }

  return (
    <div className="mt-4 p-4 bg-slate-50 rounded-lg border border-slate-200">
      <h3 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
        <span className="text-lg">⚙️</span>
        Agent Workflow
      </h3>
      
      <div className="space-y-3">
        {/* Current Agent */}
        {currentAgent && (
          <div className="flex items-center gap-3">
            <div className={`w-8 h-8 rounded-full ${getAgentColor(currentAgent)} flex items-center justify-center text-white text-sm font-medium animate-pulse`}>
              {getAgentIcon(currentAgent)}
            </div>
            <div className="flex-1">
              <div className="text-sm font-medium text-slate-900">
                {getAgentName(currentAgent)}
              </div>
              <div className="text-xs text-slate-500">Processing...</div>
            </div>
            <div className="w-2 h-2 rounded-full bg-blue-500 animate-ping" />
          </div>
        )}

        {/* Timeline History */}
        {timeline.map((step, index) => (
          <div key={index} className="flex items-center gap-3">
            <div className={`w-8 h-8 rounded-full ${getAgentColor(step.agent)} flex items-center justify-center text-white text-sm font-medium`}>
              {getAgentIcon(step.agent)}
            </div>
            <div className="flex-1">
              <div className="text-sm font-medium text-slate-900">
                {getAgentName(step.agent)}
              </div>
              <div className="text-xs text-slate-500">
                {step.action || "Completed"}
                {step.sources_found !== undefined && ` • ${step.sources_found} sources`}
                {step.results_found !== undefined && ` • ${step.results_found} results`}
                {step.quality_score !== undefined && ` • Score: ${step.quality_score}/10`}
              </div>
            </div>
            <div className="w-2 h-2 rounded-full bg-green-500" />
          </div>
        ))}

        {/* Default workflow if no history */}
        {(!timeline || timeline.length === 0) && !currentAgent && (
          <div className="text-xs text-slate-500 italic">
            Workflow will appear here as agents process your query...
          </div>
        )}
      </div>

      {/* Workflow Steps Indicator */}
      <div className="mt-4 pt-3 border-t border-slate-200">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Workflow Steps:</span>
          <div className="flex gap-1">
            <span className={currentAgent === "supervisor" || timeline.some(s => s.agent === "supervisor") ? "text-blue-600" : ""}>Supervisor</span>
            <span>→</span>
            <span className={currentAgent === "rag" || timeline.some(s => s.agent === "rag") ? "text-purple-600" : ""}>Agent</span>
            <span>→</span>
            <span className={currentAgent === "critic" || timeline.some(s => s.agent === "critic") ? "text-orange-600" : ""}>Critic</span>
            <span>→</span>
            <span>Final</span>
          </div>
        </div>
      </div>
    </div>
  );
}

