import { useEffect, useRef, useState } from "react";
import { sendMessage } from "../api/chat";
import { getSessionHistory } from "../api/session";
import AgentTimeline from "./AgentTimeline";
import MemoryHighlights from "./MemoryHighlights";

export default function ChatWindow({ sessionId: propSessionId }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState(propSessionId);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [expandedSource, setExpandedSource] = useState(null);
  const [agentHistory, setAgentHistory] = useState([]);
  const [currentAgent, setCurrentAgent] = useState(null);
  const scrollRef = useRef(null);

  // Load session history when sessionId changes
  useEffect(() => {
    if (propSessionId && propSessionId !== sessionId) {
      setSessionId(propSessionId);
      loadSessionHistory(propSessionId);
    } else if (!propSessionId && sessionId) {
      // Clear messages if session is cleared
      setMessages([]);
      setSessionId(null);
    }
  }, [propSessionId]);

  const loadSessionHistory = async (sid) => {
    try {
      const history = await getSessionHistory(sid);
      const formattedMessages = history.flatMap((conv) => [
        { role: "user", content: conv.user_message },
        { role: "assistant", content: conv.bot_message },
      ]);
      setMessages(formattedMessages);
    } catch (err) {
      console.error("Error loading session history:", err);
    }
  };

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!input.trim()) return;

    const newMessage = { role: "user", content: input.trim() };
    setMessages((prev) => [...prev, newMessage]);
    setInput("");
    setError("");
    setLoading(true);

    try {
      const data = await sendMessage({
        message: newMessage.content,
        sessionId,
      });
      setSessionId(data.session_id);
      
      // Update agent info if available
      if (data.agent_history) {
        setAgentHistory(data.agent_history);
      }
      if (data.current_agent) {
        setCurrentAgent(data.current_agent);
      }
      
      // Map history with sources for assistant messages
      const historyWithSources = data.history.map((msg, idx) => {
        const messageData = {
          role: msg.role,
          content: msg.content,
        };
        // Attach sources to the last assistant message if available
        if (msg.role === "assistant" && idx === data.history.length - 1 && data.sources) {
          messageData.sources = data.sources;
        }
        return messageData;
      });
      
      setMessages(historyWithSources);
      setCurrentAgent(null); // Reset after completion
    } catch (err) {
      setError(err.message);
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col max-w-3xl w-full h-[80vh] bg-white/90 rounded-3xl shadow-xl overflow-hidden border border-slate-200">
      <header className="px-6 py-4 bg-gradient-to-r from-slate-900 to-slate-700 text-white">
        <h1 className="text-xl font-semibold">Agentic AI Assistant</h1>
        <p className="text-sm text-slate-200">Multi-agent chat playground</p>
      </header>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-6 py-4 space-y-4 bg-slate-50"
      >
        {messages.length === 0 && (
          <div className="text-center text-slate-500 text-sm">
            Bắt đầu cuộc trò chuyện bằng cách nhập câu hỏi phía dưới.
          </div>
        )}
        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`px-4 py-3 rounded-2xl text-sm leading-relaxed shadow max-w-[85%] ${
                message.role === "user"
                  ? "bg-slate-900 text-white rounded-br-none"
                  : "bg-white text-slate-800 border border-slate-200 rounded-bl-none"
              }`}
            >
              <span className="block text-xs uppercase tracking-wide mb-1 text-slate-400">
                {message.role === "user" ? "Bạn" : "Assistant"}
              </span>
              <div className="whitespace-pre-wrap">{message.content}</div>
              
              {/* RAG Sources */}
              {message.sources && message.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-slate-200">
                  <p className="text-xs font-medium text-slate-600 mb-2">
                    📚 Nguồn tham khảo ({message.sources.length}):
                  </p>
                  <div className="space-y-2">
                    {message.sources.map((source, srcIdx) => (
                      <div key={srcIdx} className="text-xs">
                        <button
                          onClick={() =>
                            setExpandedSource(
                              expandedSource === `${index}-${srcIdx}` ? null : `${index}-${srcIdx}`
                            )
                          }
                          className="text-slate-600 hover:text-slate-900 underline flex items-center gap-1"
                        >
                          <span>
                            {source.metadata?.filename || "Unknown"} 
                            {source.distance !== null && (
                              <span className="text-slate-400 ml-1">
                                ({(1 - source.distance).toFixed(2)})
                              </span>
                            )}
                          </span>
                          <svg
                            className={`h-3 w-3 transition-transform ${
                              expandedSource === `${index}-${srcIdx}` ? "rotate-180" : ""
                            }`}
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={2}
                              d="M19 9l-7 7-7-7"
                            />
                          </svg>
                        </button>
                        {expandedSource === `${index}-${srcIdx}` && (
                          <div className="mt-2 p-2 bg-slate-50 rounded text-slate-700 border border-slate-200 max-h-40 overflow-y-auto">
                            {source.text}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        
        {/* Agent Timeline - Show for last assistant message */}
        {loading && (
          <AgentTimeline 
            agentHistory={agentHistory} 
            currentAgent={currentAgent || "supervisor"}
            isActive={loading}
          />
        )}
        {!loading && messages.length > 0 && messages[messages.length - 1]?.role === "assistant" && agentHistory.length > 0 && (
          <AgentTimeline 
            agentHistory={agentHistory} 
            currentAgent={null}
            isActive={false}
          />
        )}

        {/* Memory Highlights */}
        {sessionId && <MemoryHighlights sessionId={sessionId} />}
      </div>

      {error && (
        <div className="px-6 py-2 text-sm text-red-600 bg-red-50 border-t border-red-100">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="p-4 bg-white border-t border-slate-200">
        <div className="flex items-center gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Nhập câu hỏi của bạn..."
            className="flex-1 rounded-2xl border border-slate-200 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 text-white px-5 py-3 text-sm font-medium hover:bg-slate-800 disabled:opacity-60 disabled:cursor-not-allowed transition"
          >
            {loading && (
              <span className="h-2 w-2 rounded-full bg-white animate-pulse inline-block" />
            )}
            Gửi
          </button>
        </div>
      </form>
    </div>
  );
}

