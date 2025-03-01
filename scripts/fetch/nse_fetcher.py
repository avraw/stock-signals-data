import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
from nsepython import nsefetch, nse_eq
from dotenv import load_dotenv

from ..db.postgresql import DatabaseSession
from ..db.redis_cache import RedisCache, get_daily_price_cache_key, get_company_info_cache_key

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
logger = logging.getLogger(__name__)

class NSEFetcher:
    def __init__(self):
        self.cache = RedisCache()
        self.PRICE_CACHE_TTL = 300  # 5 minutes
        self.INFO_CACHE_TTL = 86400  # 24 hours

    def get_company_info(self, symbol: str) -> Optional[Dict]:
        """
        Fetch company information from NSE
        First checks cache, if not found fetches from NSE
        """
        cache_key = get_company_info_cache_key(symbol)
        
        # Try to get from cache first
        cached_data = self.cache.get(cache_key)
        if cached_data:
            logger.debug(f"Cache hit for company info: {symbol}")
            return cached_data

        try:
            # Fetch from NSE
            logger.info(f"Fetching company info from NSE: {symbol}")
            info = nsefetch(f'https://www.nseindia.com/api/quote-equity?symbol={symbol}')
            
            if info:
                # Extract relevant information
                company_data = {
                    'symbol': symbol,
                    'company_name': info.get('info', {}).get('companyName'),
                    'sector': info.get('info', {}).get('industry'),
                    'series': info.get('info', {}).get('series')
                }
                
                # Cache the data
                self.cache.set(cache_key, company_data, ttl=self.INFO_CACHE_TTL)
                return company_data
                
        except Exception as e:
            logger.error(f"Error fetching company info for {symbol}: {str(e)}")
            return None

    def get_daily_price(self, symbol: str, date: datetime = None) -> Optional[Dict]:
        """
        Fetch daily price data for a symbol
        First checks cache, if not found fetches from NSE
        """
        date = date or datetime.now()
        date_str = date.strftime('%Y-%m-%d')
        cache_key = get_daily_price_cache_key(symbol, date_str)
        
        # Try to get from cache first
        cached_data = self.cache.get(cache_key)
        if cached_data:
            logger.debug(f"Cache hit for daily price: {symbol} {date_str}")
            return cached_data

        try:
            # Fetch from NSE
            logger.info(f"Fetching daily price from NSE: {symbol} {date_str}")
            price_data = nse_eq(symbol)
            
            if price_data:
                # Extract relevant information
                daily_data = {
                    'symbol': symbol,
                    'trading_date': date_str,
                    'open': float(price_data.get('open', 0)),
                    'high': float(price_data.get('dayHigh', 0)),
                    'low': float(price_data.get('dayLow', 0)),
                    'close': float(price_data.get('lastPrice', 0)),
                    'volume': int(price_data.get('totalTradedVolume', 0))
                }
                
                # Cache the data
                self.cache.set(cache_key, daily_data, ttl=self.PRICE_CACHE_TTL)
                return daily_data
                
        except Exception as e:
            logger.error(f"Error fetching daily price for {symbol}: {str(e)}")
            return None

    def save_company_info(self, symbol: str) -> bool:
        """Save company information to database"""
        company_data = self.get_company_info(symbol)
        if not company_data:
            return False

        try:
            with DatabaseSession() as session:
                # Using raw SQL for upsert
                query = """
                INSERT INTO companies (symbol, company_name, sector, series)
                VALUES (:symbol, :company_name, :sector, :series)
                ON CONFLICT (symbol) 
                DO UPDATE SET 
                    company_name = EXCLUDED.company_name,
                    sector = EXCLUDED.sector,
                    series = EXCLUDED.series;
                """
                session.execute(query, company_data)
                return True
        except Exception as e:
            logger.error(f"Error saving company info for {symbol}: {str(e)}")
            return False

    def save_daily_price(self, symbol: str, date: datetime = None) -> bool:
        """Save daily price data to database"""
        price_data = self.get_daily_price(symbol, date)
        if not price_data:
            return False

        try:
            with DatabaseSession() as session:
                # Using raw SQL for insert
                query = """
                INSERT INTO daily_prices 
                (symbol, trading_date, open, high, low, close, volume)
                VALUES 
                (:symbol, :trading_date, :open, :high, :low, :close, :volume)
                ON CONFLICT DO NOTHING;
                """
                session.execute(query, price_data)
                return True
        except Exception as e:
            logger.error(f"Error saving daily price for {symbol}: {str(e)}")
            return False

    def bulk_save_daily_prices(self, prices_data: List[Dict]) -> bool:
        """Bulk save daily price data to database"""
        if not prices_data:
            return False

        try:
            with DatabaseSession() as session:
                # Using raw SQL for bulk insert
                query = """
                INSERT INTO daily_prices 
                (symbol, trading_date, open, high, low, close, volume)
                VALUES 
                (:symbol, :trading_date, :open, :high, :low, :close, :volume)
                ON CONFLICT DO NOTHING;
                """
                session.execute(query, prices_data)
                return True
        except Exception as e:
            logger.error(f"Error in bulk save of daily prices: {str(e)}")
            return False

# Example usage:
# fetcher = NSEFetcher()
# company_info = fetcher.get_company_info("TCS")
# daily_price = fetcher.get_daily_price("TCS")
# fetcher.save_company_info("TCS")
# fetcher.save_daily_price("TCS")
