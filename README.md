# EatWise.AI

A Bachelor of Computer Science final-year project exploring **food image classification, retrieval-augmented generation and tabular machine learning** in a Malaysian nutrition education application. This is an academic research prototype, not a diagnostic tool or validated medical device.

## Architecture and implementation

- **Computer vision:** fine-tuned a Vision Transformer (ViT) to classify 11 food categories, integrated into a FastAPI image-upload workflow.
- **Retrieval and generation:** multilingual Sentence Transformers, ChromaDB and Groq LLM APIs; retrieved source context and user profile support educational responses.
- **Tabular ML:** an experimental XGBoost risk indicator with a serialized model artifact; not a clinical assessment.
- **Application:** Python/FastAPI, SQLAlchemy/PostgreSQL, HTML/CSS/JavaScript, profile and conversation workflows.

```mermaid
flowchart LR
  U[Image or text input] --> A[FastAPI]
  A --> V[ViT classifier]
  A --> R[Sentence Transformers and ChromaDB]
  A --> X[XGBoost indicator]
  V --> G[LLM response]
  R --> G
  A --> P[(PostgreSQL)]
  G --> U
```

## FYP experimental evaluation

| Model | Reported result | Scope |
|---|---:|---|
| ViT food classifier | 1,544 / 1,650 correct (93.6%) | 11-class evaluation; independent holdout pending |
| XGBoost | 92.14% accuracy on 751 records | Experimental tabular model; not clinical validation |

The ViT evaluation split was used during development. The reported accuracy should not be interpreted as fully independent holdout or real-world deployment performance. Next steps: freeze an independent test split, report per-class precision/recall/F1, and publish reproducible training metadata.

**Classes:** fish and chips, fried noodles, fried rice, hamburger, kaya toast, laksa, mixed rice, nasi lemak, popiah, roti canai, satay.

## Repository guide

- `main.py`: FastAPI routes, model inference and assistant integration.
- `database.py`, `db_models.py`: SQLAlchemy configuration and schemas.
- `rag/`: retrieval service and curated knowledge corpus.
- `vit-myfood-v2-final/`: classifier metadata only; trained weights are not included.
- `hypertension_model.joblib`: experimental tabular model (load only trusted artifacts).
- `templates/`, `static/`: application UI.
- `test_*.py`: existing test scripts; some require a running app.

## Run locally (development only)

Python 3.11 or 3.12 and PostgreSQL recommended. The portable setup below is implemented in the [portfolio-readiness pull request #1](https://github.com/muhamadhakimi195-ship-it/EatWise.AI/pull/1); if it is not merged yet, use that branch for the setup instructions. The default branch may still contain older local-path configuration. From the repository root:

```bash
python -m venv .venv
# Activate the virtual environment for your shell.
python -m pip install -r requirements.txt
# Copy .env.example to .env and configure your own development values.
python -c "from db_models import Base; from database import engine; Base.metadata.create_all(bind=engine)"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Use a disposable local database and development Groq API key. For image inference, provide an authorized compatible trained Hugging Face ViT checkpoint (model weights, config and preprocessing configuration) with `FOOD_MODEL_PATH`. The default is `vit-myfood-v2-final/` in the repository root. The loader uses CUDA when available, otherwise CPU.

The trained image weights and exact training dataset/splits are not distributed here, so the image classifier cannot be reproduced from this checkout alone. The RAG embedding model may need to download on first use. Dependencies, database and external service credentials are prerequisites. Never commit secrets or enter real health records.

## Limitations and outstanding work

- Current authentication compares stored credentials directly. **Do not expose this instance or enter real passwords or health records.** Password hashing, migration/reset policy, cookie/CORS hardening and privacy/security review are prerequisites for public hosting.
- The public code does not include the complete model training pipeline or trained image weights. A model card and independent evaluation remain outstanding.
- No medical efficacy or production reliability is asserted. Educational only; model-generated information requires appropriate human oversight.

Built at Universiti Teknologi MARA (UiTM). Portfolio focus: image classification, ML evaluation, inference integration, retrieval and backend engineering.
