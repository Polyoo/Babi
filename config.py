# ============================================================
#  config.py
# ============================================================

PRIVATE_KEY    = "0xISI_PRIVATE_KEY_ANDA"
API_KEY        = "ISI_API_KEY_ANDA"
API_SECRET     = "ISI_API_SECRET_ANDA"
API_PASSPHRASE = "ISI_PASSPHRASE_ANDA"

TELEGRAM_BOT_TOKEN = "ISI_TOKEN_BOT_TELEGRAM_ANDA"
TELEGRAM_CHAT_ID   = "ISI_CHAT_ID_ANDA"

WU_API_KEY = "6532d6454b8aa370768e63d6ba5a832e"

# Mapping: ICAO code (dari Polymarket rules) → PWS station (live, update tiap minit)
# PWS jauh lebih pantas dari airport history page!
# Chicago, Ankara, Sao Paulo belum ada PWS — guna airport code terus (fallback)
ICAO_TO_PWS = {
    "RKSI": "IINCHE10",    # Seoul Incheon → Unnam-dong PWS
    "EGLC": "ILONDO288",   # London City → London PWS
    "KDAL": "KTXDALLA1276",# Dallas → Dallas PWS
    "KATL": "KGAHAPEV1",   # Atlanta → Atlanta PWS
    "SAEZ": "IMONTEGR27",  # Buenos Aires → Montegordo PWS
    "KSEA": "KWASEATA17",  # Seattle → Seattle PWS
    "KMIA": "KFLHIALE117", # Miami → Hialeah PWS
    "CYYZ": "IMISSI113",   # Toronto → Mississauga PWS
    "LFPG": "IMITRY1",     # Paris CDG → Mitry PWS
    "NZWN": "IWGNLYAL3",   # Wellington → Wellington PWS
    "KORD": "KILBENSE15",  # Chicago O'Hare → Bensen PWS
    "LTAC": "IANKAR46",    # Ankara → Ankara PWS
    "SBGR": "IGUARU18",    # Sao Paulo → Guarulhos PWS
}

# Semua bandar yang Polymarket buat weather market
CITIES = [
    "seoul", "london", "new-york", "dallas", "atlanta",
    "buenos-aires", "seattle", "miami", "toronto", "paris",
    "wellington", "chicago", "ankara", "sao-paulo"
]

# Scan berapa hari ke hadapan
DAYS_AHEAD = 2

# Quant settings
MIN_EDGE        = 0.25
MIN_CONFIDENCE  = 0.80
KELLY_FRACTION  = 0.10
MIN_BET         = 5.0
MAX_BET         = 50.0
BANKROLL        = 100.0

DRY_RUN                 = True
SCAN_INTERVAL_SECONDS   = 120
REPORT_INTERVAL_MINUTES = 60

GAMMA_API_URL    = "https://gamma-api.polymarket.com"
POLYMARKET_HOST  = "https://clob.polymarket.com"
POLYGON_CHAIN_ID = 137
WU_API_URL       = "https://api.weather.com/v2/pws"
