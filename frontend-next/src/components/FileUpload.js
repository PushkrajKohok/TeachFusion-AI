"use client";
import { useState, useRef } from "react";

export default function FileUpload({ onUpload }) {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [msg, setMsg] = useState(null);
  const inputRef = useRef(null);

  function addFiles(newFiles) {
    const arr = Array.from(newFiles).filter(
      (f) => f.name.endsWith(".pdf") || f.name.endsWith(".docx")
    );
    setFiles((prev) => [...prev, ...arr]);
  }

  function removeFile(idx) {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  }

  async function handleUpload() {
    if (!files.length) return;
    setUploading(true);
    setMsg(null);
    try {
      await onUpload(files);
      setMsg({ type: "success", text: `${files.length} file(s) uploaded!` });
      setFiles([]);
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="section-card glass">
      <div className="section-heading">
        <span className="icon">📄</span> Upload Course Materials
      </div>

      <div
        className={`upload-zone ${dragOver ? "drag-over" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          addFiles(e.dataTransfer.files);
        }}
      >
        <div className="upload-icon">📁</div>
        <p className="upload-text">
          Drag & drop files here, or <strong>click to browse</strong>
        </p>
        <p className="text-sm text-muted mt-sm">PDF and DOCX supported</p>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          multiple
          hidden
          onChange={(e) => addFiles(e.target.files)}
        />
      </div>

      {files.length > 0 && (
        <>
          <div className="file-list">
            {files.map((f, i) => (
              <div key={i} className="file-item">
                <span>📎 {f.name}</span>
                <button className="remove-btn" onClick={() => removeFile(i)}>
                  ✕
                </button>
              </div>
            ))}
          </div>
          <div className="action-row">
            <button
              className="btn btn-primary"
              onClick={handleUpload}
              disabled={uploading}
            >
              {uploading ? <span className="spinner" /> : `Upload ${files.length} file(s)`}
            </button>
          </div>
        </>
      )}

      {msg && (
        <div className={`alert alert-${msg.type} mt-md`}>{msg.text}</div>
      )}
    </div>
  );
}
