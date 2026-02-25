#!/usr/bin/env python3
# ============================================================
#  main.py — WEATHER MASTER BOT
#  Non-stop, auto-detect market baru setiap hari
# ============================================================

import time, logging, sys
from datetime import datetime, date
from config import SCAN_INTERVAL_SECONDS, BANKROLL, DRY_RUN, REPORT_INTERVAL_MINUTES, PRIVATE_KEY
from market_scanner import fetch_all_weather_events
from pws import fetch_station
from quant import find_best_signal
from executor import get_client, execute_trade
from telegram_notify import notify_started, notify_events_found, notify_opportunity, notify_trade, notify_hourly, notify_stop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)

def run():
    logger.info("="*55)
    logger.info("  🌍  WEATHER MASTER BOT")
    logger.info(f"  Mod: {'DRY RUN' if DRY_RUN else '🔴 LIVE!'} | Scan: {SCAN_INTERVAL_SECONDS}s")
    logger.info("="*55)

    client         = get_client() if "ISI" not in PRIVATE_KEY and not DRY_RUN else None
    scan_count     = 0
    total_opps     = 0
    total_trades   = 0
    total_wins     = 0
    session_profit = 0.0
    hour_profit    = 0.0
    last_report    = time.time()

    # Market cache
    cached_events    = []
    last_fetch       = 0
    last_fetch_date  = None
    REFRESH_INTERVAL = 1800  # 30 minit

    notify_started(DRY_RUN)
    logger.info("\n🤖 Bot berjalan... (Ctrl+C untuk henti)\n")

    try:
        while True:
            scan_count += 1
            now  = time.time()
            today = date.today()

            logger.info(f"\n{'─'*50}")
            logger.info(f"  SCAN #{scan_count} | {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}")
            logger.info(f"{'─'*50}")

            # ── Refresh events ─────────────────────────────
            if not cached_events or today != last_fetch_date or now - last_fetch > REFRESH_INTERVAL:
                logger.info("🔄 Refresh weather events...")
                cached_events   = fetch_all_weather_events()
                last_fetch      = now
                last_fetch_date = today

                if cached_events:
                    notify_events_found(cached_events)
                else:
                    logger.warning("⚠️  Tiada weather events. Tunggu 5 minit...")
                    time.sleep(300)
                    continue

            # ── Scan setiap event ──────────────────────────
            logger.info(f"📊 Scan {len(cached_events)} events...")

            for event in cached_events:
                try:
                    # Ambil max temp — auto map ICAO → PWS
                    station_data = fetch_station(event.station_code, event.wu_unit)

                    if station_data is None:
                        logger.warning(
                            f"  ⚠️  {event.city} "
                            f"[{event.station_code}] offline"
                        )
                        continue

                    from config import ICAO_TO_PWS
                    pws = ICAO_TO_PWS.get(event.station_code, event.station_code)
                    logger.info(
                        f"  📍 {event.city} [{event.station_code}→{pws}] | "
                        f"MAX: {station_data.max_temp_c}°C/{station_data.max_temp_f}°F | "
                        f"Skrg: {station_data.temp_now_c}°C/{station_data.temp_now_f}°F"
                    )

                    # Quant analysis
                    signal = find_best_signal(
                        buckets      = event.buckets,
                        station_data = station_data,
                        bankroll     = BANKROLL
                    )

                    if signal is None:
                        logger.info(f"     💤 Tiada edge")
                        continue

                    # EDGE DITEMUI!
                    total_opps += 1
                    logger.info(
                        f"\n  🎯 EDGE! {event.city} | '{signal.bucket_label}' | "
                        f"{signal.action} @ ${signal.entry_price:.3f}\n"
                        f"     Edge={signal.edge*100:.1f}% | EV=+${signal.ev:.3f} | Bet=${signal.bet_size:.2f}"
                    )

                    notify_opportunity(event, signal, DRY_RUN)

                    total_trades += 1
                    success = execute_trade(client, signal, DRY_RUN)
                    notify_trade(event, signal, success, DRY_RUN)

                    if success:
                        total_wins     += 1
                        profit          = signal.bet_size * signal.ev
                        session_profit += profit
                        hour_profit    += profit
                        logger.info(f"  💰 +${profit:.4f} USDC")

                    time.sleep(0.5)

                except Exception as e:
                    logger.error(f"  ❌ Error {event.city}: {e}")
                    continue

            # ── Laporan sejam ──────────────────────────────
            if (time.time() - last_report) / 60 >= REPORT_INTERVAL_MINUTES:
                notify_hourly(scan_count, total_opps, total_trades, total_wins,
                              hour_profit, len(cached_events), DRY_RUN)
                hour_profit = 0.0
                last_report = time.time()

            win_rate = (total_wins/total_trades*100) if total_trades else 0
            logger.info(
                f"\n  📈 {total_wins}/{total_trades} menang ({win_rate:.0f}%) | "
                f"Profit: ${session_profit:.4f}\n"
                f"  ⏳ Seterusnya dalam {SCAN_INTERVAL_SECONDS}s..."
            )
            time.sleep(SCAN_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        logger.info("\n👋 Bot dihentikan")
        notify_stop(session_profit, total_trades, DRY_RUN)
    except Exception as e:
        logger.critical(f"\n🚨 {e}")
        logger.exception("Stack trace:")
        sys.exit(1)

if __name__ == "__main__":
    run()
