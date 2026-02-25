# ============================================================
#  telegram_notify.py
# ============================================================

import requests, logging
from datetime import datetime
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)

def send(msg, silent=False):
    if "ISI" in TELEGRAM_BOT_TOKEN:
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": msg,
                  "parse_mode": "HTML", "disable_notification": silent},
            timeout=10
        )
        return r.status_code == 200
    except Exception as e:
        logger.warning(f"Telegram: {e}")
        return False

def notify_started(dry_run, event_count=0):
    send(
        f"🌍 <b>WEATHER MASTER BOT DIMULAKAN</b>\n{'━'*30}\n"
        f"📋 Mod     : {'🔵 DRY RUN' if dry_run else '🔴 LIVE'}\n"
        f"🌆 Bandar  : Seoul, London, Dallas, Atlanta,\n"
        f"             Buenos Aires, Seattle, Miami, Toronto,\n"
        f"             Paris, Wellington, Chicago, Ankara, Sao Paulo\n"
        f"🔄 Interval: 2 minit\n"
        f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )

def notify_events_found(events):
    if not events:
        return
    lines = [f"📋 <b>EVENTS AKTIF ({len(events)})</b>\n{'━'*30}"]
    for e in events:
        lines.append(f"📍 <b>{e.city}</b> {e.date_str} | {e.station_code} | {len(e.buckets)} buckets")
    send("\n".join(lines), silent=True)

def notify_opportunity(event, signal, dry_run):
    mode = "[SIM]" if dry_run else "[LIVE]"
    send(
        f"🎯 <b>{mode} EDGE DITEMUI!</b>\n{'━'*30}\n"
        f"📍 <b>{event.city}</b> — {event.date_str}\n"
        f"🌡️ Station : {event.station_code}\n{'━'*30}\n"
        f"🎲 Bucket  : <b>{signal.bucket_label}</b>\n"
        f"📊 Action  : <b>{signal.action}</b> @ ${signal.entry_price:.3f}\n{'━'*30}\n"
        f"🧮 <b>QUANT:</b>\n"
        f"   Kita    : <b>{signal.true_prob*100:.0f}%</b>\n"
        f"   Pasaran : <b>{signal.market_prob*100:.0f}%</b>\n"
        f"   Edge    : <b>{signal.edge*100:.1f}%</b>\n"
        f"   EV/dollar: <b>+${signal.ev:.3f}</b>\n"
        f"   Bet     : <b>${signal.bet_size:.2f} USDC</b>\n{'━'*30}\n"
        f"🧠 {signal.reason}"
    )

def notify_trade(event, signal, success, dry_run):
    mode = "[SIM]" if dry_run else ""
    emoji = "✅" if success else "❌"
    send(
        f"{emoji} <b>{mode} {'BERJAYA' if success else 'GAGAL'}</b>\n"
        f"📍 {event.city} | {signal.bucket_label} | {signal.action}\n"
        f"💰 {'+'if success else '-'}${signal.bet_size * signal.ev:.4f} USDC\n"
        f"⏰ {datetime.now().strftime('%H:%M:%S')}"
    )

def notify_hourly(scans, opps, trades, wins, profit, events_count, dry_run):
    win_rate = (wins/trades*100) if trades > 0 else 0
    send(
        f"📊 <b>LAPORAN SEJAM — {datetime.now().strftime('%H:%M %d/%m')}</b>\n{'━'*30}\n"
        f"📋 Mod           : {'🔵 DRY RUN' if dry_run else '🔴 LIVE'}\n"
        f"🌍 Events aktif  : <b>{events_count}</b>\n{'━'*30}\n"
        f"🔍 Scan           : <b>{scans}</b>\n"
        f"🎯 Edge jumpa     : <b>{opps}</b>\n"
        f"⚡ Trade           : <b>{trades}</b>\n"
        f"✅ Menang          : <b>{wins}</b> ({win_rate:.0f}%)\n{'━'*30}\n"
        f"💰 Profit sejam    : <b>${profit:.4f} USDC</b>\n"
        f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )

def notify_stop(profit, trades, dry_run):
    send(
        f"🛑 <b>BOT DIHENTIKAN</b>\n"
        f"{'DRY RUN' if dry_run else 'LIVE'} | Trade: {trades} | Profit: ${profit:.4f}\n"
        f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )
