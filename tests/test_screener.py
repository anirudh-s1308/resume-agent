import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.screener import ScreeningService
from app.models.schema import CandidateEvaluation


@pytest.mark.asyncio
async def test_screener_evaluate_candidate_success(mock_candidate_eval_factory):
    expected_eval = mock_candidate_eval_factory("Alice Walker", 94, "alice.pdf")

    # Mock response object mimicking Gemini 2.5 structured response
    mock_gemini_response = MagicMock()
    mock_gemini_response.text = expected_eval.model_dump_json()

    with patch("app.services.screener.genai.Client") as mock_client_cls:
        mock_client_instance = MagicMock()
        mock_client_instance.aio.models.generate_content = AsyncMock(return_value=mock_gemini_response)
        mock_client_cls.return_value = mock_client_instance

        service = ScreeningService()
        result = await service.evaluate_candidate(
            jd_text="Looking for Senior Python Developer with Kafka.",
            resume_text="Alice Walker. 7 years Python. Kafka expert.",
            filename="alice.pdf"
        )

        assert isinstance(result, CandidateEvaluation)
        assert result.candidate_name == "Alice Walker"
        assert result.file_name == "alice.pdf"
        assert result.overall_score == 94
        assert result.recommendation == "Strong Match"
        assert len(result.targeted_interview_questions) > 0


@pytest.mark.asyncio
async def test_screener_handles_large_text_truncation(mock_candidate_eval_factory):
    expected_eval = mock_candidate_eval_factory("Bob Large", 70, "large.txt")
    mock_gemini_response = MagicMock()
    mock_gemini_response.text = expected_eval.model_dump_json()

    with patch("app.services.screener.genai.Client") as mock_client_cls:
        mock_client_instance = MagicMock()
        mock_generate = AsyncMock(return_value=mock_gemini_response)
        mock_client_instance.aio.models.generate_content = mock_generate
        mock_client_cls.return_value = mock_client_instance

        service = ScreeningService()
        huge_text = "A" * 30000  # 30,000 chars

        await service.evaluate_candidate(
            jd_text="Job Description",
            resume_text=huge_text,
            filename="large.txt"
        )

        # Verify prompt received truncated content
        call_args = mock_generate.call_args[1]
        passed_prompt = call_args["contents"]
        assert len(huge_text) > 15000
        assert "A" * 15000 in passed_prompt
        assert "A" * 20000 not in passed_prompt