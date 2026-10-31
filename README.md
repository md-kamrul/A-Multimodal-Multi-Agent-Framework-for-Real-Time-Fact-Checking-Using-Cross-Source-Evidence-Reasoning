# Multimodal Multi-Agent Real-Time News Fact-Checking System

A research-grade multimodal multi-agent framework for real-time news verification that performs claim-level fact checking through evidence-grounded cross-source reasoning.

## Research Objective

> Develop a multimodal multi-agent framework for real-time news verification that performs claim-level fact checking through evidence-grounded cross-source reasoning.

## Key Features

- **Multimodal Input**: Text, images, news cards, URLs
- **Claim-Level Verification**: Atomic claim decomposition and independent verification
- **Multi-Agent Architecture**: 9 specialized agents with orchestrated execution
- **Real-Time Web Research**: Fresh Internet searches for evidence retrieval
- **Source Credibility Model**: 5-tier source ranking with configurable scores
- **Evidence Relationship Classification**: SUPPORTS / PARTIALLY_SUPPORTS / CONTRADICTS / IRRELEVANT / INSUFFICIENT
- **Cross-Source Contradiction Detection**: Explicit disagreement analysis
- **Temporal Reasoning**: Detects outdated, reposted, and time-inconsistent claims
- **Image Context Verification**: Semantic visual reasoning beyond simple OCR
- **Evidence-Grounded Judgment**: Final verdicts based only on retrieved evidence
- **Explainable Reports**: Detailed fact-check reports with full evidence trails
- **Multilingual**: English and Bangla support
- **Ablation Experiments**: Compare against baselines and component ablations

## Architecture

```
USER → STREAMLIT → FASTAPI → ORCHESTRATOR
                                    ↓
                           Input Agent → Claim Agent
                                    ↓
                    Image Agent ←→ Web Research Agent
                                    ↓
                         Evidence Verification Agent
                                    ↓
                       Contradiction Detection Agent
                                    ↓
                        Temporal Reasoning Agent
                                    ↓
                              Judge Agent
                                    ↓
                        Report Generation Agent
```

## Setup

### 1. Clone and Install

```bash
cd cse498RNew
python -m venv venv
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
```

### 3. Run the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

### 4. Run the Frontend (in another terminal)

```bash
streamlit run frontend/streamlit_app.py
```

### 5. Open the App

Navigate to `http://localhost:8501` in your browser.

## Usage

1. Select input type (Text / Image / URL)
2. Enter your news content
3. Click **Fact Check**
4. Watch the agent pipeline progress in real-time
5. Review claim-level verdicts and evidence
6. Download the report (JSON / TXT / PDF)

## Verdicts

| Verdict | Description |
|---------|-------------|
| TRUE | All claims verified with strong evidence |
| MOSTLY_TRUE | Most claims verified, minor inaccuracies |
| PARTIALLY_TRUE | Some claims verified, some not |
| MISLEADING | Claims technically true but presented misleadingly |
| MOSTLY_FALSE | Most claims contradicted by evidence |
| FALSE | Claims directly contradicted by strong evidence |
| UNVERIFIABLE | Insufficient evidence to determine |
| NOT_FACT_CHECKABLE | Content is opinion/prediction, not factual |

## Source Credibility Tiers

| Tier | Score | Examples |
|------|-------|---------|
| 1 | 1.00 | Government, regulatory bodies, official statements |
| 2 | 0.90 | Reuters, AP, BBC, AFP |
| 3 | 0.75 | Established national newspapers |
| 4 | 0.50 | Unknown blogs, aggregators |
| 5 | 0.20 | Social media, unverified posts |

## Project Structure

```
├── app.py                      # Entry point
├── backend/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # Configuration
│   ├── orchestrator.py         # Pipeline orchestrator
│   ├── agents/                 # 9 specialized agents
│   ├── tools/                  # Web search, OCR, ranking
│   ├── models/                 # Schemas + database
│   ├── services/               # Storage, evidence, reporting
│   └── api/                    # FastAPI routes
├── frontend/
│   ├── streamlit_app.py        # Streamlit UI
│   └── components/             # Reusable UI components
├── research/
│   ├── datasets/               # Evaluation datasets
│   ├── baselines/              # Baseline implementations
│   └── experiments/            # Experiment runner + metrics
├── data/                       # Local storage (gitignored)
└── tests/                      # Test suite
```

## Evaluation

Run the terminal evaluator against the 30-claim dataset. Each claim is sent
through the real multi-agent pipeline and the pipeline's overall verdict is
compared with the dataset's `claim_verdict`.

### Step-by-step evaluation

1. Activate the virtual environment and install dependencies:

   ```bash
   cd /Users/kamrul/Developer/cse498RNew
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Configure an OpenAI API key. The pipeline also uses web search, so configure
   any search provider required by your `.env` settings:

   ```bash
   cp .env.example .env
   # Edit .env and set OPENAI_API_KEY and search settings as needed.
   ```

3. Run a one-claim smoke test:

   ```bash
   python -m evaluation.evaluate \
     --dataset data/evaluation/eval_dataset_40claims.json \
     --limit 1
   ```

4. Run the complete evaluation:

   ```bash
   python -m evaluation.evaluate \
     --dataset data/evaluation/eval_dataset_40claims.json \
     --output data/evaluation/results.json
   ```

5. Read the terminal output for exact accuracy and macro accuracy. The JSON
   report also contains each claim's expected verdict, predicted verdict,
   duration, errors, per-verdict accuracy, and confusion matrix.

The evaluator exits with status `0` after a completed run and status `2` when
the dataset cannot be loaded or validated. A pipeline failure is recorded as
an error result rather than silently counted as correct.

Run experiments:

```python
from research.experiments.experiment_runner import ExperimentRunner
from research.experiments.ablation_configs import get_all_configs
from research.datasets.dataset_loader import load_dataset

dataset = load_dataset("research/datasets/sample_dataset.json")
runner = ExperimentRunner()
results = await runner.run_all_experiments(get_all_configs(), dataset)
```

## Research Hypotheses

- **H1**: Multi-agent > single LLM for fact-checking accuracy
- **H2**: Claim decomposition improves verification
- **H3**: Contradiction detection reduces false positives/negatives
- **H4**: Source credibility weighting improves evidence selection
- **H5**: Multimodal reasoning improves image-based misinformation detection
- **H6**: Temporal reasoning improves detection of outdated news
- **H7**: Evidence-grounded judging improves reliability

## Technology Stack

- **Frontend**: Streamlit
- **Backend**: FastAPI + Python
- **AI**: OpenAI API (GPT-4o / GPT-4o-mini)
- **Database**: SQLite + SQLAlchemy
- **OCR**: EasyOCR
- **Storage**: Local filesystem only

## Security

- API keys stored in `.env` (gitignored)
- No cloud storage — all data stays local
- File uploads stored locally
- Delete button for privacy

## License

Research use only.
