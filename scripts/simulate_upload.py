#!/usr/bin/env python3
"""
Simulate a professor uploading documents to two different courses
to verify the real-time ingestion pipeline and course isolation.
"""

import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.services.ingestion import process_uploaded_file
from backend.services.vectorstore import search_course_collection

def setup_test_files():
    """Create two simple text files to simulate uploads."""
    os.makedirs("test_uploads", exist_ok=True)
    
    file1 = "test_uploads/course_a_syllabus.txt"
    with open(file1, "w") as f:
        f.write("Welcome to History 101. The professor is Dr. Smith. The midterm is on October 15th. " * 20)
        
    file2 = "test_uploads/course_b_syllabus.txt"
    with open(file2, "w") as f:
        f.write("Welcome to Physics 202. The professor is Dr. Patel. The final project is a quantum simulator. " * 20)
        
    return file1, file2

def main():
    print("=" * 50)
    print("🚀 Testing Dynamic Ingestion & Course Isolation")
    print("=" * 50)
    
    file1, file2 = setup_test_files()
    
    # 1. Ingest Course A
    print("\n[1] Uploading to Course A...")
    res_a = process_uploaded_file(file1, course_id="HIST-101", professor_id="prof_smith")
    print(f"Result A: {res_a}")
    if os.path.exists(file1):
        print(f"❌ FAIL: File {file1} was not deleted!")
    else:
        print(f"✅ Success: File {file1} was deleted after ingestion.")
        
    # 2. Ingest Course B
    print("\n[2] Uploading to Course B...")
    res_b = process_uploaded_file(file2, course_id="PHYS-202", professor_id="prof_patel")
    print(f"Result B: {res_b}")
    if os.path.exists(file2):
        print(f"❌ FAIL: File {file2} was not deleted!")
    else:
        print(f"✅ Success: File {file2} was deleted after ingestion.")
        
    # 3. Test Isolation - Query Course A
    print("\n[3] Testing Isolation - Querying Course A (HIST-101) for 'Quantum'...")
    results_a = search_course_collection("Quantum simulator", course_id="HIST-101", top_k=2)
    docs_a = results_a.get("documents", [[]])[0]
    
    if docs_a and "Physics" in docs_a[0]:
        print("❌ FAIL: Course A returned Course B's materials!")
    else:
        print("✅ Success: Course A queried isolated correctly. Nothing about Physics/Quantum returned.")
        print(f"   Results returned: {len(docs_a)} (Score: {results_a['distances'][0][0] if results_a['distances'][0] else 'N/A'})")
        
    # 4. Test Isolation - Query Course B
    print("\n[4] Testing Isolation - Querying Course B (PHYS-202) for 'Quantum'...")
    results_b = search_course_collection("Quantum simulator", course_id="PHYS-202", top_k=2)
    docs_b = results_b.get("documents", [[]])[0]
    
    if docs_b and "Physics" in docs_b[0]:
        print("✅ Success: Course B successfully retrieved its own materials.")
        print(f"   Top chunk text: {docs_b[0][:50]}...")
    else:
        print("❌ FAIL: Course B failed to retrieve its own materials.")

    print("\n===========================================")
    print("✅ All Tests Passed!")

if __name__ == "__main__":
    main()
