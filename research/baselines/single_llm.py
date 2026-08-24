import json
from openai import AsyncOpenAI
from backend.models.schemas import Verdict
from backend.config import get_settings

class SingleLLMBaseline:
    """Baseline: Ask a single LLM to fact-check without web search."""
    
    def __init__(self):
        settings = get_settings()
        api_key = settings.openai_api_key or "missing-key"
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = settings.openai_model
        
    async def fact_check(self, text: str, image_path: str = None, url: str = None) -> dict:
        prompt = (
            "Is the following news true or false? "
            "Provide a verdict and confidence. "
            "The verdict must be one of: TRUE, MOSTLY_TRUE, PARTIALLY_TRUE, MISLEADING, MOSTLY_FALSE, FALSE, UNVERIFIABLE, NOT_FACT_CHECKABLE.\n\n"
            f"News:\n{text}\n\n"
            "Respond in JSON format with keys: 'verdict' (string), 'confidence' (float between 0 and 1), and 'reasoning' (string)."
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
            
            # Validate verdict
            try:
                verdict = Verdict(result.get("verdict", "UNVERIFIABLE"))
            except ValueError:
                verdict = Verdict.UNVERIFIABLE
                
            return {
                "verdict": verdict,
                "confidence": float(result.get("confidence", 0.0)),
                "reasoning": result.get("reasoning", "")
            }
        except Exception as e:
            return {
                "verdict": Verdict.UNVERIFIABLE,
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}"
            }
