# ⚽ Sports Match Predictor: End-to-End ML Pipeline

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![LightGBM](https://img.shields.io/badge/Model-LightGBM-green)
![Scikit-Learn](https://img.shields.io/badge/Library-Scikit--Learn-orange)
![License](https://img.shields.io/badge/License-MIT-grey)

A production-ready Machine Learning pipeline designed to predict football match outcomes (specifically **Corner** and **Over/Under** markets). 

While the current configuration is set to **LaLiga (Spain)** as a demo, the architecture is modular and **adaptable to any league** supported by the data provider structure. This project demonstrates a full cycle of MLOps: from event processing and rolling-window feature extraction to probability calibration and model evaluation.

> **⚠️ Data Access Disclaimer**
> This repository showcases the **ML Engineering logic** and **feature pipeline**.
> The original data extraction layer connected to a third-party API. To respect the provider's **Terms of Service** and Intellectual Property, the scraping implementation has been replaced with a **Mock Interface** (`src/scraper/fast_client.py`).
>
> To run the pipeline, you must provide your own data source following the schema in `data/raw/` or use the included sample generation scripts.

## 🚀 Key Features

### 1. Advanced Feature Engineering (`src/features`)
We move beyond raw statistics by constructing temporal features that capture team momentum:
* **Rolling Windows:** Calculates moving averages (e.g., last 5 matches) for metrics like xG, Shots inside box, and Corners.
* **Form & Trend Analysis:** Computes `trend_` features (Current vs. Average) to detect spikes or dips in performance.
* **Contextual Metrics:**
    * **Dynamic Elo Rating:** Calculated round-by-round to quantify team strength relative to the opponent.
    * **Rest Days:** Impact of fatigue based on calendar gaps.
* **Comparative Features:** Automatically generates `diff_` (Home - Away) and `ratio_` features.

### 2. Robust Validation Strategy
Time-series data requires strict validation to avoid look-ahead bias:
* **Chronological Split:** Training and validation sets are split strictly by `round` (matchweek).
* **Gap Buffering:** Implements a `VAL_GAP` (e.g., 3 rounds) to prevent information leakage between close matches.

### 3. State-of-the-Art Modeling (`src/models`)
* **Algorithm:** LightGBM Classifier with dynamic class weighting (`scale_pos_weight`) to handle imbalances in high-line markets.
* **Calibration:** Post-processing with `CalibratedClassifierCV` (Sigmoid) to convert raw model scores into true, bet-able probabilities.
* **Optimization:** Automatic threshold tuning maximizing F1-Score on the validation set.

## 📂 Project Structure

```bash
├── data/                  # Data storage (Gitignored except samples)
├── notebooks/             # EDA and prototyping notebooks
├── src/
│   ├── features/          # ETL & Feature Engineering logic
│   ├── models/            # LightGBM training & calibration
│   ├── scraper/           # Data fetching interfaces (Mocked) & Elo logic
│   └── utils/             # Helper functions (IO, parsers)
├── scripts/               # Entry points for pipeline execution
├── config.py              # Configuration (League ID, Thresholds)
└── main.py                # Main execution orchestration
```

## ⚙️ Adaptability & Configuration

This pipeline is agnostic to the specific league. To adapt it to another tournament (e.g., Premier League, Serie A):

1.  **`src/config.py`**: Update the `LALIGA_ID` (or rename to `TOURNAMENT_ID`) to match your data provider's ID.
2.  **`src/models/train_lgbm.py`**: Update the `BIG_TEAMS` set. This feature flags historical powerhouses (e.g., changing 'Real Madrid' to 'Manchester City') to capture team dominance bias.
3.  **Derbies**: Update the `DERBIS` dictionary in `config.py` to flag high-intensity local rivalries.

## 🛠️ Setup & Usage

### 1. Installation
Clone the repository and install dependencies:
```bash
git clone [https://github.com/your-username/sports-predictor-pipeline.git](https://github.com/your-username/sports-predictor-pipeline.git)
pip install -r requirements.txt
```
### 2. Data Pipeline

Since the scraper is mocked to comply with ToS, you have two options:
* **Option A:** Place your own `matches_laliga.csv` in `data/raw/` following the schema.
* **Option B:** Use the sample data provided in the repo (`data/raw/matches_laliga_sample.csv`) to test the flow.

Generate the feature set (rolling windows, trends, elo):
```bash
python -m scripts.prepare_dataset
```

## Training & Evaluation
Run the temporal validation loop. This will train the model round-by-round, calibrating probabilities on the validation fold:

```bash
python -m src.models.train_lgbm
```

## 📊Sample Metrics (Backtest)
* **ROC-AUC (Test)**: ~0.72 - 0.75 (depending on season volatility).

* **Calibration**: The model output reflects true probabilities (e.g., a 0.60 score correlates to a ~60% win rate in the long run).
