"""Data Security & Protection dashboard module."""
import json
import subprocess
from datetime import datetime

import pandas as pd

from app.components.charts import (
    bar_chart,
    donut_chart,
    status_donut_chart,
)
from app.theme import THEME
from src.config import ROOT


def run_security_scan() -> dict:
    """Run local security checks and return results."""
    results = {
        "timestamp": datetime.now().isoformat(),
        "gitignore_check": check_gitignore(),
        "env_file_check": check_env_files(),
        "secrets_scan": scan_secrets(),
        "large_files_check": check_large_files(),
        "dependency_audit": run_dependency_audit(),
        "raw_data_check": check_raw_data_tracking(),
        "sql_injection_check": check_sql_patterns(),
        "error_handling_check": check_error_handling(),
        "config_defaults_check": check_config_defaults(),
        "retention_docs_check": check_retention_docs_check(),
        "access_control_docs_check": check_access_control_docs_check(),
    }
    return results


def check_gitignore() -> dict:
    """Check .gitignore for security best practices."""
    gitignore_path = ROOT / ".gitignore"
    if not gitignore_path.exists():
        return {"status": "failed", "details": ".gitignore not found", "severity": "high"}
    
    content = gitignore_path.read_text()
    checks = {
        "excludes_env": ".env" in content,
        "excludes_venv": ".venv" in content or "venv/" in content,
        "excludes_pycache": "__pycache__" in content,
        "excludes_raw_data": "data/raw/" in content,
        "excludes_models": "models/trained/" in content,
        "excludes_secrets": "*.key" in content or "*.token" in content,
    }
    passed = sum(checks.values())
    total = len(checks)
    return {
        "status": "passed" if passed == total else "partial",
        "details": f"{passed}/{total} checks passed",
        "checks": checks,
        "severity": "medium" if passed < total else "info",
    }


def check_env_files() -> dict:
    """Check for .env files in repository."""
    env_files = list(ROOT.rglob(".env*"))
    tracked_env = [f for f in env_files if not any(p in f.parts for p in [".git", ".venv", "venv"])]
    if tracked_env:
        return {"status": "failed", "details": f"Found {len(tracked_env)} .env file(s) in repo", "files": [str(f.relative_to(ROOT)) for f in tracked_env], "severity": "high"}
    return {"status": "passed", "details": "No .env files in repository", "severity": "info"}


def scan_secrets() -> dict:
    """Basic secret pattern scan in source files."""
    secret_patterns = [
        r"api[_-]?key\s*[:=]\s*[\"'][a-zA-Z0-9_-]{20,}[\"']",
        r"password\s*[:=]\s*[\"'][^\"']{8,}[\"']",
        r"token\s*[:=]\s*[\"'][a-zA-Z0-9_-]{20,}[\"']",
        r"secret\s*[:=]\s*[\"'][a-zA-Z0-9_-]{20,}[\"']",
        r"aws[_-]?access[_-]?key\s*[:=]",
        r"-----BEGIN (RSA |EC )?PRIVATE KEY-----",
    ]
    import re
    findings = []
    for py_file in ROOT.rglob("*.py"):
        if ".venv" in py_file.parts or "venv" in py_file.parts or ".git" in py_file.parts:
            continue
        try:
            content = py_file.read_text()
            for pattern in secret_patterns:
                matches = re.finditer(pattern, content, re.IGNORECASE)
                for m in matches:
                    line_no = content[:m.start()].count("\n") + 1
                    findings.append({
                        "file": str(py_file.relative_to(ROOT)),
                        "line": line_no,
                        "pattern": pattern,
                        "context": content.splitlines()[line_no - 1].strip()[:80],
                    })
        except (OSError, UnicodeDecodeError):
            continue
    return {
        "status": "passed" if not findings else "failed",
        "details": f"{len(findings)} potential secret(s) found",
        "findings": findings,
        "severity": "high" if findings else "info",
    }


def check_large_files() -> dict:
    """Check for large files that shouldn't be in git."""
    large_files = []
    for f in ROOT.rglob("*"):
        if f.is_file() and not any(p in f.parts for p in [".git", ".venv", "venv"]):
            try:
                size_mb = f.stat().st_size / (1024 * 1024)
                if size_mb > 50:
                    large_files.append({"file": str(f.relative_to(ROOT)), "size_mb": round(size_mb, 1)})
            except (OSError, PermissionError):
                continue
    return {
        "status": "passed" if not large_files else "warning",
        "details": f"{len(large_files)} file(s) > 50MB",
        "files": large_files,
        "severity": "medium" if large_files else "info",
    }


def check_raw_data_tracking() -> dict:
    """Check if raw data is properly excluded from git."""
    raw_data_files = list((ROOT / "data" / "raw").rglob("*")) if (ROOT / "data" / "raw").exists() else []
    tracked_raw = [f for f in raw_data_files if f.is_file()]
    return {
        "status": "passed" if not tracked_raw else "warning",
        "details": f"{len(tracked_raw)} raw data file(s) present (should be gitignored)",
        "files": [str(f.relative_to(ROOT)) for f in tracked_raw[:10]],
        "severity": "medium" if tracked_raw else "info",
    }


def run_dependency_audit() -> dict:
    """Run pip-audit or similar for dependency vulnerabilities."""
    try:
        result = subprocess.run(
            ["python", "-m", "pip_audit", "--format=json"],
            capture_output=True, text=True, timeout=120, check=False
        )
        if result.returncode == 0:
            vulns = json.loads(result.stdout)
            return {
                "status": "passed" if not vulns else "failed",
                "details": f"{len(vulns)} vulnerability(ies) found",
                "vulnerabilities": vulns,
                "severity": "high" if vulns else "info",
            }
        else:
            # pip-audit not available or error
            return {"status": "not_assessed", "details": "pip-audit not available or failed", "severity": "info"}
    except FileNotFoundError:
        return {"status": "not_assessed", "details": "pip-audit not installed", "severity": "info"}
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError) as e:
        return {"status": "error", "details": str(e), "severity": "info"}


def check_sql_patterns() -> dict:
    """Check for potential SQL injection patterns."""
    import re
    patterns = [
        r"execute\s*\(\s*f[\"']",
        r"cursor\.execute\s*\(\s*[\"'].*%.*[\"']\s*%",
        r"\.format\s*\(.*\)\s*\)\s*;",
    ]
    findings = []
    for py_file in ROOT.rglob("*.py"):
        if ".venv" in py_file.parts or "venv" in py_file.parts or ".git" in py_file.parts:
            continue
        try:
            content = py_file.read_text()
            for pattern in patterns:
                for m in re.finditer(pattern, content):
                    line_no = content[:m.start()].count("\n") + 1
                    findings.append({
                        "file": str(py_file.relative_to(ROOT)),
                        "line": line_no,
                        "context": content.splitlines()[line_no - 1].strip()[:80],
                    })
        except (OSError, UnicodeDecodeError):
            continue
    return {
        "status": "passed" if not findings else "warning",
        "details": f"{len(findings)} potential SQL injection pattern(s)",
        "findings": findings,
        "severity": "medium" if findings else "info",
    }


def check_error_handling() -> dict:
    """Check for bare except clauses that might leak info."""
    import re
    findings = []
    for py_file in ROOT.rglob("*.py"):
        if ".venv" in py_file.parts or "venv" in py_file.parts or ".git" in py_file.parts:
            continue
        try:
            content = py_file.read_text()
            # Look for bare except: or except Exception as e: followed by print/log of e
            for m in re.finditer(r"except\s+Exception\s+as\s+\w+:", content):
                line_no = content[:m.start()].count("\n") + 1
                context = "\n".join(content.splitlines()[line_no - 1:line_no + 3])
                if "print" in context or "log" in context:
                    findings.append({
                        "file": str(py_file.relative_to(ROOT)),
                        "line": line_no,
                        "context": context[:120],
                    })
        except (OSError, UnicodeDecodeError):
            continue
    return {
        "status": "passed" if not findings else "warning",
        "details": f"{len(findings)} potential error info leakage(s)",
        "findings": findings,
        "severity": "low" if findings else "info",
    }


def check_config_defaults() -> dict:
    """Check for insecure configuration defaults."""
    findings = []
    config_files = list(ROOT.rglob("*.py")) + list(ROOT.rglob("*.json")) + list(ROOT.rglob("*.yaml")) + list(ROOT.rglob("*.yml"))
    for f in config_files:
        if ".venv" in f.parts or "venv" in f.parts or ".git" in f.parts:
            continue
        try:
            content = f.read_text()
            if r"debug\s*=\s*true" in content.lower() or r"DEBUG\s*=\s*True" in content:
                findings.append({"file": str(f.relative_to(ROOT)), "issue": "Debug mode enabled"})
            if "secret_key" in content.lower() and "changeme" in content.lower():
                findings.append({"file": str(f.relative_to(ROOT)), "issue": "Default secret key"})
        except (OSError, UnicodeDecodeError):
            continue
    return {
        "status": "passed" if not findings else "warning",
        "details": f"{len(findings)} insecure config default(s)",
        "findings": findings,
        "severity": "medium" if findings else "info",
    }


def check_retention_docs_check() -> dict:
    """Check for data retention documentation."""
    retention_files = list(ROOT.rglob("*retention*")) + list(ROOT.rglob("*RETENTION*"))
    has_docs = len(retention_files) > 0
    return {
        "status": "passed" if has_docs else "not_verified",
        "details": "Retention policy documented" if has_docs else "No retention policy found",
        "severity": "info",
    }


def check_access_control_docs_check() -> dict:
    """Check for access control documentation."""
    access_files = list(ROOT.rglob("*access*control*")) + list(ROOT.rglob("*ACCESS*CONTROL*"))
    has_docs = len(access_files) > 0
    return {
        "status": "passed" if has_docs else "not_verified",
        "details": "Access control documented" if has_docs else "No access control policy found",
        "severity": "info",
    }


def classify_dataset_sensitivity() -> pd.DataFrame:
    """Classify datasets by sensitivity."""
    from src.dataset_registry import read_registry
    reg = read_registry()
    rows = []
    for r in reg:
        ds_id = r.get("dataset_id", "")
        # Simple classification based on data type
        if "employee" in ds_id.lower() or "hr" in ds_id.lower() or "workforce" in ds_id.lower():
            sensitivity = "High - Personal Data"
        elif "finance" in ds_id.lower() or "financial" in ds_id.lower():
            sensitivity = "High - Financial"
        elif "sustainability" in ds_id.lower() or "energy" in ds_id.lower() or "manufacturing" in ds_id.lower() or "productivity" in ds_id.lower():
            sensitivity = "Medium - Operational"
        elif "quality" in ds_id.lower() or "defect" in ds_id.lower():
            sensitivity = "Low - Technical"
        elif "supply" in ds_id.lower() or "trade" in ds_id.lower():
            sensitivity = "Low - Public Trade Data"
        else:
            sensitivity = "Unknown"
        rows.append({
            "dataset_id": ds_id,
            "dataset_name": r.get("dataset_name", ""),
            "publisher": r.get("publisher", ""),
            "sensitivity": sensitivity,
            "acquisition_status": r.get("acquisition_status", ""),
            "restrictions": r.get("restrictions", ""),
        })
    return pd.DataFrame(rows)


def render_data_security_dashboard():
    """Render the Data Security & Protection dashboard page."""
    import streamlit as st

    from app.theme import (
        chart_container,
        empty_state,
        inject_theme,
        section_header,
    )
    
    inject_theme()
    st.title("Data Security & Protection Posture")
    st.caption("Project security posture and data protection assessment — NOT a MAS Holdings corporate security dashboard")
    
    # Run security scan
    with st.spinner("Running security assessment..."):
        scan_results = run_security_scan()
    
    # Security Overview KPIs
    checks = {k: v for k, v in scan_results.items() if k != "timestamp" and isinstance(v, dict) and "status" in v}
    passed = sum(1 for v in checks.values() if v["status"] == "passed")
    failed = sum(1 for v in checks.values() if v["status"] == "failed")
    warning = sum(1 for v in checks.values() if v["status"] == "warning")
    not_assessed = sum(1 for v in checks.values() if v["status"] in ("not_assessed", "not_verified", "error"))
    
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Controls Assessed", len(checks))
    c2.metric("Passed", passed, delta_color="normal")
    c3.metric("Failed", failed, delta_color="inverse" if failed else "normal")
    c4.metric("Warnings / Not Assessed", warning + not_assessed)
    
    st.markdown("---")
    
    # Security Posture Visualisations
    section_header("Security Posture", "Control status and findings overview")
    
    col1, col2 = st.columns(2)
    with col1:
        status_counts = {"Passed": passed, "Failed": failed, "Warning": warning, "Not Assessed": not_assessed}
        fig = status_donut_chart(
            status_counts, "Security Control Status",
            color_map={"Passed": THEME.success, "Failed": THEME.danger, "Warning": THEME.warning, "Not Assessed": THEME.grey_500}
        )
        chart_container(fig, "Security Control Status")
    
    with col2:
        # Findings by severity
        sev_counts = {"High": 0, "Medium": 0, "Low": 0, "Info": 0}
        for v in checks.values():
            sev = v.get("severity", "info").title()
            if sev in sev_counts:
                sev_counts[sev] += 1
        fig = bar_chart(pd.DataFrame({"severity": list(sev_counts.keys()), "count": list(sev_counts.values())}),
                       "severity", "count", "Findings by Severity")
        chart_container(fig, "Findings by Severity")
    
    st.markdown("---")
    
    # Detailed Control Checks
    section_header("Security Control Checks", "Detailed assessment of each security control")
    
    control_details = []
    for check_id, result in checks.items():
        control_details.append({
            "Control": check_id.replace("_", " ").title(),
            "Status": result["status"].title(),
            "Severity": result.get("severity", "info").title(),
            "Details": result.get("details", ""),
        })
    control_df = pd.DataFrame(control_details)
    
    # Color-code the dataframe
    def style_status(val):
        if val == "Passed":
            return "background-color: #E8F5E9; color: #2E7D32"
        elif val == "Failed":
            return "background-color: #FFEBEE; color: #C62828"
        elif val == "Warning":
            return "background-color: #FFF8E1; color: #F57F17"
        return "background-color: #F5F5F5; color: #757575"
    
    st.dataframe(
        control_df.style.applymap(style_status, subset=["Status"]),
        use_container_width=True, hide_index=True
    )
    
    # Expandable findings
    for check_id, result in checks.items():
        if result.get("findings") or result.get("vulnerabilities") or result.get("files"):
            with st.expander(f"Details: {check_id.replace('_', ' ').title()}"):
                st.write(f"**Status:** {result['status'].title()} | **Severity:** {result.get('severity', 'info').title()}")
                st.write(result.get("details", ""))
                if result.get("findings"):
                    st.dataframe(pd.DataFrame(result["findings"]), use_container_width=True, hide_index=True)
                if result.get("vulnerabilities"):
                    st.dataframe(pd.DataFrame(result["vulnerabilities"]), use_container_width=True, hide_index=True)
                if result.get("files"):
                    for f in result["files"]:
                        st.code(f)
    
    st.markdown("---")
    
    # Dataset Sensitivity Classification
    section_header("Data Protection", "Dataset sensitivity classification and handling")
    
    sens_df = classify_dataset_sensitivity()
    if not sens_df.empty:
        col1, col2 = st.columns(2)
        with col1:
            sens_counts = sens_df["sensitivity"].value_counts().reset_index()
            sens_counts.columns = ["sensitivity", "count"]
            fig = donut_chart(sens_counts, "count", "sensitivity", "Dataset Sensitivity Distribution", max_categories=8)
            chart_container(fig, "Dataset Sensitivity Distribution")
        with col2:
            status_counts = sens_df["acquisition_status"].value_counts().reset_index()
            status_counts.columns = ["status", "count"]
            fig = donut_chart(status_counts, "count", "status", "Dataset Acquisition Status")
            chart_container(fig, "Dataset Acquisition Status")
        
        st.dataframe(sens_df, use_container_width=True, hide_index=True)
    else:
        empty_state("No datasets registered for sensitivity classification.")
    
    st.markdown("---")
    
    # Security Limitations
    section_header("Security Limitations", "Areas where security monitoring is not configured")
    
    limitations = [
        "No authentication/authorisation logs captured (no auth system implemented)",
        "No network traffic monitoring (local development environment)",
        "No intrusion detection system deployed",
        "No security incident response plan documented",
        "Dependency vulnerability scanning requires pip-audit installation",
        "No automated secret scanning in CI/CD pipeline",
        "No data loss prevention (DLP) controls implemented",
        "No penetration testing performed",
    ]
    for lim in limitations:
        st.markdown(f"- ⚠️ {lim}")
    
    # Export security report
    if st.button("Export Security Report (JSON)"):
        report = {
            "generated_at": scan_results["timestamp"],
            "project": "Sri Lanka Apparel Intelligence Platform",
            "disclaimer": "Project security posture assessment only. Not a MAS Holdings corporate security assessment.",
            "summary": {
                "controls_assessed": len(checks),
                "passed": passed,
                "failed": failed,
                "warning": warning,
                "not_assessed": not_assessed,
            },
            "controls": {k: {kk: vv for kk, vv in v.items() if kk != "vulnerabilities"} for k, v in checks.items()},
            "dataset_sensitivity": sens_df.to_dict(orient="records") if not sens_df.empty else [],
        }
        st.download_button(
            "Download Security Report",
            data=json.dumps(report, indent=2),
            file_name=f"security_report_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json"
        )

