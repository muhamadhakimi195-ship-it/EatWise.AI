const fileInput = document.getElementById('fileInput');
const dropZone = document.getElementById('dropZone');
const uploadPrompt = document.getElementById('uploadPrompt');
const preview = document.getElementById('preview');
const predictBtn = document.getElementById('predictBtn');
const clearBtn = document.getElementById('clearBtn');
const loading = document.getElementById('loading');
const results = document.getElementById('results');
const emptyResults = document.getElementById('emptyResults');
const statusBadge = document.getElementById('statusBadge');
const analysisSection = document.getElementById('analysisSection');
const vlmAnalysisResult = document.getElementById('vlmAnalysisResult');

let selectedFile = null;

function setStatus(text, cls = 'text-bg-secondary') {
    statusBadge.className = `badge rounded-pill px-3 py-2 ${cls}`;
    statusBadge.textContent = text;
}

function escapeHtml(text) {
    return String(text || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function setFile(file) {
    if (!file) return;

    selectedFile = file;

    const reader = new FileReader();

    reader.onload = event => {
        preview.src = event.target.result;
        preview.style.display = 'block';
        uploadPrompt.style.display = 'none';

        predictBtn.disabled = false;
        clearBtn.disabled = false;

        results.innerHTML = '';
        emptyResults.classList.remove('d-none');

        setStatus('Ready', 'text-bg-primary');
    };

    reader.readAsDataURL(file);
}

dropZone.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', () => {
    setFile(fileInput.files[0]);
});

['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, event => {
        event.preventDefault();
        dropZone.classList.add('dragover');
    });
});

['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, event => {
        event.preventDefault();
        dropZone.classList.remove('dragover');
    });
});

dropZone.addEventListener('drop', event => {
    setFile(event.dataTransfer.files[0]);
});

clearBtn.addEventListener('click', () => {
    selectedFile = null;
    fileInput.value = '';

    preview.src = '';
    preview.style.display = 'none';
    uploadPrompt.style.display = 'block';

    predictBtn.disabled = true;
    clearBtn.disabled = true;

    results.innerHTML = '';
    emptyResults.classList.remove('d-none');

    if (analysisSection) {
    analysisSection.classList.add('d-none');
    }

    if (vlmAnalysisResult) {
        vlmAnalysisResult.innerHTML = `
            <div class="text-center text-secondary py-4">
                <i class="fa-solid fa-brain fa-2x mb-3"></i>
                <p class="mb-0">AI food analysis will appear here after scanning.</p>
            </div>
        `;
    }

    setStatus('Waiting');
});

predictBtn.addEventListener('click', predictFood);

function renderPrediction(p, index) {
    const isTop = index === 0;

    const safeLabel = escapeHtml(p.label);
    const safeDescription = escapeHtml(p.description || 'No description available.');
    const safeTip = escapeHtml(p.hypertension_tip || 'Choose smaller portions and balance with vegetables.');
    const safePrompt = encodeURIComponent(`I scanned ${p.label}. Can you suggest a hypertension-friendly way to eat this food?`);

    return `
        <div class="prediction-card ${isTop ? 'top' : ''}">
            <div class="d-flex justify-content-between align-items-start gap-3 mb-3">
                <div>
                    <div class="food-name">
                        ${isTop ? '<i class="fa-solid fa-crown text-warning me-2"></i>' : ''}
                        ${safeLabel}
                    </div>
                    <div class="small text-secondary">Confidence score</div>
                </div>

                <span class="badge rounded-pill ${isTop ? 'text-bg-primary' : 'text-bg-light border text-secondary'} px-3 py-2">
                    ${p.score}%
                </span>
            </div>

            <div class="confidence-bar mb-3">
                <div class="confidence-fill" style="width:${p.score}%"></div>
            </div>

            ${isTop ? `
                <div class="row g-3">
                    <div class="col-md-5">
                        <div class="tip-box h-100">
                            <div class="small text-secondary mb-1">Estimated calories</div>
                            <div class="h4 fw-bold mb-0">
                                ${p.calories || 'N/A'} 
                                <span class="fs-6 text-secondary">kcal</span>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-7">
                        <div class="tip-box h-100">
                            <div class="small text-secondary mb-1">Description</div>
                            <p class="mb-0 small">${safeDescription}</p>
                        </div>
                    </div>

                    <div class="col-12">
                        <div class="tip-box border-primary-subtle bg-primary-subtle">
                            <div class="fw-bold text-primary mb-1">
                                <i class="fa-solid fa-heart-pulse me-2"></i>
                                Hypertension Tip
                            </div>

                            <p class="small mb-3">${safeTip}</p>

                            <a href="/chat?prompt=${safePrompt}" class="btn btn-sm btn-primary rounded-pill px-3">
                                <i class="fa-solid fa-comments me-2"></i>
                                Ask chatbot for alternatives
                            </a>
                        </div>
                    </div>
                </div>
            ` : ''}
        </div>
    `;
}

function renderVlmAnalysis(vlmAnalysis) {
    const safeAnalysis = escapeHtml(vlmAnalysis).replace(/\n/g, '<br>');

    return `
        <div class="d-flex align-items-center gap-2 mb-3">
            <div class="scan-icon">
                <i class="fa-solid fa-brain"></i>
            </div>
            <div>
                <h3 class="h5 fw-bold mb-1">AI Food Analysis</h3>
                <p class="small text-secondary mb-0">Simple dietary advice for hypertension management.</p>
            </div>
        </div>

            <div class="tip-box">
                <p class="small mb-0">${safeAnalysis}</p>
            </div>
        </div>
    `;
}

async function predictFood() {
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);

    loading.classList.remove('d-none');
    emptyResults.classList.add('d-none');
    results.innerHTML = '';

    predictBtn.disabled = true;
    setStatus('Analysing', 'text-bg-warning');

    try {
        const response = await fetch('/api/predict-food', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        console.log('Food API response:', data);

        if (!response.ok) {
            throw new Error(data.detail || 'Food prediction failed');
        }

        if (!data.predictions || data.predictions.length === 0) {
            throw new Error('No prediction result returned from the server.');
        }

        const topPrediction = data.predictions[0];

        results.innerHTML = renderPrediction(topPrediction, 0);

        const vlmText =
            data.vlm_analysis ||
            data.vlmAnalysis ||
            data.analysis ||
            data.ai_food_analysis;

        if (vlmText) {
            if (analysisSection) {
                analysisSection.classList.remove('d-none');
            }

            if (vlmAnalysisResult) {
                vlmAnalysisResult.innerHTML = renderVlmAnalysis(vlmText);
            }
        } else {
            if (analysisSection) {
                analysisSection.classList.remove('d-none');
            }

            if (vlmAnalysisResult) {
                vlmAnalysisResult.innerHTML = `
                    <div class="alert alert-warning rounded-4 mb-0">
                        <strong>AI Food Analysis not shown.</strong><br>
                        Backend did not return <code>vlm_analysis</code>.
                        Check your terminal for <code>VLM analysis failed</code>.
                    </div>
                `;
            }
        }

        setStatus('Complete', 'text-bg-success');

    } catch (error) {
        results.innerHTML = `
            <div class="alert alert-danger rounded-4">
                <strong>Error:</strong> ${escapeHtml(error.message)}
            </div>
        `;

        setStatus('Error', 'text-bg-danger');

    } finally {
        loading.classList.add('d-none');
        predictBtn.disabled = false;
    }
}