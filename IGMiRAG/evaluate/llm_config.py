"""Optional judge settings for AIGC/Acc evaluation; no credentials are stored here."""
import os

LLM_BASE_URL = os.getenv("IGMIRAG_JUDGE_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
LLM_API_KEY = os.getenv("IGMIRAG_JUDGE_API_KEY") or os.getenv("OPENAI_API_KEY")
LLM_MODEL = os.getenv("IGMIRAG_JUDGE_MODEL") or "gpt-4o-mini"
