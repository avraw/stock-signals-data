import os
import uuid
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from ..db.postgresql import DatabaseSession
from ..fetch.nse_fetcher import NSEFetcher
from ..db.redis_cache import RedisCache
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
logger = logging.getLogger(__name__)

class BatchProcessor:
    def __init__(self):
        self.fetcher = NSEFetcher()
        self.cache = RedisCache()
        self.batch_size = int(os.getenv('BATCH_SIZE', 1000))

    def _create_batch_log(self) -> str:
        """Create a new batch log entry"""
        try:
            with DatabaseSession() as session:
                batch_id = str(uuid.uuid4())
                query = """
                INSERT INTO batch_logs 
                (batch_id, start_time, status)
                VALUES 
                (:batch_id, :start_time, :status)
                """
                session.execute(
                    query,
                    {
                        'batch_id': batch_id,
                        'start_time': datetime.now(),
                        'status': 'RUNNING'
                    }
                )
                return batch_id
        except Exception as e:
            logger.error(f"Error creating batch log: {str(e)}")
            raise

    def _update_batch_log(self, batch_id: str, status: str, records_processed: int, error_details: Dict = None):
        """Update batch log with completion status"""
        try:
            with DatabaseSession() as session:
                query = """
                UPDATE batch_logs 
                SET end_time = :end_time,
                    status = :status,
                    records_processed = :records_processed,
                    error_details = :error_details
                WHERE batch_id = :batch_id
                """
                session.execute(
                    query,
                    {
                        'batch_id': batch_id,
                        'end_time': datetime.now(),
                        'status': status,
                        'records_processed': records_processed,
                        'error_details': error_details
                    }
                )
        except Exception as e:
            logger.error(f"Error updating batch log: {str(e)}")
            raise

    def get_nse_symbols(self) -> List[str]:
        """Get list of NSE symbols"""
        try:
            with DatabaseSession() as session:
                result = session.execute("SELECT symbol FROM companies")
                return [row['symbol'] for row in result]
        except Exception as e:
            logger.error(f"Error fetching NSE symbols: {str(e)}")
            return []

    def process_companies(self, symbols: Optional[List[str]] = None) -> bool:
        """Process company information for given symbols or all companies"""
        batch_id = self._create_batch_log()
        records_processed = 0
        errors = []

        try:
            if not symbols:
                # If no symbols provided, get all from database
                symbols = self.get_nse_symbols()

            logger.info(f"Starting batch {batch_id} for {len(symbols)} companies")

            for symbol in symbols:
                try:
                    if self.fetcher.save_company_info(symbol):
                        records_processed += 1
                    if records_processed % 100 == 0:
                        logger.info(f"Processed {records_processed} companies")
                except Exception as e:
                    errors.append({
                        'symbol': symbol,
                        'error': str(e)
                    })
                    logger.error(f"Error processing company {symbol}: {str(e)}")

            status = 'COMPLETED' if not errors else 'COMPLETED_WITH_ERRORS'
            self._update_batch_log(
                batch_id=batch_id,
                status=status,
                records_processed=records_processed,
                error_details={'errors': errors} if errors else None
            )
            return True

        except Exception as e:
            logger.error(f"Batch {batch_id} failed: {str(e)}")
            self._update_batch_log(
                batch_id=batch_id,
                status='FAILED',
                records_processed=records_processed,
                error_details={'error': str(e)}
            )
            return False

    def process_daily_prices(self, 
                           symbols: Optional[List[str]] = None,
                           start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None) -> bool:
        """Process daily prices for given symbols and date range"""
        batch_id = self._create_batch_log()
        records_processed = 0
        errors = []

        try:
            if not symbols:
                symbols = self.get_nse_symbols()

            if not start_date:
                start_date = datetime.now() - timedelta(days=7)
            if not end_date:
                end_date = datetime.now()

            logger.info(
                f"Starting batch {batch_id} for {len(symbols)} companies "
                f"from {start_date.date()} to {end_date.date()}"
            )

            current_date = start_date
            while current_date <= end_date:
                date_prices = []
                
                for symbol in symbols:
                    try:
                        price_data = self.fetcher.get_daily_price(symbol, current_date)
                        if price_data:
                            date_prices.append(price_data)
                            records_processed += 1

                        if len(date_prices) >= self.batch_size:
                            self.fetcher.bulk_save_daily_prices(date_prices)
                            date_prices = []

                    except Exception as e:
                        errors.append({
                            'symbol': symbol,
                            'date': current_date.strftime('%Y-%m-%d'),
                            'error': str(e)
                        })
                        logger.error(
                            f"Error processing daily price for {symbol} "
                            f"on {current_date.date()}: {str(e)}"
                        )

                # Save any remaining prices
                if date_prices:
                    self.fetcher.bulk_save_daily_prices(date_prices)

                if records_processed % 1000 == 0:
                    logger.info(f"Processed {records_processed} daily prices")

                current_date += timedelta(days=1)

            status = 'COMPLETED' if not errors else 'COMPLETED_WITH_ERRORS'
            self._update_batch_log(
                batch_id=batch_id,
                status=status,
                records_processed=records_processed,
                error_details={'errors': errors} if errors else None
            )
            return True

        except Exception as e:
            logger.error(f"Batch {batch_id} failed: {str(e)}")
            self._update_batch_log(
                batch_id=batch_id,
                status='FAILED',
                records_processed=records_processed,
                error_details={'error': str(e)}
            )
            return False

# Example usage:
# processor = BatchProcessor()
# Single company test:
# processor.process_companies(['TCS'])
# processor.process_daily_prices(['TCS'])
