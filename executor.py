# ============================================================
#  executor.py
# ============================================================

import logging
from config import PRIVATE_KEY, API_KEY, API_SECRET, API_PASSPHRASE, POLYMARKET_HOST, POLYGON_CHAIN_ID, DRY_RUN

logger = logging.getLogger(__name__)

try:
    from py_clob_client.client import ClobClient
    from py_clob_client.clob_types import ApiCreds, MarketOrderArgs, OrderType, Side
    CLOB_OK = True
except ImportError:
    CLOB_OK = False

def get_client():
    if not CLOB_OK or "ISI" in PRIVATE_KEY:
        return None
    try:
        creds = ApiCreds(api_key=API_KEY, api_secret=API_SECRET, api_passphrase=API_PASSPHRASE)
        return ClobClient(host=POLYMARKET_HOST, chain_id=POLYGON_CHAIN_ID, key=PRIVATE_KEY, creds=creds)
    except Exception as e:
        logger.error(f"❌ CLOB: {e}")
        return None

def execute_trade(client, signal, dry_run):
    if dry_run:
        logger.info(f"  [SIM] {signal.action} '{signal.bucket_label}' @ ${signal.entry_price:.3f} | ${signal.bet_size:.2f}")
        return True
    if client is None:
        return False
    try:
        order  = client.create_market_order(MarketOrderArgs(token_id=signal.token_id, amount=signal.bet_size, side=Side.BUY))
        resp   = client.post_order(order, OrderType.FOK)
        return resp and resp.get("status") == "matched"
    except Exception as e:
        logger.error(f"❌ {e}")
        return False
