// WealthAI Frontend Logic

document.addEventListener("DOMContentLoaded", () => {
    // API endpoint helper
    const API_BASE = window.location.protocol.startsWith('http') ? '' : 'http://127.0.0.1:8000';
    
    // Application State
    let currentStep = 1;
    let debtChart = null;
    let budgetChart = null;
    let financialContext = {}; // Shared context for the AI Chatbot
    let chatHistory = [];      // Messages array for chatbot

    // Initialize Lucide Icons
    lucide.createIcons();

    // DOM Elements - Wizard
    const setupView = document.getElementById("setup-view");
    const dashboardView = document.getElementById("dashboard-view");
    const form = document.getElementById("financial-form");
    const steps = document.querySelectorAll(".step");
    const nextButtons = document.querySelectorAll(".next-step");
    const prevButtons = document.querySelectorAll(".prev-step");
    const debtsContainer = document.getElementById("debts-list-container");
    const addDebtBtn = document.getElementById("add-debt-btn");
    
    // DOM Elements - Dashboard Stats
    const statTotalDebt = document.getElementById("stat-total-debt");
    const statNetSurplus = document.getElementById("stat-net-surplus");
    const statPayoffTime = document.getElementById("stat-payoff-time");
    const statDreamTarget = document.getElementById("stat-dream-target");
    const badgeLocation = document.getElementById("badge-location");
    const badgeGoalName = document.getElementById("badge-goal-name");
    const badgeAvailHours = document.getElementById("badge-avail-hours");
    const editProfileBtn = document.getElementById("edit-profile-btn");
    const strategyBadge = document.getElementById("strategy-badge");
    const experienceTrackLabel = document.getElementById("experience-track-label");
    const dreamGoalTitle = document.getElementById("dream-goal-title");
    
    // DOM Elements - Charts & Alerts
    const debtAlertTitle = document.getElementById("debt-alert-title");
    const debtAlertDesc = document.getElementById("debt-alert-desc");
    const debtActionAlert = document.getElementById("debt-action-alert");
    
    // DOM Elements - AI lists
    const hustleContainer = document.getElementById("hustle-container");
    const careerContainer = document.getElementById("career-container");
    const savingTipsList = document.getElementById("saving-tips-list");
    
    // DOM Elements - Goal Progress
    const goalProgressFill = document.getElementById("goal-progress-fill");
    const goalProgressPct = document.getElementById("goal-progress-pct");
    const goalEtaLabel = document.getElementById("goal-eta-label");
    const goalTargetAmount = document.getElementById("goal-target-amount");
    const goalProjectedSavings = document.getElementById("goal-projected-savings");
    
    // DOM Elements - Chat
    const chatToggleBtn = document.getElementById("chat-toggle-btn");
    const chatPanel = document.getElementById("chat-panel");
    const chatCloseBtn = document.getElementById("chat-close-btn");
    const chatMessages = document.getElementById("chat-messages");
    const chatInputForm = document.getElementById("chat-input-form");
    const chatInput = document.getElementById("chat-input");
    const chatBadge = document.querySelector(".chat-badge");
    const apiWarningBanner = document.getElementById("api-warning-banner");
    const warningMessageContent = document.getElementById("warning-message-content");

    // Prepopulate some default debts on load
    const defaultDebts = [
        { name: "Credit Card", balance: 5000, apr: 18, min_payment: 150 },
        { name: "Car Loan", balance: 12000, apr: 6, min_payment: 300 }
    ];
    
    defaultDebts.forEach(debt => addDebtRow(debt.name, debt.balance, debt.apr, debt.min_payment));

    // ==========================================
    // Form Navigation & Steps Wizard
    // ==========================================

    nextButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            if (validateStep(currentStep)) {
                changeStep(currentStep + 1);
            }
        });
    });

    prevButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            changeStep(currentStep - 1);
        });
    });

    function changeStep(targetStep) {
        // Toggle Step Panel visibility
        document.getElementById(`step-${currentStep}-content`).classList.remove("active");
        document.getElementById(`step-${targetStep}-content`).classList.add("active");
        
        // Update Steps Progress bar
        steps[currentStep - 1].classList.remove("active");
        steps[targetStep - 1].classList.add("active");
        
        currentStep = targetStep;
        
        // Rerender icons just in case
        lucide.createIcons();
    }

    function validateStep(stepNum) {
        const activeContainer = document.getElementById(`step-${stepNum}-content`);
        const inputs = activeContainer.querySelectorAll("input[required], select[required]");
        let valid = true;
        
        inputs.forEach(input => {
            if (!input.value) {
                input.focus();
                input.style.borderColor = "var(--color-error)";
                valid = false;
            } else {
                input.style.borderColor = "var(--border-color)";
            }
        });
        
        return valid;
    }

    // ==========================================
    // Dynamic Debt Add/Remove Rows
    // ==========================================

    addDebtBtn.addEventListener("click", () => addDebtRow());

    function addDebtRow(name = "", balance = "", apr = "", min_payment = "") {
        const id = "debt-" + Date.now();
        const row = document.createElement("div");
        row.className = "debt-item-row";
        row.id = id;
        
        row.innerHTML = `
            <div class="form-group">
                <label>Debt Name</label>
                <input type="text" class="debt-name" placeholder="e.g. Visa Card" value="${name}" required>
            </div>
            <div class="form-group">
                <label>Balance ($)</label>
                <input type="number" class="debt-balance" placeholder="5000" min="0" value="${balance}" required>
            </div>
            <div class="form-group">
                <label>APR (%)</label>
                <input type="number" class="debt-apr" placeholder="18" min="0" max="100" step="0.1" value="${apr}" required>
            </div>
            <div class="form-group">
                <label>Min Pay ($)</label>
                <input type="number" class="debt-min" placeholder="150" min="0" value="${min_payment}" required>
            </div>
            <button type="button" class="btn-delete-debt" title="Remove Debt">
                <i data-lucide="trash-2"></i>
            </button>
        `;
        
        debtsContainer.appendChild(row);
        
        // Delete button listener
        row.querySelector(".btn-delete-debt").addEventListener("click", () => {
            row.remove();
        });
        
        lucide.createIcons();
    }

    // ==========================================
    // API Integration & Form Submit
    // ==========================================

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        // Disable submit button during load
        const submitBtn = document.getElementById("submit-form-btn");
        const originalBtnText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i data-lucide="loader" class="animate-spin"></i> Generating Plan...`;
        lucide.createIcons();

        // 1. Gather Form Data
        const income = parseFloat(document.getElementById("income").value);
        const locationVal = document.getElementById("location").value;
        const targetMonths = parseInt(document.getElementById("target_months").value);
        const dreamName = document.getElementById("dream_name").value || "Dream Savings";
        const dreamTarget = parseFloat(document.getElementById("dream_target").value) || 0.0;
        
        // Gathering expenses
        const expenses = {};
        document.querySelectorAll(".expense-val").forEach(input => {
            const cat = input.getAttribute("data-category");
            const val = parseFloat(input.value) || 0.0;
            expenses[cat] = val;
        });
        
        // Gathering debts
        const debts = [];
        document.querySelectorAll(".debt-item-row").forEach(row => {
            debts.push({
                name: row.querySelector(".debt-name").value,
                balance: parseFloat(row.querySelector(".debt-balance").value) || 0.0,
                apr: parseFloat(row.querySelector(".debt-apr").value) || 0.0,
                min_payment: parseFloat(row.querySelector(".debt-min").value) || 0.0
            });
        });
        
        // Gathering skills / career
        const skills = document.getElementById("skills").value;
        const experience = document.getElementById("experience").value;
        const availableHours = parseFloat(document.getElementById("available_hours").value) || 0.0;
        const payoffMethod = document.getElementById("payoff_method").value;

        // Build Payload
        const payload = {
            income: income,
            expenses: expenses,
            debts: debts,
            skills: skills,
            location: locationVal,
            experience: experience,
            available_hours: availableHours,
            dream_goal_name: dreamName,
            dream_goal_target: dreamTarget,
            dream_goal_months: targetMonths,
            payoff_method: payoffMethod
        };

        try {
            const response = await fetch(`${API_BASE}/api/analyze`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                throw new Error("Failed to communicate with financial analyzer backend.");
            }

            const data = await response.json();
            
            // Populate financial context for chatbot
            financialContext = {
                net_income: income - Object.values(expenses).reduce((a, b) => a + b, 0),
                total_debt: debts.reduce((sum, d) => sum + d.balance, 0),
                extra_monthly_needed: data.extra_income_info.extra_monthly_needed,
                dream_name: dreamName,
                dream_target: dreamTarget,
                skills: skills,
                location: locationVal,
                experience: experience
            };

            // Reset chat history with fresh details
            chatHistory = [];
            
            // 2. Render Dashboard UI
            renderDashboard(data, payload);
            
            // Hide Form Setup, Show Dashboard
            setupView.classList.add("hidden");
            dashboardView.classList.remove("hidden");
            
            // Scroll to top
            window.scrollTo({ top: 0, behavior: 'smooth' });

        } catch (err) {
            alert(`Error running analysis: ${err.message}. Please check if the backend is running.`);
            console.error(err);
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
            lucide.createIcons();
        }
    });

    // Edit Profile back button
    editProfileBtn.addEventListener("click", () => {
        dashboardView.classList.add("hidden");
        setupView.classList.remove("hidden");
        changeStep(1);
    });

    // ==========================================
    // Render Dashboard & Draw Charts
    // ==========================================

    function renderDashboard(data, payload) {
        const { payoff_schedule, extra_income_info, savings_projection, ai_analysis, warning } = data;
        const totalExpenses = Object.values(payload.expenses).reduce((a, b) => a + b, 0);
        
        // Toggle warning banner
        if (warning) {
            apiWarningBanner.classList.remove("hidden");
            warningMessageContent.textContent = warning;
        } else {
            apiWarningBanner.classList.add("hidden");
        }

        // 1. Text Metrics
        badgeLocation.textContent = payload.location;
        badgeGoalName.textContent = payload.dream_goal_name;
        dreamGoalTitle.textContent = payload.dream_goal_name;
        badgeAvailHours.textContent = payload.available_hours;
        strategyBadge.textContent = payload.payoff_method;
        experienceTrackLabel.textContent = payload.experience;

        const totalDebtVal = payoff_schedule.total_initial_debt;
        statTotalDebt.textContent = formatCurrency(totalDebtVal);
        statNetSurplus.textContent = formatCurrency(payload.income - totalExpenses);
        statDreamTarget.textContent = formatCurrency(payload.dream_goal_target);
        
        const payoffMonths = payoff_schedule.months_to_payoff;
        statPayoffTime.textContent = payoffMonths === -1 ? "Deficit!" : `${payoffMonths} Months`;
        
        if (payoffMonths === -1) {
            statPayoffTime.className = "stat-val text-red";
        } else {
            statPayoffTime.className = "stat-val text-teal";
        }

        // 2. Action Callout Box
        if (payoff_schedule.error === "Deficit") {
            debtActionAlert.className = "action-alert warning-alert";
            debtAlertTitle.textContent = "Immediate Action Required: Budget Deficit";
            debtAlertDesc.textContent = payoff_schedule.message;
        } else {
            debtActionAlert.className = "action-alert";
            const extraMonthly = extra_income_info.extra_monthly_needed;
            
            if (extraMonthly > 0) {
                debtAlertTitle.textContent = `Required Earnings Target: $${extraMonthly.toFixed(2)}/mo`;
                debtAlertDesc.textContent = `To become debt-free in your target ${payload.dream_goal_months} months, you need to earn an extra $${extraMonthly.toFixed(2)} per month (approx. $${extra_income_info.extra_weekly_needed.toFixed(2)}/week) by taking on side hustles.`;
            } else {
                debtAlertTitle.textContent = "On Track for Debt-Free Target!";
                debtAlertDesc.textContent = `Your current surplus ($${(payload.income - totalExpenses).toFixed(2)}/mo) is already enough to pay off all debts within ${payoffMonths} months, which is faster than your target timeframe.`;
            }
        }

        // 3. Render Side Hustles
        hustleContainer.innerHTML = "";
        if (ai_analysis.side_hustles && ai_analysis.side_hustles.length > 0) {
            ai_analysis.side_hustles.forEach(hustle => {
                const card = document.createElement("div");
                card.className = "hustle-card";
                
                card.innerHTML = `
                    <div class="hustle-top">
                        <span class="hustle-title">${hustle.title}</span>
                        <span class="hustle-match">${hustle.match_score}% Match</span>
                    </div>
                    <div class="hustle-pay-box">
                        <div class="hustle-pay-hr">$${hustle.expected_hourly_pay.toFixed(2)}/hr</div>
                        <div class="hustle-pay-wk">Proj. $${hustle.weekly_earnings.toFixed(2)}/wk</div>
                    </div>
                    <p class="hustle-reason">${hustle.reason}</p>
                    
                    <div class="details-dropdown">
                        <button class="dropdown-trigger">
                            <span>How to start & Local tips</span>
                            <i data-lucide="chevron-down"></i>
                        </button>
                        <div class="dropdown-content">
                            <p style="margin-bottom: 8px;"><strong>Steps to Start:</strong><br>${hustle.how_to_start.replace(/\n/g, '<br>')}</p>
                            <p><strong>Tips for ${payload.location}:</strong><br>${hustle.local_tips}</p>
                        </div>
                    </div>
                `;
                
                // Details dropdown logic
                const trigger = card.querySelector(".dropdown-trigger");
                const dropdown = card.querySelector(".details-dropdown");
                trigger.addEventListener("click", () => {
                    dropdown.classList.toggle("expanded");
                });
                
                hustleContainer.appendChild(card);
            });
        } else {
            hustleContainer.innerHTML = `<div class="card-span-full text-center p-20 text-muted">No matched side hustles found. Try adding different skills.</div>`;
        }

        // 4. Render Career Ladder
        careerContainer.innerHTML = "";
        if (ai_analysis.career_growth && ai_analysis.career_growth.length > 0) {
            ai_analysis.career_growth.forEach(career => {
                const card = document.createElement("div");
                card.className = "career-card";
                
                card.innerHTML = `
                    <div class="career-icon-box">
                        <i data-lucide="trending-up"></i>
                    </div>
                    <div class="career-details">
                        <div class="career-title-row">
                            <span class="career-title">${career.role_title}</span>
                            <span class="career-salary">${career.estimated_salary_range}</span>
                        </div>
                        <p class="career-req"><strong>Transition Path:</strong> ${career.experience_required}</p>
                        <p class="career-req" style="margin-top: 4px;"><span class="badge">+${career.pay_increase_pct}% Pay increase</span></p>
                    </div>
                `;
                
                careerContainer.appendChild(card);
            });
        } else {
            careerContainer.innerHTML = `<p class="text-muted">No career growth recommendations found.</p>`;
        }

        // 5. Render Saving Tips
        savingTipsList.innerHTML = "";
        if (ai_analysis.saving_tips && ai_analysis.saving_tips.length > 0) {
            ai_analysis.saving_tips.forEach(tip => {
                const li = document.createElement("li");
                li.innerHTML = `
                    <strong>${tip.category} (Est. Save: $${tip.estimated_monthly_savings.toFixed(2)}/mo)</strong>
                    ${tip.tip}
                `;
                savingTipsList.appendChild(li);
            });
        } else {
            savingTipsList.innerHTML = `<li>No specific saving tips found. Try increasing expense values to get suggestions.</li>`;
        }

        // 6. Dream Savings Progress Bar
        const reachedGoalMonth = savings_projection.reached_goal_month;
        const projectedSavings = savings_projection.projected_savings_at_target_date;
        const dreamTargetVal = savings_projection.target_amount;
        
        goalTargetAmount.textContent = formatCurrency(dreamTargetVal);
        goalProjectedSavings.textContent = formatCurrency(projectedSavings);

        let progressPct = (projectedSavings / dreamTargetVal) * 100;
        progressPct = Math.min(100, Math.max(0, progressPct));
        
        goalProgressFill.style.width = `${progressPct}%`;
        goalProgressPct.textContent = `${progressPct.toFixed(0)}% Saved`;
        
        if (reachedGoalMonth === -1) {
            goalEtaLabel.textContent = `ETA: Date is not attainable with current savings rate.`;
            goalEtaLabel.className = "time-label text-red";
        } else {
            goalEtaLabel.textContent = `Goal Reached in Month ${reachedGoalMonth}`;
            goalEtaLabel.className = "time-label text-teal";
        }

        // ==========================================
        // Chart Render Block (ApexCharts)
        // ==========================================
        
        // Clean up existing charts
        if (budgetChart) budgetChart.destroy();
        if (debtChart) debtChart.destroy();

        // 1. Budget Donut Chart
        const minDebtTotal = payoff_schedule.total_min_payments || 0.0;
        const availableSurplus = Math.max(0.0, payload.income - totalExpenses - minDebtTotal);
        
        const budgetOptions = {
            series: [totalExpenses, minDebtTotal, availableSurplus],
            labels: ['Living Expenses', 'Min Debt Payments', 'Surplus for Goals'],
            chart: {
                type: 'donut',
                height: 220,
                foreColor: '#94a3b8'
            },
            colors: ['#ef4444', '#f59e0b', '#10b981'],
            dataLabels: {
                enabled: false
            },
            legend: {
                show: false
            },
            stroke: {
                show: true,
                colors: ['#151c2c'],
                width: 2
            },
            plotOptions: {
                pie: {
                    donut: {
                        size: '75%',
                        background: 'transparent',
                        labels: {
                            show: true,
                            name: {
                                show: true,
                                fontSize: '13px',
                                color: '#94a3b8'
                            },
                            value: {
                                show: true,
                                fontSize: '16px',
                                fontWeight: 'bold',
                                color: '#f8fafc',
                                formatter: function (val) {
                                    return '$' + parseFloat(val).toFixed(0);
                                }
                            },
                            total: {
                                show: true,
                                label: 'Net Surplus',
                                color: '#94a3b8',
                                formatter: function (w) {
                                    const sum = w.globals.seriesTotals[2];
                                    return '$' + sum.toFixed(0);
                                }
                            }
                        }
                    }
                }
            }
        };

        budgetChart = new ApexCharts(document.querySelector("#budget-chart"), budgetOptions);
        budgetChart.render();
        
        // Legends text sync
        document.getElementById("legend-income").textContent = formatCurrency(payload.income);
        document.getElementById("legend-expenses").textContent = formatCurrency(totalExpenses);
        document.getElementById("legend-debt-min").textContent = formatCurrency(minDebtTotal);
        document.getElementById("legend-surplus").textContent = formatCurrency(payload.income - totalExpenses);

        // 2. Debt Payoff Curve Area Chart
        if (payoff_schedule.timeline && payoff_schedule.timeline.length > 0) {
            const monthsSeries = payoff_schedule.timeline.map(t => `Month ${t.month}`);
            const debtRemainingSeries = payoff_schedule.timeline.map(t => t.total_remaining);
            
            // Build series for savings projections too
            const savingsTimelineDict = {};
            if (savings_projection.timeline) {
                savings_projection.timeline.forEach(s => {
                    savingsTimelineDict[s.month] = s.savings;
                });
            }
            
            // Make sure sizes align
            const savingsSeries = payoff_schedule.timeline.map(t => {
                return savingsTimelineDict[t.month] || 0.0;
            });

            const debtOptions = {
                series: [
                    {
                        name: 'Remaining Debt Balance',
                        data: debtRemainingSeries
                    },
                    {
                        name: 'Projected Savings Accumulation',
                        data: savingsSeries
                    }
                ],
                chart: {
                    height: 250,
                    type: 'area',
                    toolbar: {
                        show: false
                    },
                    foreColor: '#94a3b8'
                },
                colors: ['#ef4444', '#10b981'],
                dataLabels: {
                    enabled: false
                },
                stroke: {
                    curve: 'smooth',
                    width: 3
                },
                grid: {
                    borderColor: 'rgba(255,255,255,0.05)',
                    xaxis: {
                        lines: {
                            show: true
                        }
                    }
                },
                xaxis: {
                    categories: monthsSeries,
                    axisBorder: {
                        show: false
                    },
                    axisTicks: {
                        show: false
                    }
                },
                yaxis: {
                    labels: {
                        formatter: function (val) {
                            return '$' + val;
                        }
                    }
                },
                fill: {
                    type: 'gradient',
                    gradient: {
                        shadeIntensity: 1,
                        opacityFrom: 0.35,
                        opacityTo: 0.05,
                        stops: [0, 90, 100]
                    }
                },
                tooltip: {
                    theme: 'dark',
                    x: {
                        show: true
                    }
                }
            };

            debtChart = new ApexCharts(document.querySelector("#debt-payoff-chart"), debtOptions);
            debtChart.render();
        }

        // Render icons
        lucide.createIcons();
    }

    // ==========================================
    // Floating Chat Panel Interaction
    // ==========================================

    chatToggleBtn.addEventListener("click", () => {
        chatPanel.classList.toggle("hidden");
        chatBadge.classList.add("hidden");
        
        // Scroll messages to bottom when chat opens
        if (!chatPanel.classList.contains("hidden")) {
            scrollToBottom();
            chatInput.focus();
        }
    });

    chatCloseBtn.addEventListener("click", () => {
        chatPanel.classList.add("hidden");
    });

    chatInputForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const messageText = chatInput.value.trim();
        if (!messageText) return;
        
        // 1. Append User Message
        appendMessage(messageText, "user");
        chatInput.value = "";
        
        // 2. Add Loading Indicator
        const loadingId = appendMessage("Thinking...", "loading");
        scrollToBottom();

        // 3. call backend
        try {
            // Append message to history
            const historyForPayload = [...chatHistory];
            // Format history
            const payloadHistory = historyForPayload.map(m => ({
                role: m.role === 'user' ? 'user' : 'model',
                content: m.content
            }));

            const response = await fetch(`${API_BASE}/api/chat`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: messageText,
                    history: payloadHistory,
                    context: financialContext
                })
            });

            if (!response.ok) {
                throw new Error("Failed to get chat response.");
            }

            const data = await response.json();
            
            // Remove loading indicator
            removeMessage(loadingId);
            
            // 4. Append Coach Response
            appendMessage(data.response, "assistant");
            
            // Add to local history
            chatHistory.push({ role: "user", content: messageText });
            chatHistory.push({ role: "assistant", content: data.response });

        } catch (err) {
            removeMessage(loadingId);
            appendMessage(`Sorry, I had trouble processing that request: ${err.message}. Please try again.`, "assistant");
        } finally {
            scrollToBottom();
        }
    });

    function appendMessage(text, role) {
        const id = "msg-" + Date.now();
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${role}`;
        msgDiv.id = id;
        msgDiv.innerHTML = text.replace(/\n/g, '<br>');
        
        chatMessages.appendChild(msgDiv);
        return id;
    }

    function removeMessage(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function formatCurrency(val) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD'
        }).format(val);
    }
});
