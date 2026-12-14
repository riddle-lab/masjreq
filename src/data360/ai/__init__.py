"""Private AI — gateway, policy, ML registry, LLM interface for C/D."""

from data360.ai.gateway import complete, predict
from data360.ai.llm_interface import ask_private_llm
from data360.ai.registry import get_model, list_models

__all__ = ["ask_private_llm", "complete", "get_model", "list_models", "predict"]
