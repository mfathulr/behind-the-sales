# Behind the Sales

**Retail Performance & Customer Behavior Analytics** — a Senior Data Analyst portfolio project transforming raw transactional data (UCI Online Retail II) into auditable SQL models, governed KPIs, and executive-ready Tableau dashboards.

## Tech Stack

- **Database:** DuckDB (embedded analytical database)
- **Transformation Layer:** SQL (`sql/`)
- **Engineering & Validation:** Python (`src/behind_the_sales/`), `pytest`, `ruff`
- **Intermediate Storage:** Parquet
- **BI & Visualization:** Tableau
- **Environment Management:** `uv` (Python 3.12)

## Repository Structure

```text
behind-the-sales/
├── config/           # Project and dataset YAML configurations
├── data/             # Immutable raw source, staging, processed, and metadata
├── database/         # Local DuckDB database directory (files gitignored)
├── docs/             # Charter, requirements, data/metric dictionaries, ADRs
├── src/              # Python package for ingestion, profiling, validation
├── sql/              # Ordered SQL transformation layers (00_setup -> 06_metrics)
├── notebooks/        # Exploratory analysis notebooks
├── reports/          # Profiling, data quality, and business analysis outputs
├── dashboards/       # Tableau workbooks and dashboard screenshots
├── presentation/     # Executive presentation materials
└── tests/            # Unit, integration, and data quality tests
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/mfathulr/behind-the-sales.git
cd behind-the-sales
```

### 2. Create the Python environment

Using `uv` (recommended):

```bash
uv sync
```

Or using `pip`:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Place the source dataset

Download the **UCI Online Retail II** dataset from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (DOI: `10.24432/C5CG6D`, CC BY 4.0) and place the unmodified workbook at:

```text
data/raw/online_retail_II.xlsx
```

### 4. Run verification tests

```bash
uv run pytest
```

## Data Handling Rules

- Raw source files in `data/raw/` are treated as **immutable** and excluded from Git.
- Generated Parquet files and `.duckdb` database files are excluded from Git and recreated reproducibly from code and SQL.
- Small audit artifacts (manifests, checksums, profiling summaries, documentation, and tests) are version-controlled.
