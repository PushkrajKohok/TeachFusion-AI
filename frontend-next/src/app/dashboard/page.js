"use client";
import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  isAuthenticated,
  logout,
  getCourses,
  createCourse,
  uploadMaterials,
  generatePlan,
  updatePlan,
} from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import FileUpload from "@/components/FileUpload";
import AIPrompt from "@/components/AIPrompt";
import OutputPanel from "@/components/OutputPanel";
import CreateCourseModal from "@/components/CreateCourseModal";

export default function DashboardPage() {
  const router = useRouter();

  /* ---- state ---- */
  const [courses, setCourses] = useState([]);
  const [activeCourseId, setActiveCourseId] = useState(null);
  const [output, setOutput] = useState("");
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [showModal, setShowModal] = useState(false);

  /* ---- auth guard ---- */
  useEffect(() => {
    if (!isAuthenticated()) router.push("/login");
  }, [router]);

  /* ---- fetch courses ---- */
  const loadCourses = useCallback(async () => {
    try {
      const data = await getCourses();
      setCourses(data);
      if (data.length && !activeCourseId) setActiveCourseId(data[0].id);
    } catch { /* redirect handled by api.js */ }
  }, [activeCourseId]);

  useEffect(() => { loadCourses(); }, [loadCourses]);

  /* ---- handlers ---- */
  async function handleCreateCourse(name, description) {
    await createCourse(name, description);
    await loadCourses();
    setShowModal(false);
  }

  async function handleUpload(files) {
    if (!activeCourseId) return;
    await uploadMaterials(activeCourseId, files);
  }

  function extractDownloadUrl(content) {
    const m = content.match(/\/static\/presentations\/[a-zA-Z0-9_\-\.]+\.pptx/);
    // Use the same-origin /api proxy so the <a download> attribute works
    // (browsers ignore the 'download' attribute on cross-origin links)
    return m ? `/api${m[0]}` : null;
  }

  function cleanContent(content) {
    let c = content;
    c = c.replace(/.*DOWNLOAD_URL.*\n?/g, "");
    c = c.replace(/\[.*?\]\(\/static\/presentations\/.*?\.pptx\)/g, "");
    return c;
  }

  async function handleGenerate(prompt) {
    if (!activeCourseId) return;
    setGenerating(true);
    setOutput("");
    setDownloadUrl(null);
    try {
      const data = await generatePlan(activeCourseId, prompt);
      const content = data.content || "";
      setDownloadUrl(extractDownloadUrl(content));
      setOutput(cleanContent(content));
    } catch (err) {
      setOutput(`**Error:** ${err.message}`);
    } finally {
      setGenerating(false);
    }
  }

  async function handleRefine(prompt) {
    if (!activeCourseId) return;
    setGenerating(true);
    setDownloadUrl(null);
    try {
      const data = await updatePlan(activeCourseId, prompt);
      const content = data.content || "";
      setDownloadUrl(extractDownloadUrl(content));
      setOutput(cleanContent(content));
    } catch (err) {
      setOutput(`**Error:** ${err.message}`);
    } finally {
      setGenerating(false);
    }
  }

  const activeCourse = courses.find((c) => c.id === activeCourseId);

  return (
    <div className="dashboard-layout">
      <Sidebar
        courses={courses}
        activeCourseId={activeCourseId}
        onSelectCourse={setActiveCourseId}
        onCreateCourse={() => setShowModal(true)}
        onLogout={logout}
      />

      <main className="main-content">
        <h1 className="page-title">TeachFusion AI Workspace</h1>
        <p className="page-subtitle">
          {activeCourse
            ? `Active course: ${activeCourse.name}`
            : "Select or create a course to begin"}
        </p>

        {activeCourseId ? (
          <>
            <FileUpload onUpload={handleUpload} />
            <AIPrompt
              onGenerate={handleGenerate}
              onRefine={handleRefine}
              loading={generating}
            />
            <OutputPanel
              content={output}
              downloadUrl={downloadUrl}
              loading={generating}
            />
          </>
        ) : (
          <div className="empty-state">
            <div className="empty-icon">📚</div>
            <p>Create or select a course from the sidebar to get started.</p>
          </div>
        )}
      </main>

      {showModal && (
        <CreateCourseModal
          onClose={() => setShowModal(false)}
          onSubmit={handleCreateCourse}
        />
      )}
    </div>
  );
}
