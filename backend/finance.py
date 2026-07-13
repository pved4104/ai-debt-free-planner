from typing import List, Dict, Any
import copy

def calculate_payoff_schedule(
    income: float,
    expenses: float,  # basic living expenses, excluding debt minimum payments
    debts: List[Dict[str, Any]],  # list of dicts: {"name": str, "balance": float, "apr": float, "min_payment": float}
    method: str = "avalanche"  # "avalanche" or "snowball"
) -> Dict[str, Any]:
    """
    Simulates the debt payoff schedule month-by-month.
    method: 'avalanche' (highest APR first) or 'snowball' (smallest balance first).
    """
    # Create copies of debts to avoid modifying the original list
    active_debts = []
    total_initial_debt = 0.0
    total_min_payments = 0.0

    for d in debts:
        debt_copy = {
            "name": d["name"],
            "balance": float(d["balance"]),
            "apr": float(d["apr"]) / 100.0,  # convert e.g. 18% to 0.18
            "min_payment": float(d["min_payment"])
        }
        active_debts.append(debt_copy)
        total_initial_debt += debt_copy["balance"]
        total_min_payments += debt_copy["min_payment"]

    available_for_debt = income - expenses
    
    # Check if user has a budget deficit relative to minimum payments
    if available_for_debt < total_min_payments:
        return {
            "error": "Deficit",
            "message": f"Your monthly available cash (${available_for_debt:.2f}) is less than the total minimum payments of your debts (${total_min_payments:.2f}). You are currently in a monthly deficit of ${(total_min_payments - available_for_debt):.2f}.",
            "total_initial_debt": total_initial_debt,
            "total_min_payments": total_min_payments,
            "months_to_payoff": -1,
            "total_interest_paid": 0.0,
            "timeline": []
        }

    timeline = []
    months = 0
    total_interest_paid = 0.0
    max_simulation_months = 360  # 30 years cap

    # Initial state entry
    timeline.append({
        "month": 0,
        "balances": {d["name"]: d["balance"] for d in active_debts},
        "total_remaining": total_initial_debt,
        "interest_paid_this_month": 0.0,
        "total_interest_paid": 0.0
    })

    while any(d["balance"] > 0 for d in active_debts) and months < max_simulation_months:
        months += 1
        month_interest_paid = 0.0
        
        # 1. Apply monthly interest and determine minimum payments
        for d in active_debts:
            if d["balance"] > 0:
                interest = d["balance"] * (d["apr"] / 12.0)
                d["balance"] += interest
                month_interest_paid += interest
                total_interest_paid += interest

        # 2. Allocate the minimum payments first
        # We need to pay minimums for all active debts, capping at the actual balance
        payments_this_month = {}
        allocated_min_total = 0.0
        
        for d in active_debts:
            if d["balance"] > 0:
                pay = min(d["min_payment"], d["balance"])
                d["balance"] -= pay
                payments_this_month[d["name"]] = pay
                allocated_min_total += pay
            else:
                payments_this_month[d["name"]] = 0.0

        # 3. Determine remaining cash to distribute
        remaining_cash = available_for_debt - allocated_min_total
        
        # 4. Apply extra payments based on selected strategy
        if remaining_cash > 0:
            # Sort active debts that still have a balance
            eligible_debts = [d for d in active_debts if d["balance"] > 0]
            if eligible_debts:
                if method == "avalanche":
                    # Sort by APR descending, then balance descending
                    eligible_debts.sort(key=lambda x: (-x["apr"], -x["balance"]))
                else:  # snowball
                    # Sort by balance ascending, then APR descending
                    eligible_debts.sort(key=lambda x: (x["balance"], -x["apr"]))

                # Pay off eligible debts in sorted order
                for d in eligible_debts:
                    if remaining_cash <= 0:
                        break
                    extra_pay = min(remaining_cash, d["balance"])
                    d["balance"] -= extra_pay
                    payments_this_month[d["name"]] += extra_pay
                    remaining_cash -= extra_pay

        # Record this month's status
        timeline.append({
            "month": months,
            "balances": {d["name"]: round(max(0.0, d["balance"]), 2) for d in active_debts},
            "total_remaining": round(sum(max(0.0, d["balance"]) for d in active_debts), 2),
            "interest_paid_this_month": round(month_interest_paid, 2),
            "total_interest_paid": round(total_interest_paid, 2),
            "payments": {k: round(v, 2) for k, v in payments_this_month.items()}
        })

    return {
        "method": method,
        "total_initial_debt": round(total_initial_debt, 2),
        "total_min_payments": round(total_min_payments, 2),
        "months_to_payoff": months if months < max_simulation_months else -1,
        "total_interest_paid": round(total_interest_paid, 2),
        "timeline": timeline
    }

def calculate_extra_income_needed(
    income: float,
    expenses: float,
    debts: List[Dict[str, Any]],
    target_months: int = 12,
    method: str = "avalanche"
) -> Dict[str, Any]:
    """
    Finds how much extra monthly income (beyond the current budget) is needed
    to pay off all debts within target_months.
    """
    total_initial_debt = sum(float(d["balance"]) for d in debts)
    if total_initial_debt <= 0:
        return {
            "extra_monthly_needed": 0.0,
            "target_months": target_months,
            "attainable": True,
            "message": "You have no debt!"
        }

    # Bisection search to find the additional monthly contribution required
    low = 0.0
    high = total_initial_debt * 1.5 + 5000.0  # Safe upper bound
    best_extra = high
    attainable = False

    for _ in range(50):  # 50 iterations is plenty for sub-cent precision
        mid = (low + high) / 2.0
        # Simulate with current budget + mid extra payment
        sim = calculate_payoff_schedule(
            income=income + mid,
            expenses=expenses,
            debts=debts,
            method=method
        )
        
        if sim.get("error") != "Deficit" and sim["months_to_payoff"] != -1 and sim["months_to_payoff"] <= target_months:
            best_extra = mid
            high = mid
            attainable = True
        else:
            low = mid

    current_surplus = income - expenses
    total_min = sum(float(d["min_payment"]) for d in debts)
    
    # The actual additional earnings needed *above* current income
    # If the user has a deficit, their current available is below minimum payments.
    # The simulation model adds 'mid' to the income.
    # So if the required income is `income + best_extra`, the extra earnings needed is `best_extra`.
    # Let's adjust this to make sense for the user:
    # If they are already saving money, some of that is being used.
    # So if they need `best_extra` in addition to what they have, it's already accounted in the math.
    
    return {
        "extra_monthly_needed": round(best_extra, 2),
        "extra_weekly_needed": round(best_extra / 4.33, 2),
        "target_months": target_months,
        "attainable": attainable,
        "message": f"To be debt-free in {target_months} months, you need to add ${best_extra:.2f} per month to your debt payoff budget."
    }

def project_savings(
    income: float,
    expenses: float,
    debts: List[Dict[str, Any]],
    dream_goal: Dict[str, Any],  # {"name": str, "target": float, "target_months": int}
    method: str = "avalanche"
) -> Dict[str, Any]:
    """
    Calculates when a user will reach their savings goal, assuming they put all
    surplus cash first towards debt, and then towards the savings goal once debt-free.
    """
    target_amount = float(dream_goal.get("target", 0.0))
    target_months = int(dream_goal.get("target_months", 12))
    
    if target_amount <= 0:
        return {"error": "Invalid target amount"}

    # Run the debt payoff schedule
    payoff = calculate_payoff_schedule(income, expenses, debts, method)
    
    if payoff.get("error") == "Deficit":
        return {
            "error": "Deficit",
            "message": "Cannot project savings because you are currently running a deficit due to debt minimum payments."
        }
        
    debt_free_month = payoff["months_to_payoff"]
    timeline = []
    
    # We will simulate savings month-by-month up to 60 months
    current_savings = 0.0
    months = 0
    max_months = 120
    
    # Build a simple interest savings yield if they put it in a high yield savings account (e.g. 4% APY)
    hysa_rate = 0.04 / 12.0
    
    reached_goal_month = -1
    
    # We align our savings simulation with the debt payoff timeline
    debt_timeline = {t["month"]: t["total_remaining"] for t in payoff["timeline"]}
    
    for m in range(1, max_months + 1):
        # 1. Update savings interest
        current_savings += current_savings * hysa_rate
        
        # 2. Check if debt is paid off
        remaining_debt = debt_timeline.get(m, 0.0) if m <= debt_free_month else 0.0
        
        # 3. Add to savings
        # If debt is not paid off, all surplus cash (income - expenses) goes to debt.
        # Once debt is paid off, the entire surplus cash plus the minimum payments that are now freed up
        # can go to savings.
        surplus = income - expenses
        if m > debt_free_month:
            current_savings += surplus
        else:
            # Maybe they save a small fixed buffer? For simplicity, we assume they prioritize debt.
            # But let's allow a small 5% of surplus to go to savings as an emergency fund during debt payoff.
            emergency_contribution = max(0.0, surplus * 0.1)
            current_savings += emergency_contribution
            
        if current_savings >= target_amount and reached_goal_month == -1:
            reached_goal_month = m
            
        timeline.append({
            "month": m,
            "savings": round(current_savings, 2),
            "debt_remaining": round(remaining_debt, 2),
            "reached_goal": current_savings >= target_amount
        })
        
        # Stop simulating if we reached goal and debt is paid off
        if current_savings >= target_amount and m > debt_free_month and m >= target_months:
            break

    return {
        "dream_name": dream_goal.get("name", "Dream"),
        "target_amount": target_amount,
        "target_months": target_months,
        "debt_free_month": debt_free_month,
        "reached_goal_month": reached_goal_month,
        "projected_savings_at_target_date": round(next((t["savings"] for t in timeline if t["month"] == target_months), current_savings), 2),
        "timeline": timeline[:60]  # Return up to 5 years of timeline
    }
