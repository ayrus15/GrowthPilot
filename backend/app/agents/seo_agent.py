import json

from google import genai
from google.genai import types

from app.config import settings
from app.schemas.audit import AuditReport


SYSTEM_INSTRUCTION = """You are GrowthPilot's evidence-led website growth analyst.
Analyse only the supplied crawl data. Never claim to have inspected pages or metrics that are not present.
Separate observable evidence from recommendations. Do not invent traffic, rankings, backlinks, conversions,
competitor data, or search volume. If evidence is missing, state that limitation. Return concise, actionable
findings with a category, evidence, recommendation, priority and confidence from 0 to 1."""


def analyse_website(business_name: str, industry: str, growth_goal: str, crawl_data: dict) -> AuditReport:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured. Copy .env.example to .env and add your key.")

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = {
        "business_name": business_name,
        "industry": industry,
        "growth_goal": growth_goal,
        "crawl_data": crawl_data,
        "task": "Create a prioritised first-page website audit. Include no more than 10 findings.",
    }
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=json.dumps(prompt, ensure_ascii=False),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=AuditReport,
                temperature=0.2,
            ),
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")
        return AuditReport.model_validate_json(response.text)
    finally:
        client.close()
