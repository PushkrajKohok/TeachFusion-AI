"use client";

export default function Sidebar({
  courses,
  activeCourseId,
  onSelectCourse,
  onCreateCourse,
  onLogout,
}) {
  return (
    <aside className="sidebar">
      <div className="brand">⚡ TeachFusion AI</div>

      <div>
        <div className="section-title">Your Courses</div>
        <div className="course-list" style={{ marginTop: 10 }}>
          {courses.length === 0 && (
            <p className="text-sm text-muted">No courses yet.</p>
          )}
          {courses.map((c) => (
            <div
              key={c.id}
              className={`course-item ${c.id === activeCourseId ? "active" : ""}`}
              onClick={() => onSelectCourse(c.id)}
            >
              {c.name}
            </div>
          ))}
        </div>
      </div>

      <button
        className="btn btn-secondary w-full"
        onClick={onCreateCourse}
      >
        + New Course
      </button>

      <div className="sidebar-bottom">
        <button className="btn btn-danger w-full" onClick={onLogout}>
          Logout
        </button>
      </div>
    </aside>
  );
}
