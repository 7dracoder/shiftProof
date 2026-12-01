import logging

from pydantic import ValidationError

from .agent import run_agent
from .coverage import Request

logger = logging.getLogger(__name__)


def lambda_handler(event, context):
    """Accept a direct Lambda invocation and return a JSON-compatible report."""
    try:
        request = Request.model_validate(event)
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False, include_url=False)
        return {"status": "invalid_request", "errors": errors}

    try:
        return run_agent(request)
    except Exception as exc:
        logger.error("ShiftProof run failed with %s", type(exc).__name__)
        return {"status": "agent_error", "message": "The handoff could not be verified. Try again."}
