import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

# STATE INIT
if "token" not in st.session_state:
    st.session_state["token"] = None
if "course_id" not in st.session_state:
    st.session_state["course_id"] = None
if "current_output" not in st.session_state:
    st.session_state["current_output"] = ""
if "prompt_text" not in st.session_state:
    st.session_state["prompt_text"] = ""

def headers():
    return {"Authorization": f"Bearer {st.session_state['token']}"}

def login(email, password):
    res = requests.post(f"{API_URL}/login", data={"username": email, "password": password})
    if res.status_code == 200:
        st.session_state["token"] = res.json().get("access_token")
        st.success("Successfully logged in!")
        st.rerun()
    else:
        st.error(res.json().get("detail", "Login failed"))

def register(name, email, password):
    res = requests.post(f"{API_URL}/register", json={"name": name, "email": email, "password": password})
    if res.status_code == 200:
        st.success("Registration successful! Please login.")
    else:
        st.error(res.json().get("detail", "Registration failed"))

def create_course(name, description):
    res = requests.post(f"{API_URL}/course/create", json={"name": name, "description": description}, headers=headers())
    if res.status_code == 200:
        st.success("Course Created!")
        st.rerun()
    elif res.status_code == 401:
        st.session_state["token"] = None
        st.rerun()
    else:
        st.error(res.json().get("detail", "Course creation failed"))

def load_courses():
    res = requests.get(f"{API_URL}/course", headers=headers())
    if res.status_code == 200:
        return res.json()
    elif res.status_code == 401:
        st.session_state["token"] = None
        st.rerun()
    return []

def upload_material(uploaded_files):
    # Prepare files for multipart/form-data
    # Use 'files' as the key since the backend expects List[UploadFile] = File(...)
    # and FastAPI/Python-multipart usually maps multiple files with the same key
    files_to_send = [
        ("files", (f.name, f.getvalue(), f.type)) for f in uploaded_files
    ]
    data = {"course_id": st.session_state["course_id"]}
    res = requests.post(f"{API_URL}/upload-material", files=files_to_send, data=data, headers=headers())
    if res.status_code == 200:
        st.success(res.json().get("message", "Successfully uploaded material!"))
    elif res.status_code == 401:
        st.session_state["token"] = None
        st.rerun()
    else:
        st.error(res.json().get("detail", "Upload Failed"))

def generate_plan(prompt):
    payload = {"course_id": st.session_state["course_id"], "prompt": prompt}
    res = requests.post(f"{API_URL}/plan/generate-plan", json=payload, headers=headers())
    if res.status_code == 200:
        st.session_state["current_output"] = res.json().get("content", "")
    elif res.status_code == 401:
        st.session_state["token"] = None
        st.rerun()
    else:
        st.error(res.json().get("detail", "Generation Failed"))

def update_plan(prompt):
    payload = {"course_id": st.session_state["course_id"], "prompt": prompt}
    res = requests.put(f"{API_URL}/plan/update", json=payload, headers=headers())
    if res.status_code == 200:
        st.session_state["current_output"] = res.json().get("content", "")
    elif res.status_code == 401:
        st.session_state["token"] = None
        st.rerun()
    else:
        st.error(res.json().get("detail", "Update Failed"))

# ------------- UI LAYOUT -------------
st.set_page_config(page_title="Teaching Assistant AI", layout="wide")

if not st.session_state["token"]:
    st.title("AI Teaching Assistant 📚")
    
    t1, t2 = st.tabs(["Login", "Register"])
    with t1:
        l_email = st.text_input("Email", key="l_email")
        l_password = st.text_input("Password", type="password", key="l_pass")
        if st.button("Login"):
            login(l_email, l_password)
            
    with t2:
        r_name = st.text_input("Full Name", key="r_name")
        r_email = st.text_input("Email", key="r_email")
        r_password = st.text_input("Password", type="password", key="r_pass")
        if st.button("Register"):
            register(r_name, r_email, r_password)
else:
    # --- DASHBOARD SIDEBAR ---
    st.sidebar.title("Dashboard Options")
    
    if st.sidebar.button("Logout"):
        st.session_state["token"] = None
        st.session_state["course_id"] = None
        st.session_state["current_output"] = ""
        st.rerun()
        
    st.sidebar.markdown("---")
    
    courses = load_courses()
    
    if courses:
        st.sidebar.subheader("Select Course")
        options_map = {c["id"]: f"{c['name']}" for c in courses}
        
        # Determine index of currently selected course
        default_idx = 0
        if st.session_state["course_id"] in options_map:
            default_idx = list(options_map.keys()).index(st.session_state["course_id"])
            
        selected_id = st.sidebar.selectbox("Active Course", options=list(options_map.keys()), format_func=lambda x: options_map[x], index=default_idx)
        st.session_state["course_id"] = selected_id
    else:
        st.sidebar.warning("No courses found. Please create one.")
        
    st.sidebar.markdown("### Create New Course")
    with st.sidebar.form("course_form"):
        c_name = st.text_input("Course Name")
        c_desc = st.text_area("Description")
        if st.form_submit_button("Create Course"):
            create_course(c_name, c_desc)

    # --- DASHBOARD MAIN AREA ---
    st.title("Instruction & AI Planning Workspace")
    
    if st.session_state["course_id"]:
        
        # 1. FILE UPLOAD
        st.subheader("1. Upload Context Materials")
        with st.expander("Upload PDF / DOCX"):
            uploaded_files = st.file_uploader("Upload course material documents", type=["pdf", "docx"], accept_multiple_files=True)
            if st.button("Submit Materials"):
                if uploaded_files:
                    with st.spinner(f"Processing {len(uploaded_files)} documents..."):
                        upload_material(uploaded_files)
                else:
                    st.error("Please explicitly select at least one file first.")
                    
        # 2. AI INTERACTION
        st.markdown("---")
        st.subheader("2. Instruct Assistant")
        prompt_input = st.text_area("Enter instruction (e.g. generate slides, quiz, teaching method)", value=st.session_state["prompt_text"], height=100)
        
        col1, col2, _ = st.columns([1, 1, 4])
        with col1:
            if st.button("Generate Original", use_container_width=True):
                if prompt_input.strip():
                    with st.spinner("Generating plan via multiple AI agents..."):
                        st.session_state["prompt_text"] = prompt_input
                        generate_plan(prompt_input)
                else:
                    st.warning("Enter a prompt first.")
                    
        with col2:
            if st.button("Refine / Update existing", use_container_width=True):
                if prompt_input.strip():
                    with st.spinner("Refining current plan..."):
                        st.session_state["prompt_text"] = prompt_input
                        update_plan(prompt_input)
                else:
                    st.warning("Enter a prompt first.")
                    
        # 3. OUTPUT DISPLAY
        if st.session_state["current_output"]:
            st.markdown("---")
            st.subheader("📚 Generated Output:")
            st.markdown(st.session_state["current_output"])

    else:
        st.info("👈 Use the sidebar to create or select a Course ID to begin building materials.")
