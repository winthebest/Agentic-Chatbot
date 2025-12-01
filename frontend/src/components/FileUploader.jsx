import { useCallback, useEffect, useState } from "react";
import { useDropzone } from "react-dropzone";
import { deleteDocument, getDocuments, uploadDocument } from "../api/upload";

export default function FileUploader() {
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadDocuments = useCallback(async () => {
    try {
      setLoading(true);
      const docs = await getDocuments();
      setDocuments(docs);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const onDrop = useCallback(
    async (acceptedFiles) => {
      if (acceptedFiles.length === 0) return;

      const file = acceptedFiles[0];
      setUploading(true);
      setError("");

      try {
        await uploadDocument(file);
        await loadDocuments();
      } catch (err) {
        setError(err.message);
      } finally {
        setUploading(false);
      }
    },
    [loadDocuments]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      // Documents
      "application/pdf": [".pdf"],
      "text/plain": [".txt"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/markdown": [".md"],
      // Spreadsheets
      "text/csv": [".csv"],
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
      // Code files - use generic text types
      "text/x-python": [".py"],
      "text/javascript": [".js", ".jsx"],
      "text/typescript": [".ts", ".tsx"],
      "text/x-java": [".java"],
      "text/x-c++": [".cpp", ".c", ".h", ".hpp"],
      "text/x-csharp": [".cs"],
      "text/html": [".html", ".htm"],
      "text/css": [".css", ".scss", ".sass"],
      "application/json": [".json"],
      "text/xml": [".xml"],
      "text/x-yaml": [".yaml", ".yml"],
      "text/x-sql": [".sql"],
      "text/x-shellscript": [".sh", ".bash", ".zsh"],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  const handleDelete = async (documentId) => {
    if (!confirm("Bạn có chắc muốn xóa document này?")) return;

    try {
      await deleteDocument(documentId);
      await loadDocuments();
    } catch (err) {
      setError(err.message);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + " " + sizes[i];
  };

  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="bg-white rounded-2xl shadow-lg border border-slate-200 p-6">
        <h2 className="text-xl font-semibold text-slate-900 mb-4">
          Quản lý Documents
        </h2>

        {/* Upload Area */}
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
            isDragActive
              ? "border-slate-900 bg-slate-50"
              : "border-slate-300 hover:border-slate-400"
          } ${uploading ? "opacity-50 cursor-not-allowed" : ""}`}
        >
          <input {...getInputProps()} />
          {uploading ? (
            <div className="space-y-2">
              <div className="inline-block h-8 w-8 border-4 border-slate-900 border-t-transparent rounded-full animate-spin" />
              <p className="text-sm text-slate-600">Đang upload và xử lý...</p>
            </div>
          ) : (
            <div className="space-y-2">
              <svg
                className="mx-auto h-12 w-12 text-slate-400"
                stroke="currentColor"
                fill="none"
                viewBox="0 0 48 48"
              >
                <path
                  d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <p className="text-sm text-slate-600">
                {isDragActive
                  ? "Thả file vào đây..."
                  : "Kéo thả file hoặc click để chọn"}
              </p>
              <p className="text-xs text-slate-500">
                Hỗ trợ: PDF, DOCX, TXT, MD, CSV, XLSX, và code files
              </p>
            </div>
          )}
        </div>

        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
            {error}
          </div>
        )}

        {/* Documents List */}
        <div className="mt-6">
          <h3 className="text-sm font-medium text-slate-700 mb-3">
            Documents đã upload ({documents.length})
          </h3>

          {loading ? (
            <div className="text-center py-8 text-slate-500 text-sm">
              Đang tải...
            </div>
          ) : documents.length === 0 ? (
            <div className="text-center py-8 text-slate-500 text-sm">
              Chưa có documents nào. Upload file để bắt đầu.
            </div>
          ) : (
            <div className="space-y-2">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200 hover:bg-slate-100 transition"
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-900 truncate">
                      {doc.filename}
                    </p>
                    <div className="flex items-center gap-3 mt-1 text-xs text-slate-500">
                      <span>{doc.file_type.toUpperCase()}</span>
                      <span>•</span>
                      <span>{formatFileSize(doc.file_size)}</span>
                      <span>•</span>
                      <span>{doc.num_chunks} chunks</span>
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="ml-4 px-3 py-1.5 text-xs font-medium text-red-600 hover:text-red-700 hover:bg-red-50 rounded-lg transition"
                  >
                    Xóa
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

