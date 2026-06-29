const riskBadgeClasses = {
    Low: 'text-bg-success',
    Medium: 'text-bg-warning',
    High: 'text-bg-danger',
    'Not available': 'text-bg-secondary'
};

function valueOrDash(value, suffix = '') {
    if (value === null || value === undefined || value === '') return '--';
    return `${value}${suffix}`;
}

function getRiskLevel(score) {
    if (score === null || score === undefined) return 'Not available';
    if (score < 40) return 'Low';
    if (score < 70) return 'Medium';
    return 'High';
}

function getRiskAdvice(level) {
    if (level === 'Low') {
        return 'Your latest profile looks low risk. Keep maintaining balanced meals and regular activity.';
    }

    if (level === 'Medium') {
        return 'Some values are elevated. Focus on sodium control, weight management, and regular monitoring.';
    }

    if (level === 'High') {
        return 'Several values are high. Please consider professional medical advice and close monitoring.';
    }

    return 'Complete your health profile to view risk insights here.';
}

function setRisk(data) {
    const profile = data.health_profile || {};

    // IMPORTANT:
    // Use saved XGBoost result first.
    // Do not recalculate risk in dashboard.
    const score = data.risk_score ?? profile.risk_score ?? null;
    const level = data.risk_level ?? profile.risk_level ?? getRiskLevel(score);
    const message = data.risk_message ?? profile.risk_message ?? getRiskAdvice(level);
    const modelUsed = data.model_used ?? profile.model_used ?? '';

    const badge = document.getElementById('risk-badge');
    const progress = document.getElementById('risk-progress');
    const scoreEl = document.getElementById('risk-score');
    const adviceEl = document.getElementById('risk-advice');

    if (scoreEl) scoreEl.textContent = score ?? '--';
    if (adviceEl) adviceEl.textContent = message;

    if (badge) {
        badge.className = `badge rounded-pill px-3 py-2 ${riskBadgeClasses[level] || 'text-bg-secondary'}`;
        badge.textContent = level === 'Not available' ? 'No Profile' : `${level} Risk`;
    }

    if (progress) {
        const progressValue = score !== null && score !== undefined ? Number(score) : 0;

        progress.style.width = `${progressValue}%`;
        progress.className = 'progress-bar';

        if (level === 'Low') progress.classList.add('bg-success');
        else if (level === 'Medium') progress.classList.add('bg-warning');
        else if (level === 'High') progress.classList.add('bg-danger');
        else progress.classList.add('bg-secondary');
    }

    console.log('Dashboard risk loaded:', {
        score,
        level,
        message,
        modelUsed
    });
}

function renderHealthSummary(profile) {
    const grid = document.getElementById('health-summary-grid');

    if (!grid) return;

    if (!profile) {
        grid.innerHTML = `
            <div class="col-12">
                <div class="empty-state text-center py-4">
                    <i class="fa-regular fa-clipboard fs-2 text-secondary mb-3"></i>
                    <p class="fw-semibold mb-1">No health profile saved yet</p>
                    <p class="text-muted mb-0">Go to Health Profile and save your values first.</p>
                </div>
            </div>
        `;
        return;
    }

    const metrics = [
        ['Age', profile.age, 'years'],
        ['Height', profile.height_cm, 'cm'],
        ['Weight', profile.weight_kg, 'kg'],
        ['BMI', profile.bmi, 'kg/m²'],
        ['Systolic BP', profile.systolic_bp, 'mmHg'],
        ['Diastolic BP', profile.diastolic_bp, 'mmHg'],
        ['Heart Rate', profile.heart_rate, 'bpm'],
        ['Cholesterol', profile.cholesterol, 'mg/dL'],
        ['Blood Glucose', profile.blood_glucose, 'mg/dL'],
    ];

    grid.innerHTML = metrics.map(([label, value, unit]) => `
        <div class="col-sm-6 col-xl-4">
            <div class="metric-tile h-100">
                <div class="label">${label}</div>
                <div class="value">${valueOrDash(value)}</div>
                <div class="unit">${unit}</div>
            </div>
        </div>
    `).join('');
}

async function loadDashboard() {
    try {
        const response = await fetch('/api/dashboard-summary');

        if (!response.ok) {
            throw new Error('Unable to load dashboard data');
        }

        const data = await response.json();

        console.log('Dashboard summary:', data);

        const profile = data.health_profile;
        const food = data.latest_food_log;
        const chat = data.chat_summary;

        document.getElementById('username').textContent = data.user?.username || 'User';

        setRisk(data);
        renderHealthSummary(profile);

        document.getElementById('stat-bp').textContent = profile
            ? `${profile.systolic_bp ?? '--'}/${profile.diastolic_bp ?? '--'}`
            : '--/--';

        document.getElementById('stat-bmi').textContent = profile?.bmi ?? '--';

        document.getElementById('stat-food').textContent = food?.food_name || '--';

        document.getElementById('stat-food-detail').textContent = food
            ? `${food.calories ?? 'N/A'} kcal • ${food.confidence_score ?? '--'}% confidence`
            : 'No scan yet';

        document.getElementById('stat-chat').textContent = chat?.conversation_count ?? 0;

        document.getElementById('stat-chat-detail').textContent =
            `${chat?.message_count ?? 0} messages saved`;

    } catch (error) {
        console.error(error);

        const riskAdvice = document.getElementById('risk-advice');
        if (riskAdvice) {
            riskAdvice.textContent = 'Dashboard data could not be loaded. Please refresh or login again.';
        }
    }
}

loadDashboard();