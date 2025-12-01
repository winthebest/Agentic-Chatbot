import { useEffect, useState } from "react";
import { getSessionMemories } from "../api/session";

export default function MemoryHighlights({ sessionId }) {
  const [memories, setMemories] = useState([]);
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (sessionId) {
      loadMemories();
    } else {
      setMemories([]);
    }
  }, [sessionId]);

  const loadMemories = async () => {
    if (!sessionId) return;

    try {
      setLoading(true);
      const data = await getSessionMemories(sessionId, 10);
      setMemories(data);
    } catch (err) {
      console.error("Error loading memories:", err);
    } finally {
      setLoading(false);
    }
  };

  const getMemoryIcon = (type) => {
    const icons = {
      fact: "📝",
      preference: "⭐",
      context: "💭",
    };
    return icons[type] || "🧠";
  };

  const getMemoryColor = (type) => {
    const colors = {
      fact: "bg-blue-50 border-blue-200",
      preference: "bg-purple-50 border-purple-200",
      context: "bg-green-50 border-green-200",
    };
    return colors[type] || "bg-slate-50 border-slate-200";
  };

  if (!sessionId || memories.length === 0) {
    return null;
  }

  return (
    <div className="mt-4">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-2 text-sm font-medium text-slate-700 hover:bg-slate-50 rounded-lg transition"
      >
        <span className="flex items-center gap-2">
          <span>🧠</span>
          <span>Memories ({memories.length})</span>
        </span>
        <svg
          className={`w-4 h-4 transition-transform ${expanded ? "rotate-180" : ""}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="mt-2 space-y-2">
          {loading ? (
            <div className="text-xs text-slate-500 text-center py-2">Loading memories...</div>
          ) : (
            memories.map((memory) => (
              <div
                key={memory.id}
                className={`p-2 rounded-lg border text-xs ${getMemoryColor(memory.memory_type)}`}
              >
                <div className="flex items-start gap-2">
                  <span className="text-base">{getMemoryIcon(memory.memory_type)}</span>
                  <div className="flex-1 min-w-0">
                    <div className="text-slate-700 leading-relaxed">{memory.memory_text}</div>
                    <div className="mt-1 flex items-center gap-2 text-slate-500">
                      <span className="text-[10px]">{memory.memory_type}</span>
                      <span>•</span>
                      <span className="text-[10px]">
                        Score: {(memory.importance_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}

