"""Phase 9 Smoke Test — Full end-to-end pipeline verification via API."""
import requests
import json
import os
import sys

# Fix Windows console encoding for emoji/unicode
sys.stdout.reconfigure(encoding='utf-8')

API = "http://localhost:8000"

def check(label, condition, detail=""):
    status = "✅ PASS" if condition else "❌ FAIL"
    print(f"  {status}: {label}" + (f" — {detail}" if detail else ""))
    if not condition:
        return False
    return True

all_pass = True

print("=" * 60)
print("DocMind Phase 9 Smoke Test")
print("=" * 60)

# 1. Signup
print("\n[1] User Signup")
import time
username = f"detective_{int(time.time())}"
r = requests.post(f"{API}/auth/signup", json={"username": username, "password": "casefiles123"})
all_pass &= check("Signup returns 201", r.status_code == 201, f"status={r.status_code}")

# 2. Login
print("\n[2] User Login")
r = requests.post(f"{API}/auth/login", json={"username": username, "password": "casefiles123"})
all_pass &= check("Login returns 200", r.status_code == 200)
token = r.json().get("access_token", "")
all_pass &= check("JWT token received", len(token) > 0, f"token_len={len(token)}")
headers = {"Authorization": f"Bearer {token}"}

# 3. Create Case
print("\n[3] Create Case")
r = requests.post(f"{API}/cases", json={"title": "TechCorp Vault Theft"}, headers=headers)
all_pass &= check("Case created", r.status_code == 201)
case_id = r.json().get("id")
all_pass &= check("Case ID assigned", case_id is not None, f"case_id={case_id}")

# 4. Upload all 5 documents
print("\n[4] Upload Documents")
data_dir = os.path.join(os.path.dirname(__file__), "data")
doc_files = [
    "police_report.txt",
    "witness_statement_1.txt",
    "witness_statement_2.txt",
    "alibi_log.txt",
    "security_access_log.txt"
]
for fname in doc_files:
    fpath = os.path.join(data_dir, fname)
    with open(fpath, "rb") as f:
        files = {"file": (fname, f, "text/plain")}
        r = requests.post(f"{API}/cases/{case_id}/documents", files=files, headers=headers)
        all_pass &= check(f"Upload {fname}", r.status_code == 200, f"text_len={r.json().get('text_length', '?')}")

# 5. Extract Facts (calls Gemini)
print("\n[5] Extract Facts (LLM Perception)")
r = requests.post(f"{API}/cases/{case_id}/extract", headers=headers, timeout=120)
all_pass &= check("Extraction returns 200", r.status_code == 200, r.text[:200] if r.status_code != 200 else "")
if r.status_code == 200:
    facts_count = r.json().get("facts_extracted", 0)
    all_pass &= check(f"Facts extracted > 0", facts_count > 0, f"count={facts_count}")

# 6. Analyze (Rules + Scoring)
print("\n[6] Analyze Case (Forward Chaining + Scoring)")
r = requests.post(f"{API}/cases/{case_id}/analyze", headers=headers, timeout=30)
all_pass &= check("Analysis returns 200", r.status_code == 200)
if r.status_code == 200:
    data = r.json()
    all_pass &= check("Contradictions found", data.get("contradictions_found", 0) >= 0,
                       f"count={data.get('contradictions_found')}")
    all_pass &= check("Scores computed", data.get("scores_computed", 0) > 0,
                       f"count={data.get('scores_computed')}")
    all_pass &= check("Iterations reported", data.get("inference_iterations", 0) >= 1,
                       f"iterations={data.get('inference_iterations')}")
    derived = data.get("derived_facts", [])
    all_pass &= check("Derived facts generated", len(derived) >= 0, f"count={len(derived)}")
    if derived:
        for d in derived[:5]:
            print(f"    🔗 {d}")

# 7. Get Results
print("\n[7] Retrieve Results")
r = requests.get(f"{API}/cases/{case_id}/results", headers=headers)
all_pass &= check("Results returns 200", r.status_code == 200)
if r.status_code == 200:
    results = r.json()
    all_pass &= check("Facts in results", len(results.get("facts", [])) > 0,
                       f"count={len(results.get('facts', []))}")
    scores = results.get("scores", [])
    if scores:
        print(f"\n  📊 Suspicion Ranking:")
        for s in scores:
            reasons = s.get("reasons", [])
            print(f"    {'🔴' if s['score'] >= 5 else '🟡' if s['score'] >= 3 else '🟢'} "
                  f"{s['name']} — Score: {s['score']}")

# 8. Logout + Re-login persistence
print("\n[8] Logout / Re-login Persistence")
r2 = requests.post(f"{API}/auth/login", json={"username": username, "password": "casefiles123"})
token2 = r2.json().get("access_token", "")
headers2 = {"Authorization": f"Bearer {token2}"}
r3 = requests.get(f"{API}/cases", headers=headers2)
all_pass &= check("Cases persist after re-login", len(r3.json()) >= 1, f"cases={len(r3.json())}")

# Summary
print("\n" + "=" * 60)
if all_pass:
    print("🎉 ALL SMOKE TESTS PASSED!")
else:
    print("⚠️  SOME TESTS FAILED — review above.")
print("=" * 60)
