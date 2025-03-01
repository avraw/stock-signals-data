# Stock Signals Data Pipeline

A Python-based data pipeline system for fetching, processing, and analyzing stock market data from the National Stock Exchange (NSE) of India.

## Features

- Automated data fetching from NSE
- Batch processing capabilities
- PostgreSQL database for data storage
- Redis caching for improved performance
- Configurable data processing pipeline

## Prerequisites

- Python 3.8+
- PostgreSQL
- Redis

## Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd stock-signals-data
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
```
Edit the `.env` file with your database credentials and other configurations.

5. Initialize the PostgreSQL database:
- Create a database named `stock_signals`
- Run the initialization script from `schemas/postgresql/init.sql`

## Project Structure

```
stock-signals-data/
├── features/           # Processed feature files
├── metadata/          # Metadata files
├── processed/         # Intermediate processed data
├── raw/              # Raw data files
├── schemas/          # Database schemas
├── scripts/
│   ├── batch/       # Batch processing scripts
│   ├── clean/       # Data cleaning utilities
│   ├── db/          # Database utilities
│   ├── fetch/       # Data fetching scripts
│   └── transform/   # Data transformation scripts
```

## Usage

1. Fetch data for a single company:
```bash
python scripts/fetch_single_company.py
```

2. Run batch processing:
```bash
python -m scripts.batch.processor
```

## Configuration

The system can be configured through environment variables in the `.env` file:

- `POSTGRES_*`: PostgreSQL connection settings
- `REDIS_*`: Redis connection settings
- `BATCH_SIZE`: Number of records to process in each batch
- `LOG_LEVEL`: Logging verbosity level

## License

[MIT License](LICENSE)
