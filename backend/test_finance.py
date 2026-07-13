from finance import calculate_payoff_schedule, calculate_extra_income_needed, project_savings

def test_financial_calculations():
    print("Testing finance calculations...")
    
    income = 4000.0
    expenses = 2000.0  # Surplus is 2000
    debts = [
        {"name": "Credit Card", "balance": 5000.0, "apr": 18.0, "min_payment": 150.0},
        {"name": "Car Loan", "balance": 12000.0, "apr": 6.0, "min_payment": 300.0}
    ]
    
    # 1. Test payoff schedule (Avalanche)
    payoff = calculate_payoff_schedule(income, expenses, debts, method="avalanche")
    print(f"Avalanche payoff months: {payoff['months_to_payoff']}, interest: ${payoff['total_interest_paid']:.2f}")
    assert payoff['months_to_payoff'] > 0
    
    # 2. Test payoff schedule (Snowball)
    payoff_snow = calculate_payoff_schedule(income, expenses, debts, method="snowball")
    print(f"Snowball payoff months: {payoff_snow['months_to_payoff']}, interest: ${payoff_snow['total_interest_paid']:.2f}")
    assert payoff_snow['months_to_payoff'] > 0

    # 3. Test extra income needed for 10 months payoff
    extra_needed = calculate_extra_income_needed(income, expenses, debts, target_months=10, method="avalanche")
    print(f"Extra monthly needed for 10 months payoff: ${extra_needed['extra_monthly_needed']:.2f}")
    assert extra_needed['extra_monthly_needed'] >= 0

    # 4. Test savings projection
    dream_goal = {"name": "Japan Trip", "target": 3000.0, "target_months": 12}
    savings = project_savings(income, expenses, debts, dream_goal, method="avalanche")
    print(f"Goal reached month: {savings['reached_goal_month']}, projected savings at month 12: ${savings['projected_savings_at_target_date']:.2f}")
    
    print("All finance tests passed successfully!")

if __name__ == "__main__":
    test_financial_calculations()
