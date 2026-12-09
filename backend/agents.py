
import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY or API_KEY == "YOUR_API_KEY_HERE":
    raise ValueError("Gemini API key missing. Check your .env file.")

client = genai.Client(api_key=API_KEY)


def ask_gemini(role, instructions, research, evidence):
    prompt = f"""
You are {role}, an analyst in AEGIS, an AI research desk.

YOUR RESPONSIBILITY:
{instructions}

RULES:
- Use only the supplied market data and evidence.
- Never invent prices, events, news, sources or citations.
- Clearly distinguish facts from assumptions.
- If evidence is missing, say so.
- Do not give personalized investment advice.
- Be concise, analytical and explain your reasoning.

MARKET DATA:
{json.dumps(research, indent=2)}

AVAILABLE EVIDENCE:
{json.dumps(evidence, indent=2)}

Write your analysis with these sections:
1. Findings
2. Supporting evidence
3. Weaknesses and uncertainties
4. Conclusion
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError(f"{role} returned an empty response.")

    return response.text.strip()


def run_analysis_agents(research, evidence=None):
    if evidence is None:
        evidence = []

    results = {}

    results["bull"] = ask_gemini(
        "BULL ANALYST",
        "Identify the strongest evidence-based arguments for a positive outlook.",
        research,
        evidence
    )

    results["bear"] = ask_gemini(
        "BEAR ANALYST",
        "Identify downside risks, negative signals and arguments against a positive outlook.",
        research,
        evidence
    )

    results["forensic"] = ask_gemini(
        "FORENSIC ANALYST",
        "Audit data quality, source reliability, missing evidence, suspicious claims and possible manipulation.",
        research,
        evidence
    )

    judge_prompt = f"""
You are the AEGIS CHIEF RESEARCH JUDGE.

Evaluate the three independent analyst reports.

BULL REPORT:
{results["bull"]}

BEAR REPORT:
{results["bear"]}

FORENSIC REPORT:
{results["forensic"]}

MARKET DATA:
{json.dumps(research, indent=2)}

Your task:
1. Identify where analysts agree and disagree.
2. Evaluate the strength of their evidence.
3. Highlight missing information.
4. Give a cautious overall assessment.
5. Explain what could change the assessment.

Do not invent facts or citations.
Do not present an uncertain forecast as a certainty.
Do not give personalized investment advice.

Use these headings:
- Overall assessment
- Bull vs Bear disagreement
- Evidence quality
- Key risks
- What to monitor
- Confidence (Low / Medium / High) with explanation
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=judge_prompt
    )

    if not response.text:
        raise RuntimeError("Judge returned an empty response.")

    results["judge"] = response.text.strip()

    return results
