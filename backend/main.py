from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import os

from finance import calculate_payoff_schedule, calculate_extra_income_needed, project_savings
from ai import analyze_finances_ai, chat_with_coach_ai

app = FastAPI(title="AI Debt-Free Planner & Side Hustle Matcher API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the actual frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Input Schemas
class DebtInput(BaseModel):
    name: str
    balance: float
    apr: float
    min_payment: float

class AnalysisRequest(BaseModel):
    income: float
    expenses: Dict[str, float]  # e.g., {"Rent": 1000, "Food": 300, "Utilities": 150}
    debts: List[DebtInput]
    skills: str
    location: str
    experience: str
    available_hours: float
    dream_goal_name: str
    dream_goal_target: float
    dream_goal_months: int
    payoff_method: str = "avalanche"

class ChatMessage(BaseModel):
    role: str  # "user" or "model" / "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage]
    context: Dict[str, Any]

@app.get("/api/status")
def read_status():
    return {"status": "ok", "message": "AI Debt-Free Planner API is running."}

@app.post("/api/analyze")
def analyze_finances(payload: AnalysisRequest):
    # Calculate basic living expenses (excluding debt min payments)
    basic_expenses = sum(payload.expenses.values())
    
    # Format debts list for the finance engine
    debts_list = [
        {
            "name": d.name,
            "balance": d.balance,
            "apr": d.apr,
            "min_payment": d.min_payment
        } for d in payload.debts
    ]
    
    # 1. Financial Schedule Calculations
    payoff_schedule = calculate_payoff_schedule(
        income=payload.income,
        expenses=basic_expenses,
        debts=debts_list,
        method=payload.payoff_method
    )
    
    # Calculate extra income needed for 12 months debt-free (or user-specified timeframe)
    target_months = payload.dream_goal_months
    extra_income_info = calculate_extra_income_needed(
        income=payload.income,
        expenses=basic_expenses,
        debts=debts_list,
        target_months=target_months,
        method=payload.payoff_method
    )
    
    # Project savings
    dream_goal = {
        "name": payload.dream_goal_name,
        "target": payload.dream_goal_target,
        "target_months": target_months
    }
    savings_projection = project_savings(
        income=payload.income,
        expenses=basic_expenses,
        debts=debts_list,
        dream_goal=dream_goal,
        method=payload.payoff_method
    )
    
    # 2. Call Gemini for Side Hustles and Career Path
    has_api_key = bool(os.environ.get("GEMINI_API_KEY"))
    ai_data = {}
    warning = None
    
    if has_api_key:
        try:
            ai_data = analyze_finances_ai(
                skills=payload.skills,
                location=payload.location,
                experience=payload.experience,
                available_hours=payload.available_hours,
                extra_monthly_needed=extra_income_info.get("extra_monthly_needed", 0.0),
                expenses_breakdown=payload.expenses,
                dream_goal_name=payload.dream_goal_name,
                dream_goal_target=payload.dream_goal_target
            )
        except Exception as e:
            warning = f"Could not load live AI recommendations: {str(e)}. Using simulated data."
            ai_data = get_mock_ai_data(payload, extra_income_info.get("extra_monthly_needed", 0.0))
    else:
        warning = "Gemini API key is not configured. Add your GEMINI_API_KEY in the backend .env file to enable live AI recommendations. Showing simulated data."
        ai_data = get_mock_ai_data(payload, extra_income_info.get("extra_monthly_needed", 0.0))

    return {
        "payoff_schedule": payoff_schedule,
        "extra_income_info": extra_income_info,
        "savings_projection": savings_projection,
        "ai_analysis": ai_data,
        "warning": warning
    }

@app.post("/api/chat")
def chat_endpoint(payload: ChatRequest):
    has_api_key = bool(os.environ.get("GEMINI_API_KEY"))
    
    # Reformat history for the AI module
    history_list = [{"role": msg.role, "content": msg.content} for msg in payload.history]
    
    if has_api_key:
        try:
            ai_response = chat_with_coach_ai(
                history=history_list,
                user_message=payload.message,
                financial_context=payload.context
            )
            return {"response": ai_response}
        except Exception as e:
            return {"response": f"I had trouble connecting to my brain. Details: {str(e)}. Please check your API key."}
    else:
        # Return a simulated helpful message
        return {
            "response": "Hello! I am your AI Financial Advisor. It looks like the GEMINI_API_KEY is not configured in the backend. Once it is added, I can answer your questions dynamically! For now, remember to prioritize paying off your high-interest debt and budget tightly to save for your dream: '" + payload.context.get('dream_name', 'your dream') + "'."
        }

def get_mock_ai_data(payload: AnalysisRequest, extra_monthly_needed: float) -> Dict[str, Any]:
    """
    Returns high-quality simulated recommendations when Gemini is unavailable.
    """
    skills_list = [s.strip().lower() for s in payload.skills.split(",")]
    
    # Basic matching logic for simulated hustles
    side_hustles = []
    if any(s in ["writing", "edit", "english", "copy"] for s in skills_list):
        side_hustles.append({
            "title": "Freelance Content Writer",
            "expected_hourly_pay": 25.0,
            "weekly_earnings": 25.0 * payload.available_hours,
            "match_score": 95,
            "reason": f"Matches your writing skills. You can write blog posts and marketing copy online.",
            "how_to_start": "1. Create a profile on Upwork and Fiverr.\n2. Write 3 sample articles for your portfolio.\n3. Bid on entry-level content writing jobs.",
            "local_tips": "This is fully remote, so you can work from anywhere in " + payload.location + "."
        })
    if any(s in ["design", "logo", "art", "graphic", "draw"] for s in skills_list):
        side_hustles.append({
            "title": "Freelance Graphic Designer",
            "expected_hourly_pay": 30.0,
            "weekly_earnings": 30.0 * payload.available_hours,
            "match_score": 90,
            "reason": f"Leverages your design skills to create logos and branding for small businesses.",
            "how_to_start": "1. Set up a portfolio on Behance or Dribbble.\n2. Reach out to local businesses in " + payload.location + " that need logo updates.\n3. Use Canva/Figma to draft concepts.",
            "local_tips": "Look up local chambers of commerce in " + payload.location + " to find small business owners."
        })
    
    # Generic side hustles if no specific skill matched
    if len(side_hustles) < 3:
        side_hustles.append({
            "title": "Local Academic Tutor / Skill Teacher",
            "expected_hourly_pay": 22.0,
            "weekly_earnings": 22.0 * payload.available_hours,
            "match_score": 80,
            "reason": f"Allows you to teach subjects or skills based on your prior experience: {payload.experience}.",
            "how_to_start": "1. List services on Wyzant or local Facebook groups.\n2. Offer a free 30-min trial session.\n3. Make posters for local libraries.",
            "local_tips": f"Advertise near schools and universities in {payload.location}."
        })
        side_hustles.append({
            "title": "Virtual Assistant",
            "expected_hourly_pay": 18.0,
            "weekly_earnings": 18.0 * payload.available_hours,
            "match_score": 75,
            "reason": "Uses general computer and organizational skills to assist busy entrepreneurs.",
            "how_to_start": "1. Sign up on platforms like Belay or TimeEtc.\n2. Detail your reliability and computer proficiency.\n3. Take a free course on administrative tools.",
            "local_tips": "This is remote, allowing you to work flexible hours."
        })
        side_hustles.append({
            "title": "Ride Share / Food Delivery",
            "expected_hourly_pay": 16.5,
            "weekly_earnings": 16.5 * payload.available_hours,
            "match_score": 70,
            "reason": "Immediate onboarding with maximum scheduling flexibility to fit around your calendar.",
            "how_to_start": "1. Sign up on DoorDash, Uber, or Instacart.\n2. Complete background check.\n3. Set up direct deposit.",
            "local_tips": f"Peak demand in {payload.location} is usually Friday/Saturday evenings and Sunday mornings."
        })

    # Career Growth based on experience
    career_growth = [
        {
            "role_title": f"Senior Specialist ({payload.experience})",
            "estimated_salary_range": "$65,000 - $85,000",
            "experience_required": "2-4 years of direct project results, certifications, or leadership experience in your field.",
            "pay_increase_pct": 35
        },
        {
            "role_title": "Project Team Lead",
            "estimated_salary_range": "$80,000 - $105,000",
            "experience_required": "Demonstrated project management skills, agile certifications (e.g. CAPM/PMP), and team coordination.",
            "pay_increase_pct": 55
        }
    ]

    # Saving Tips
    saving_tips = []
    for cat, val in payload.expenses.items():
        if val > 150:
            saving_tips.append({
                "category": cat,
                "tip": f"Reduce your {cat} by auditing subscription plans, negotiating bills, or swapping to cost-effective alternatives.",
                "estimated_monthly_savings": val * 0.15
            })
    if not saving_tips:
        saving_tips.append({
            "category": "Miscellaneous",
            "tip": "Cut discretionary spending (dining out, subscriptions) by tracking small daily purchases for a month.",
            "estimated_monthly_savings": 50.0
        })

    return {
        "side_hustles": side_hustles[:3],
        "career_growth": career_growth,
        "saving_tips": saving_tips[:3],
        "debt_free_motivation": f"Taking control of your finances is the first step! By working just {payload.available_hours} hours per week on a side hustle, you can earn an extra income to chip away at your debts and start saving towards your dream: {payload.dream_goal_name}."
    }

# Mount static files at the end so it doesn't override /api routes
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
