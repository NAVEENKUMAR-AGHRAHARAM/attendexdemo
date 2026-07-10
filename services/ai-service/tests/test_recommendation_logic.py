import sys
import types
from pathlib import Path


SERVICE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVICE_ROOT.parents[1]
sys.path.insert(0, str(SERVICE_ROOT))
sys.path.insert(0, str(REPO_ROOT))

if "structlog" not in sys.modules:
    structlog_stub = types.SimpleNamespace(
        get_logger=lambda: types.SimpleNamespace(
            info=lambda *args, **kwargs: None,
            warning=lambda *args, **kwargs: None,
            error=lambda *args, **kwargs: None,
        )
    )
    sys.modules["structlog"] = structlog_stub
if "repositories" not in sys.modules:
    repositories_stub = types.ModuleType("repositories")
    repositories_stub.EmployeeRepository = object
    repositories_stub.RecommendationRepository = object
    sys.modules["repositories"] = repositories_stub
if "shared.db.models.recognition_ai_rest" not in sys.modules:
    ai_models_stub = types.ModuleType("shared.db.models.recognition_ai_rest")
    ai_models_stub.AIRecommendation = object
    sys.modules["shared.db.models.recognition_ai_rest"] = ai_models_stub

from schemas import PromotionReadinessRequest, SkillGapRequest
from services.promotion_service import PromotionService
from services.skill_gap_service import SkillGapService


def test_promotion_category_overdue_for_high_score_and_tenure():
    service = PromotionService.__new__(PromotionService)
    request = PromotionReadinessRequest(
        kpi_percent=95,
        okr_percent=94,
        performance_review_average=9,
        goal_completion=96,
        recognition_points=100,
        tenure_months=48,
        manager_recommendation=1,
        manager_remarks="Excellent leader with consistent impact and ownership.",
    )

    sentiment = service._manager_sentiment(request.manager_remarks)
    score = service._readiness_score(request, sentiment)

    assert score >= 0.78
    assert service._category(score, request.tenure_months) == "OVERDUE"


def test_skill_gap_service_sorts_highest_severity_first():
    service = SkillGapService.__new__(SkillGapService)
    gaps = service._compute_gaps(
        SkillGapRequest(
            goal_completion_by_category={"python": 70, "leadership": 45},
            kpi_by_category={"python": 68, "leadership": 40},
            performance_review_remarks="Needs stronger delegation.",
        )
    )

    assert gaps[0]["skill"] == "leadership"
    assert gaps[0]["severity_score"] > gaps[-1]["severity_score"]
