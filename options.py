# CONSTANTS AND OPTIONS

#Ты лучший мировой биржевой аналитик и трейдер. Дай список оценочной себестоимости CIF базы фьючерсов на московской бирже , в сравнении с ценой фьючерсов для: природного газа, какао, нефть брент, золота, кофе, серебра, пшеницы, меди, палладия, платины, сахара, апльсинового сока, никеля и цинка

# Сводная таблица: Себестоимость (CIF/AISC) vs Цена фьючерсов (конец октября 2026)
# Актив (Фьючерс MOEX)	Базовый инструмент / Ед. изм.	Оценочная себестоимость (CIF / AISC)*	Текущая цена фьючерса (октябрь 2026)	Статус маржинальности / Драйвер
# Нефть Brent (BR)	1 баррель	$35 – $48 (до $75 для нефтеносных песков)	~$113.85	Сверхдоходы. Премия за риски в Ормузском проливе.
# Природный газ (NG)	1 MMBtu (Henry Hub)	$1.50 – $2.10	~$2.76	Комфортная. Поддержка зимним спросом в США.
# Золото (GD)	1 тр. унция	~$1,709 (AISC)	~$4,015	Рекордная маржа. Покупки мировых ЦБ.
# Серебро (SILV)	1 тр. унция	$18 – $24 (AISC)	~$54.07	Высокая. Дефицит предложения и спрос со стороны солнечной энергетики.
# Платина (PL)	1 тр. унция	$950 – $1,100	~$1,589	Стабильная. Рост промышленного потребления.
# Палладий (PD)	1 тр. унция	$900 – $1,050	~$1,044	Критическая. Рынок у дна окупаемости из-за экспансии электромобилей.
# Медь (Co)	1 фунт (в тоннах на LME)	$2.50 / фунт (~$5,500/т)	$6.39 / фунт (~$14,090/т)	Высокая. Дефицит медного концентрата и сбои плавки.
# Никель (NIC)	1 метрическая тонна	$11,000 – $13,000	~$15,829	Сжатая. Давление избыточных поставок из Индонезии.
# Цинк (ZN)	1 метрическая тонна	$2,200 – $2,500	~$3,710	Хорошая. Закрытие европейских заводов из-за тарифов на энергию.
# Какао (COCO)	1 метрическая тонна	$2,000 – $3,000	~$5,657	Повышенная. Цены скорректировались с пиков $12,000.
# Кофе (COF)	1 фунт (Arabica/Robusta)	$1.45 – $1.90	~$2.62	Высокая. Засуха в Латинской Америке ограничивает урожай.
# Пшеница (WHEAT)	1 бушель (CBOT SRW)	$4.80 – $5.60	~$6.29	Умеренная. Жара в ЕС и риски экспорта в Черноморском регионе.
# Сахар (SUGR)	1 фунт	$0.14 – $0.17	~$0.199	Сбалансированная. Окупаемость за счет снижения перепроизводства в Бразилии.
# Апельс. сок (JCE)	1 фунт	$1.25 – $1.45	~$1.425	Около нуля. Обвал рынка из-за падения потребления в США.

# *Примечание: Для металлов указан показатель AISC (All-In Sustaining Costs); для агро- и энергоносителей — средняя операционная себестоимость извлечения/производства (Cash Cost) на ключевых мировых базисах.
 
# Instrumants class codes:
#   TQBR:       MOEX Russian shares (T+1 Main Trading Session)
#   FQBR:       MOEX Foreign shares
#   TQCB:       MOEX Corporate bonds
#   TQOB:       MOEX Government bonds (OFZ)
#   SPBFUT:     SPB Exchange Futures market

# Торгуемые инструменты
INSTRUMENTS = [
    {"ticker": 'BTCUSDF', "target_volume": 15000, "class_code": "SPBFUT"},                       # вечный фьючерс на bitcoin
    {"ticker": 'GAZPF', "target_volume": 3000, "class_code": "SPBFUT"},                         # вечный фьючерс на акции Газпром
    {"ticker": 'KCJ7', "target_volume": 25000, "class_code": "SPBFUT"},                         # кофе 04 2027
    {"ticker": 'KCG7', "target_volume": 25000, "class_code": "SPBFUT"},                         # кофе 02 2027
    {"ticker": 'CCG7', "target_volume": 25000, "class_code": "SPBFUT"},                         # какао 02 2027
    {"ticker": 'CCJ7', "target_volume": 25000, "class_code": "SPBFUT"},                         # какао 04 2027
    {"ticker": 'PTZ6', "target_volume": 200, "class_code": "SPBFUT", "cost_price": 950},        # платина 12 2026
    {"ticker": 'PTH7', "target_volume": 200, "class_code": "SPBFUT", "cost_price": 950},        # платина 03 2027
    {"ticker": 'PTM7', "target_volume": 200, "class_code": "SPBFUT", "cost_price": 950},        # платина 06 2027
    {"ticker": 'PTU7', "target_volume": 200, "class_code": "SPBFUT", "cost_price": 950},        # платина 09 2027
    {"ticker": 'PDZ6', "target_volume": 300, "class_code": "SPBFUT", "cost_price": 950},        # палладий 12 2026
    {"ticker": 'PDH7', "target_volume": 300, "class_code": "SPBFUT", "cost_price": 950},        # палладий 03 2027
    {"ticker": 'PDM7', "target_volume": 300, "class_code": "SPBFUT", "cost_price": 950},        # палладий 06 2027
    {"ticker": 'PDU7', "target_volume": 300, "class_code": "SPBFUT", "cost_price": 950},        # палладий 09 2027
    # {"ticker": 'OJF7', "target_volume": 800, "class_code": "SPBFUT", "cost_price": 1.1},        # апельсиновый сок 01 2027
    {"ticker": 'NGZ6', "target_volume": 20000, "class_code": "SPBFUT", "cost_price": 2.15},     # природный газ 12 2026
    {"ticker": 'NGF7', "target_volume": 20000, "class_code": "SPBFUT", "cost_price": 2.15},     # природный газ 01 2027
    {"ticker": 'NGG7', "target_volume": 20000, "class_code": "SPBFUT", "cost_price": 2.15},     # природный газ 02 2027
    {"ticker": 'NGH7', "target_volume": 20000, "class_code": "SPBFUT", "cost_price": 2.15},     # природный газ 03 2027
    {"ticker": 'BRZ6', "target_volume": 7000, "class_code": "SPBFUT"},                          # нефть Brent 12 2026
    {"ticker": 'BRF7', "target_volume": 7000, "class_code": "SPBFUT"},                          # нефть Brent 01 2027
    {"ticker": 'BRG7', "target_volume": 7000, "class_code": "SPBFUT"},                          # нефть Brent 02 2027
    {"ticker": 'BRH7', "target_volume": 7000, "class_code": "SPBFUT"},                          # нефть Brent 03 2027
    # {"ticker": 'NCZ6', "target_volume": 750, "class_code": "SPBFUT"},                           # никель 12 2026
    # {"ticker": 'NCH7', "target_volume": 750, "class_code": "SPBFUT"},                           # никель 03 2027
    # {"ticker": 'ANZ6', "target_volume": 175, "class_code": "SPBFUT"},                           # алюминий 12 2026
    # {"ticker": 'ANH7', "target_volume": 175, "class_code": "SPBFUT"},                           # алюминий 03 2027
]
SLEEP_TIME = 10                                 # seconds - loop for alerting
TIME_DELTA = 1                                  # minutes - to look in the past for candles
MAKE_BEEP = False                               # produce sound beep on trade signal
MAKE_BALOON = True                              # produce win system baloon on trade signal
RSI_INTERVAL = 14                               # RSI default interval
RSI_MINUTE_INTERVAL = 14                        # 14 - default minute RSI
RSI_MINUTE_SELL_LEVEL = 65                      # above this = minute RSI SELL signal
RSI_MINUTE_BUY_LEVEL = 35                       # below this = minute RSI BUY signal
ACCOUNT_NAME = "Турнирный счет 450"             # Account name used for trade operations