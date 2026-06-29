const sliderConfig = [
    { id: 'height_cm', label: 'Height', unit: 'cm', min: 120, max: 220, step: 1, value: 175 },
    { id: 'weight_kg', label: 'Weight', unit: 'kg', min: 35, max: 180, step: 0.1, value: 75 },
    { id: 'bmi', label: 'BMI', unit: 'kg/m²', min: 15, max: 50, step: 0.1, value: 24.5, readonly: true },
    { id: 'Systolic_BP', label: 'Systolic BP', unit: 'mmHg', min: 80, max: 220, step: 1, value: 120 },
    { id: 'Diastolic_BP', label: 'Diastolic BP', unit: 'mmHg', min: 40, max: 130, step: 1, value: 80 },
    { id: 'heartRate', label: 'Heart Rate', unit: 'bpm', min: 40, max: 140, step: 1, value: 72 },
    { id: 'Cholestrol', label: 'Cholesterol', unit: 'mg/dL', min: 100, max: 400, step: 1, value: 195 },
    { id: 'glucose', label: 'Blood Glucose', unit: 'mg/dL', min: 50, max: 300, step: 1, value: 90 },
    { id: 'age', label: 'Age', unit: 'years', min: 18, max: 90, step: 1, value: 39 },
];

const sliderGrid = document.getElementById('slider-grid');
const controls = new Map();
let saveToast;

function clamp(value, min, max) {
    const number = Number(value);
    if (Number.isNaN(number)) return min;
    return Math.min(max, Math.max(min, number));
}

function decimals(step) {
    return String(step).includes('.') ? String(step).split('.')[1].length : 0;
}

function updateRangeFill(range) {
    const min = Number(range.min);
    const max = Number(range.max);
    const value = Number(range.value);
    const percent = ((value - min) / (max - min)) * 100;
    range.style.setProperty('--fill', `${percent}%`);
}

function setValue(id, value, source = 'system') {
    const field = controls.get(id);
    if (!field) return;
    const cfg = field.config;
    const fixed = decimals(cfg.step);
    const next = clamp(value, cfg.min, cfg.max).toFixed(fixed);
    field.range.value = next;
    field.input.value = next;
    updateRangeFill(field.range);

    if ((id === 'height_cm' || id === 'weight_kg') && source !== 'bmi') {
        updateBMI();
    }

    updatePreviewRuleBased();
}

function updateBMI() {
    const height = Number(controls.get('height_cm').input.value) / 100;
    const weight = Number(controls.get('weight_kg').input.value);
    if (!height || !weight) return;
    const bmi = weight / (height * height);
    setValue('bmi', bmi.toFixed(1), 'bmi');
}

function createSlider(cfg) {
    const wrapper = document.createElement('div');
    wrapper.className = 'slider-field';
    wrapper.innerHTML = `
        <div class="slider-label-row">
            <div>
                <div class="slider-label">${cfg.label}</div>
                <div class="slider-unit">Range: ${cfg.min} - ${cfg.max} ${cfg.unit}</div>
            </div>
            <span class="badge rounded-pill text-bg-light border">${cfg.unit}</span>
        </div>
        <div class="slider-control-row">
            <input class="ew-range" type="range" id="${cfg.id}" min="${cfg.min}" max="${cfg.max}" step="${cfg.step}" value="${cfg.value}" ${cfg.readonly ? 'disabled' : ''}>
            <input class="value-input" type="number" id="${cfg.id}_input" min="${cfg.min}" max="${cfg.max}" step="${cfg.step}" value="${cfg.value}" ${cfg.readonly ? 'readonly' : ''} aria-label="${cfg.label} value">
        </div>
    `;
    sliderGrid.appendChild(wrapper);

    const range = wrapper.querySelector(`#${cfg.id}`);
    const input = wrapper.querySelector(`#${cfg.id}_input`);
    controls.set(cfg.id, { range, input, config: cfg });
    updateRangeFill(range);

    range.addEventListener('input', () => setValue(cfg.id, range.value, 'range'));
    input.addEventListener('input', () => setValue(cfg.id, input.value, 'input'));
}

sliderConfig.forEach(createSlider);

function getValues() {
    return {
        height_cm: Number(controls.get('height_cm').input.value),
        weight_kg: Number(controls.get('weight_kg').input.value),
        BMI: Number(controls.get('bmi').input.value),
        Systolic_BP: Number(controls.get('Systolic_BP').input.value),
        Diastolic_BP: Number(controls.get('Diastolic_BP').input.value),
        heartRate: Number(controls.get('heartRate').input.value),
        Cholestrol: Number(controls.get('Cholestrol').input.value),
        glucose: Number(controls.get('glucose').input.value),
        age: Number(controls.get('age').input.value),
        currentSmoker: document.getElementById('smoker').checked ? 1 : 0,
        cigsPerDay: document.getElementById('smoker').checked ? 20 : 0,
        diabetes: document.getElementById('diabetes').checked ? 1 : 0,
        BPMeds: document.getElementById('bpmeds').checked ? 1 : 0,
        male: 0,
    };
}

function updatePreviewUI(score, level, message) {
    const scoreEl = document.getElementById('preview-score');
    const badge = document.getElementById('preview-badge');
    const progress = document.getElementById('preview-progress');
    scoreEl.textContent = score;
    badge.textContent = `${level} Risk`;
    badge.className = 'badge rounded-pill px-3 py-2 mb-3';
    progress.className = 'progress-bar';

    if (level === 'Low') {
        badge.classList.add('text-bg-success');
        progress.classList.add('bg-success');
    } else if (level === 'Medium') {
        badge.classList.add('text-bg-warning');
        progress.classList.add('bg-warning');
    } else {
        badge.classList.add('text-bg-danger');
        progress.classList.add('bg-danger');
    }

    progress.style.width = `${score}%`;
    document.getElementById('preview-advice').textContent = message;
}

function updatePreviewRuleBased() {
    const v = getValues();
    let score = 0;
    if (v.Systolic_BP < 120) score += 5; else if (v.Systolic_BP < 140) score += 15; else if (v.Systolic_BP < 160) score += 25; else score += 40;
    if (v.age < 40) score += 5; else if (v.age < 50) score += 10; else if (v.age < 60) score += 15; else score += 20;
    if (v.BMI < 25) score += 3; else if (v.BMI < 30) score += 8; else score += 15;
    if (v.Cholestrol < 200) score += 2; else if (v.Cholestrol < 240) score += 5; else score += 10;
    if (v.currentSmoker) score += 5;
    if (v.diabetes) score += 7;
    if (v.BPMeds) score += 3;
    score = Math.min(score, 100);
    const level = score < 40 ? 'Low' : score < 70 ? 'Medium' : 'High';
    const message = level === 'Low'
        ? 'Your preview looks low risk. Keep maintaining balanced meals and regular activity.'
        : level === 'Medium'
            ? 'Some values are elevated. Focus on sodium control, weight management, and monitoring.'
            : 'Several values are high. Please consider professional medical advice and close monitoring.';
    updatePreviewUI(score, level, message);
}

async function loadExistingProfile() {
    try {
        const status = await fetch('/api/ml-model-status').then(r => r.json());
        const statusEl = document.getElementById('model-status');
        statusEl.textContent = status.model_loaded ? 'AI Model Active' : 'Rule-Based Mode';
        statusEl.className = `badge rounded-pill px-3 py-2 ${status.model_loaded ? 'text-bg-success' : 'text-bg-warning'}`;

        const res = await fetch('/api/health-profile');
        if (!res.ok) return;
        const data = await res.json();
        const p = data.health_profile;
        if (!p) return;
        if (p.height_cm) setValue('height_cm', p.height_cm);
        if (p.weight_kg) setValue('weight_kg', p.weight_kg);
        if (p.bmi) setValue('bmi', p.bmi, 'bmi');
        if (p.systolic_bp) setValue('Systolic_BP', p.systolic_bp);
        if (p.diastolic_bp) setValue('Diastolic_BP', p.diastolic_bp);
        if (p.heart_rate) setValue('heartRate', p.heart_rate);
        if (p.cholesterol) setValue('Cholestrol', p.cholesterol);
        if (p.blood_glucose) setValue('glucose', p.blood_glucose);
        if (p.age) setValue('age', p.age);
        if (p.risk_score !== null && p.risk_score !== undefined && p.risk_level) {
            updatePreviewUI(
                p.risk_score,
                p.risk_level,
                p.risk_message || 'Saved health indicator loaded.'
            );
        }
    } catch (error) {
        console.error(error);
    }
}

function showToast(message, type = 'success') {
    const toastEl = document.getElementById('saveToast');
    const body = document.getElementById('toastBody');
    body.textContent = message;
    toastEl.className = `toast align-items-center border-0 text-bg-${type}`;
    saveToast = saveToast || new bootstrap.Toast(toastEl);
    saveToast.show();
}

document.getElementById('health-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const btn = document.getElementById('saveBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';
    try {
        const res = await fetch('/api/health-profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(getValues())
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Save failed');
        updatePreviewUI(data.risk_score, data.risk_level, data.message);
        showToast(`Profile saved. ${data.risk_level} risk (${data.risk_score}/100).`, 'success');
    } catch (error) {
        showToast(error.message, 'danger');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-floppy-disk me-2"></i>Calculate & Save Profile';
    }
});

document.getElementById('resetBtn').addEventListener('click', () => {
    sliderConfig.forEach(cfg => setValue(cfg.id, cfg.value));
    document.getElementById('smoker').checked = false;
    document.getElementById('diabetes').checked = false;
    document.getElementById('bpmeds').checked = false;
    updateBMI();
    updatePreviewRuleBased();
});

['smoker', 'diabetes', 'bpmeds'].forEach(id => document.getElementById(id).addEventListener('change', updatePreviewRuleBased));
updateBMI();
updatePreviewRuleBased();
loadExistingProfile();
