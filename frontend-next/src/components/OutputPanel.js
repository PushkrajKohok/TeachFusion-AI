"use client";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import DownloadButton from "./DownloadButton";

export default function OutputPanel({ content, downloadUrl, loading }) {
  if (loading) {
    return (
      <div className="output-panel">
        <div className="loading-overlay">
          <div className="spinner spinner-lg" />
          <p className="loading-text">
            Multi-agent reasoning in progress...<br />
            Consulting Psychology &amp; Course experts
          </p>
        </div>
      </div>
    );
  }

  if (!content) return null;

  return (
    <div className="output-panel">
      <div className="output-header">
        <span style={{ fontSize: "1.4rem" }}>📚</span>
        <h2>Generated Output</h2>
      </div>

      <div className="section-card glass">
        <div className="md-output">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {content}
          </ReactMarkdown>
        </div>
      </div>

      {downloadUrl && <DownloadButton url={downloadUrl} />}
    </div>
  );
}
