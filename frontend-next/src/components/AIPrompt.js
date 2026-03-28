"use client";
import { useState } from "react";

export default function AIPrompt({ onGenerate, onRefine, loading }) {
  const [prompt, setPrompt] = useState("");

  return (
    <div className="section-card glass">
      <div className="section-heading">
        <span className="icon">🤖</span> Instruct AI Assistant
      </div>

      <textarea
        className="input-field"
        placeholder="e.g. Generate a teaching plan for Introduction to Psychology and create a PowerPoint presentation..."
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        rows={4}
      />

      <div className="action-row">
        <button
          className="btn btn-primary"
          disabled={loading || !prompt.trim()}
          onClick={() => onGenerate(prompt)}
        >
          {loading ? (
            <>
              <span className="spinner" /> Generating...
            </>
          ) : (
            "⚡ Generate Original"
          )}
        </button>
        <button
          className="btn btn-secondary"
          disabled={loading || !prompt.trim()}
          onClick={() => onRefine(prompt)}
        >
          🔄 Refine Existing
        </button>
      </div>
    </div>
  );
}
