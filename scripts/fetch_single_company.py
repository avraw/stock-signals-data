import os
import sys
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from batch.processor import BatchProcessor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    if len(sys.argv) != 2:
        print("Usage: python fetch_single_company.py <SYMBOL>")
        print("Example: python fetch_single_company.py TCS")
        sys.exit(1)

    symbol = sys.argv[1].upper()
    processor = BatchProcessor()

    # First, fetch and save company info
    logger.info(f"Fetching company info for {symbol}")
    if processor.process_companies([symbol]):
        logger.info(f"Successfully saved company info for {symbol}")
    else:
        logger.error(f"Failed to save company info for {symbol}")
        sys.exit(1)

    # Then fetch last 7 days of price data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    logger.info(f"Fetching daily prices for {symbol} from {start_date.date()} to {end_date.date()}")
    if processor.process_daily_prices(
        symbols=[symbol],
        start_date=start_date,
        end_date=end_date
    ):
        logger.info(f"Successfully saved daily prices for {symbol}")
    else:
        logger.error(f"Failed to save daily prices for {symbol}")
        sys.exit(1)

if __name__ == "__main__":
    main()
