from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.services.pipeline_tasks.llm_analysis import _calibrate_role_positioning


def test_calibrate_role_positioning_prefers_engineering_for_technical_resume():
    result = {
        "role_positioning": {
            "current_resume_read": "Your resume currently reads as a Data Analyst profile.",
            "better_fit_roles": ["Data Analyst", "Business Analyst"],
        }
    }
    resume_text = (
        "Built full-stack systems using Python, FastAPI, Docker, Kubernetes, and Terraform. "
        "Implemented API services, CI/CD automation, and AI inference pipelines on AWS."
    )
    resume_skills = ["python", "fastapi", "docker", "kubernetes", "terraform", "api", "ci/cd", "aws"]

    _calibrate_role_positioning(result, resume_text, resume_skills)

    current_read = result["role_positioning"]["current_resume_read"].lower()
    assert "engineer" in current_read
    assert "data analyst" not in current_read


def test_calibrate_role_positioning_preserves_lab_technician_context():
    result = {
        "role_positioning": {
            "current_resume_read": "Your resume currently reads as a Data Analyst profile.",
            "better_fit_roles": ["Data Analyst"],
        }
    }
    resume_text = (
        "Performed sample preparation, assay execution, and quality control in a laboratory environment. "
        "Managed specimen handling and LIMS records with strict SOP compliance."
    )
    resume_skills = ["sample preparation", "quality control", "laboratory", "assay", "specimen", "lims"]

    _calibrate_role_positioning(result, resume_text, resume_skills)

    current_read = result["role_positioning"]["current_resume_read"].lower()
    assert "laboratory technician" in current_read


def test_calibrate_role_positioning_fills_missing_roles_when_llm_omits():
    result = {
        "role_positioning": {
            "current_resume_read": "",
            "better_fit_roles": [],
        }
    }
    resume_text = (
        "Created dashboards in Tableau and Power BI, wrote SQL for KPI reporting, "
        "and delivered stakeholder insights from weekly business reviews."
    )
    resume_skills = ["tableau", "power bi", "sql", "kpi", "stakeholder", "dashboard"]

    _calibrate_role_positioning(result, resume_text, resume_skills)

    assert result["role_positioning"]["better_fit_roles"]
