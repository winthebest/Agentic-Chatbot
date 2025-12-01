import { useState } from "react";
import ChatWindow from "./components/ChatWindow";
import FileUploader from "./components/FileUploader";
import SessionSidebar from "./components/SessionSidebar";

export default function App() {
  const [activeTab, setActiveTab] = useState("chat");
  const [currentSessionId, setCurrentSessionId] = useState(null);

  const handleSessionSelect = (sessionId) => {
    setCurrentSessionId(sessionId);
  };

  const handleNewSession = (sessionId) => {
    setCurrentSessionId(sessionId);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-100 via-slate-200 to-slate-300 flex">
      {/* Session Sidebar */}
      {activeTab === "chat" && (
        <SessionSidebar
          currentSessionId={currentSessionId}
          onSessionSelect={handleSessionSelect}
          onNewSession={handleNewSession}
        />
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        <div className="px-4 py-6">
          <div className="max-w-7xl mx-auto">
            {/* Tab Navigation */}
            <div className="flex gap-2 mb-6 justify-center">
              <button
                onClick={() => setActiveTab("chat")}
                className={`px-6 py-2 rounded-lg font-medium transition ${
                  activeTab === "chat"
                    ? "bg-slate-900 text-white"
                    : "bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                💬 Chat
              </button>
              <button
                onClick={() => setActiveTab("documents")}
                className={`px-6 py-2 rounded-lg font-medium transition ${
                  activeTab === "documents"
                    ? "bg-slate-900 text-white"
                    : "bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                📄 Documents
              </button>
            </div>

            {/* Content */}
            <div className="flex justify-center">
              {activeTab === "chat" ? (
                <ChatWindow sessionId={currentSessionId} />
              ) : (
                <FileUploader />
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

