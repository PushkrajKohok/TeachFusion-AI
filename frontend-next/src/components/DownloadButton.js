"use client";

export default function DownloadButton({ url }) {
  const isVideo = url.toLowerCase().endsWith('.mp4');
  const label = isVideo ? 'Download AI Video (.mp4)' : 'Download PowerPoint (.pptx)';
  const icon = isVideo ? '🎬' : '📥';
  const message = isVideo ? '🎬 Your custom educational video is ready!' : '🎉 Your PowerPoint presentation is ready!';

  return (
    <div className="download-banner">
      <p>{message}</p>
      <a
        href={url}
        download
        className="btn btn-download"
        style={{ textDecoration: "none", display: "inline-block" }}
      >
        {icon} {label}
      </a>
    </div>
  );
}
