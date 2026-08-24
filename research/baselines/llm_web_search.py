import json
from openai import AsyncOpenAI
from backend.models.schemas import Verdict
from backend.config import get_settings

class LLMWebSearchBaseline:
    """Baseline: Single LLM with web search but no multi-agent architecture."""
    
    def __init__(self):
        settings = get_settings()
        api_key = settings.openai_api_key or "missing-key"
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = settings.openai_model
        
    async def fact_check(self, text: str, image_path: str = None, url: str = None) -> dict:
        prompt = (
            "Fact-check this news using web search. "
            "Provide a verdict and evidence. "
            "The verdict must be one of: TRUE, MOSTLY_TRUE, PARTIALLY_TRUE, MISLEADING, MOSTLY_FALSE, FALSE, UNVERIFIABLE, NOT_FACT_CHECKABLE.\n\n"
            f"News:\n{text}\n\n"
            "Respond in JSON format with keys: 'verdict' (string), 'confidence' (float), 'reasoning' (string), and 'sources' (list of strings)."
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response")
            result = json.loads(content)
            
            try:
                verdict = Verdict(result.get("verdict", "UNVERIFIABLE"))
            except ValueError:
                verdict = Verdict.UNVERIFIABLE
                
            return {
                "verdict": verdict,
                "confidence": float(result.get("confidence", 0.0)),
                "reasoning": result.get("reasoning", ""),
                "sources": result.get("sources", [])
            }
        except Exception as e:
            return {
                "verdict": Verdict.UNVERIFIABLE,
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}",
                "sources": []
            }
