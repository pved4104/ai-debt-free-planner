import os
import json
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

# We define the schemas for structured response
class SideHustle(BaseModel):
    title: str = Field(..., description="Name of the side hustle")
    expected_hourly_pay: float = Field(..., description="Estimated hourly rate in USD")
    weekly_earnings: float = Field(..., description="Estimated weekly earnings based on user's availability")
    match_score: int = Field(..., description="Percentage match score (0-100) based on user's skills")
    reason: str = Field(..., description="Why this is a good match for their skills/experience")
    how_to_start: str = Field(..., description="Step-by-step guide to get started immediately")
    local_tips: str = Field(..., description="Specific tips for their city/location or remote options")

class CareerGrowth(BaseModel):
    role_title: str = Field(..., description="Higher-paying job title in their line of work")
    estimated_salary_range: str = Field(..., description="Annual salary range, e.g. '$65,000 - $85,000'")
    experience_required: str = Field(..., description="Experience or skills needed to transition to this role")
    pay_increase_pct: int = Field(..., description="Percentage pay increase compared to standard entry level")

class SavingTip(BaseModel):
    category: str = Field(..., description="Expense category like Rent, Food, Utilities")
    tip: str = Field(..., description="Actionable saving tip tailored to their profile")
    estimated_monthly_savings: float = Field(..., description="Potential savings in USD")

class AIAnalysisResponse(BaseModel):
    side_hustles: List[SideHustle]
    career_growth: List[CareerGrowth]
    saving_tips: List[SavingTip]
    debt_free_motivation: str = Field(..., description="Encouraging advice on how to pay off debt and achieve their dream goal")

def get_ai_client():
    """
    Attempts to import and initialize the new google-genai client.
    If it fails or if the key is missing, raises an exception.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        # Fallback to look at stream key or other sources if needed
        raise ValueError("GEMINI_API_KEY environment variable is not set. Please set it in a .env file in the backend directory.")

    try:
        from google import genai
        return genai.Client(api_key=api_key)
    except ImportError:
        # Fallback to google-generativeai if genai is not installed
        import google.generativeai as genai_legacy
        genai_legacy.configure(api_key=api_key)
        return genai_legacy

def analyze_finances_ai(
    skills: str,
    location: str,
    experience: str,
    available_hours: float,
    extra_monthly_needed: float,
    expenses_breakdown: Dict[str, float],
    dream_goal_name: str,
    dream_goal_target: float
) -> Dict[str, Any]:
    """
    Calls the Gemini API to analyze user context and return:
    1. Tailored side hustles
    2. Career progression salary tips
    3. Custom saving tips
    4. Motivational guidance
    """
    client = get_ai_client()

    prompt = f"""
    You are a professional financial planner and career coach AI.
    Please analyze the following user context and provide structured advice to help them become debt-free and save for their dream goal.

    User Profile:
    - Skills: {skills}
    - Location: {location}
    - Prior Work Experience: {experience}
    - Weekly Availability for Side Hustles: {available_hours} hours/week
    - Extra Monthly Income Needed to become Debt-Free: ${extra_monthly_needed:.2f}
    - Dream Savings Goal: Save ${dream_goal_target:.2f} for "{dream_goal_name}"
    - Monthly Expenses Breakdown: {json.dumps(expenses_breakdown)}

    Tasks:
    1. Recommend 3-4 side hustles that match their skills and can be done locally in "{location}" or remotely. Calculate realistic weekly earnings based on their weekly availability ({available_hours} hours) and estimated hourly rates.
    2. Suggest 2-3 higher-paying career options or promotions they can aim for in their career track based on their prior experience: "{experience}". Show estimated salary ranges and what is required to transition.
    3. Generate 3 custom saving tips based on their expenses breakdown, explaining how they can cut back to save for their dream: "{dream_goal_name}".
    4. Provide a highly motivating paragraph combining empathy and actionable encouragement.
    """

    # Check if we are using the new google-genai SDK or legacy
    if hasattr(client, 'models'):
        # New google-genai SDK
        from google.genai import types
        try:
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AIAnalysisResponse,
                temperature=0.2,
                system_instruction="You are a helpful, precise financial planner and career coach."
            )
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=config
            )
            return json.loads(response.text)
        except Exception as e:
            # If Pydantic schema validation fails or model error occurs, do a standard text generation fallback
            print(f"New SDK error, trying standard fallback: {e}")
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt + "\n\nReturn the output in raw JSON matching the AIAnalysisResponse schema."
            )
            return json.loads(response.text)
    else:
        # Legacy google-generativeai SDK
        try:
            model = client.GenerativeModel(
                'gemini-1.5-flash',
                generation_config={"response_mime_type": "application/json"}
            )
            response = model.generate_content(prompt + f"\n\nReturn JSON conforming to this structure: {AIAnalysisResponse.schema_json()}")
            return json.loads(response.text)
        except Exception as e:
            raise RuntimeError(f"Error calling legacy Gemini API: {e}")

def chat_with_coach_ai(
    history: List[Dict[str, str]],
    user_message: str,
    financial_context: Dict[str, Any]
) -> str:
    """
    Handles conversational tutoring / coaching with the user.
    """
    client = get_ai_client()

    system_instruction = f"""
    You are an empathetic, encouraging, and expert AI Financial Advisor and Debt-Free Coach.
    The user is trying to become debt-free and save money for their dreams.
    
    Here is their Financial Context:
    - Monthly Net Income: ${financial_context.get('net_income', 0.0):.2f}
    - Total Debt: ${financial_context.get('total_debt', 0.0):.2f}
    - Extra Monthly Income Needed: ${financial_context.get('extra_monthly_needed', 0.0):.2f}
    - Dream Goal: Save ${financial_context.get('dream_target', 0.0):.2f} for "{financial_context.get('dream_name', 'Dream')}"
    - Skills: {financial_context.get('skills', 'N/A')}
    - Location: {financial_context.get('location', 'N/A')}
    - Experience: {financial_context.get('experience', 'N/A')}
    
    Guidelines:
    - Be supportive and practical. Avoid using overly complicated financial jargon without explaining it.
    - Focus on help, matching side hustles, budgeting tips, and savings motivation.
    - Refer back to their specific side hustles, expenses, or savings goals to keep the conversation personalized.
    """

    # Formulate prompt from history
    messages_formatted = []
    
    # We build the prompt context
    if hasattr(client, 'models'):
        # New SDK
        from google.genai import types
        # Convert history format
        contents = []
        # First inject system context
        contents.append(f"System Context: {system_instruction}\n")
        
        for msg in history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(f"{role}: {msg['content']}")
            
        contents.append(f"user: {user_message}")
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contents
        )
        return response.text
    else:
        # Legacy SDK
        model = client.GenerativeModel('gemini-1.5-flash')
        chat = model.start_chat(history=[])
        # Inject context in initial prompt
        context_prompt = f"{system_instruction}\n\nUser says: {user_message}"
        response = chat.send_message(context_prompt)
        return response.text
