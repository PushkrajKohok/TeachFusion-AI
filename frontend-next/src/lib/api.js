/* ============================================================
   API utility — all backend communication in one place
   ============================================================ */

const API = "http://127.0.0.1:8000"; // Direct to backend (avoids Next.js 10MB proxy limit for uploads)

/* ---- helpers ---- */
function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("tf_token");
}
function setToken(t) { localStorage.setItem("tf_token", t); }
function clearToken() { localStorage.removeItem("tf_token"); }

function authHeaders() {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function request(url, opts = {}) {
  const res = await fetch(url, {
    ...opts,
    headers: { ...opts.headers, ...authHeaders() },
  });
  if (res.status === 401) {
    clearToken();
    if (typeof window !== "undefined") window.location.href = "/login";
    throw new Error("Unauthorized");
  }
  return res;
}

/* ---- auth ---- */
export async function login(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(d.detail || "Login failed");
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

export async function register(name, email, password) {
  const res = await fetch(`${API}/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password }),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(d.detail || "Registration failed");
  }
  return res.json();
}

export function logout() {
  clearToken();
  if (typeof window !== "undefined") window.location.href = "/login";
}

export function isAuthenticated() {
  return !!getToken();
}

/* ---- courses ---- */
export async function getCourses() {
  const res = await request(`${API}/course`);
  if (!res.ok) throw new Error("Failed to load courses");
  return res.json();
}

export async function createCourse(name, description) {
  const res = await request(`${API}/course/create`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, description }),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(d.detail || "Course creation failed");
  }
  return res.json();
}

/* ---- materials ---- */
export async function uploadMaterials(courseId, files) {
  const form = new FormData();
  form.append("course_id", courseId);
  files.forEach((f) => form.append("files", f));
  const res = await request(`${API}/upload-material`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    let msg = "Upload failed";
    if (d.detail) {
      msg = typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail);
    }
    throw new Error(msg);
  }
  return res.json();
}

/* ---- plans ---- */
export async function generatePlan(courseId, prompt) {
  const res = await request(`${API}/plan/generate-plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ course_id: courseId, prompt }),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(d.detail || "Generation failed");
  }
  return res.json();
}

export async function updatePlan(courseId, prompt) {
  const res = await request(`${API}/plan/update`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ course_id: courseId, prompt }),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(d.detail || "Update failed");
  }
  return res.json();
}
