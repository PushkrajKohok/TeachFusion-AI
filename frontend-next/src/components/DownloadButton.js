"use client";

export default function DownloadButton({ url }) {
  return (
    <div className="download-banner">
      <p>🎉 Your PowerPoint presentation is ready!</p>
      <a
        href={url}
        download
        className="btn btn-download"
        style={{ textDecoration: "none", display: "inline-block" }}
      >
        📥 Download PowerPoint (.pptx)
      </a>
    </div>
  );
}
