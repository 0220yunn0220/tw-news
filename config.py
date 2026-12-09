# -*- coding: utf-8 -*-
"""設定檔：新聞來源、分類關鍵字、收件人。要調整篩選規則改這裡就好。"""

# ── 收件人 ─────────────────────────────────────────────
# 也可用環境變數 MAIL_TO 覆蓋（多人用逗號分隔）
MAIL_TO = [
]

# 抓取最近幾小時內的新聞（早上寄信時，24 小時可涵蓋前一天到今早）
HOURS_WINDOW = 24

# 每個分類最多列幾則
MAX_PER_CATEGORY = 15

# 個別分類上限（沒列的用 MAX_PER_CATEGORY）
MAX_BY_CATEGORY = {"🌏 馬來西亞・泰國": 12}

# ── 新聞來源（RSS）────────────────────────────────────────
# (來源名稱, 版面, RSS 網址)
FEEDS = [
    # 工商時報
    ("工商時報", "要聞", "https://www.ctee.com.tw/rss_web/livenews/policy"),
    ("工商時報", "金融", "https://www.ctee.com.tw/rss_web/livenews/finance"),
    ("工商時報", "兩岸", "https://www.ctee.com.tw/rss_web/livenews/china"),
    ("工商時報", "產業", "https://www.ctee.com.tw/rss_web/livenews/industry"),
    ("工商時報", "國際", "https://www.ctee.com.tw/rss_web/livenews/world"),
    # 經濟日報
    ("經濟日報", "要聞", "https://money.udn.com/rssfeed/news/1001/10846?ch=money"),
    ("經濟日報", "產業", "https://money.udn.com/rssfeed/news/1001/5591?ch=money"),
    ("經濟日報", "金融", "https://money.udn.com/rssfeed/news/1001/5592?ch=money"),
    ("經濟日報", "兩岸", "https://money.udn.com/rssfeed/news/1001/5589?ch=money"),
    ("經濟日報", "國際", "https://money.udn.com/rssfeed/news/1001/5588?ch=money"),
    # 中央社
    ("中央社", "財經", "https://feeds.feedburner.com/rsscna/finance"),
    ("中央社", "兩岸", "https://feeds.feedburner.com/rsscna/mainland"),
    ("中央社", "國際", "https://feeds.feedburner.com/rsscna/intworld"),
]

# ── Google 新聞補抓 ──────────────────────────────────────
# RSS 版面不一定收錄的主題，用 Google 新聞搜尋補抓。
#   sites：只收這些網站（網域 → 顯示名稱）
#   edition：Google 新聞版本（語言／地區）
#   category：指定歸入的分類（不填 = 跟一般新聞一樣用關鍵字分類）
#   require / exclude：標題至少要含一個 require 字、不能含 exclude 字（不分大小寫）
#   require_place：（選填）標題另外還要含一個地名字，確保是該國新聞
TW_SITES = {
    "ctee.com.tw": "工商時報",
    "money.udn.com": "經濟日報",
    "cna.com.tw": "中央社",
}
SEA = "🌏 馬來西亞・泰國"
ZH_TW = "hl=zh-TW&gl=TW&ceid=TW:zh-Hant"

GOOGLE_NEWS_SEARCHES = [
    {"query": "租賃 OR 中租 OR 裕融 OR 和潤 OR 租賃公會", "sites": TW_SITES, "edition": ZH_TW},
    {"query": "馬來西亞 OR 大馬 OR 令吉 OR 吉隆坡", "sites": TW_SITES, "edition": ZH_TW},
    {"query": "泰國 OR 泰銖 OR 曼谷", "sites": TW_SITES, "edition": ZH_TW},
    # 馬來西亞：星洲日報（簡體，程式會轉成繁體）
    {
        "query": "国家银行 OR 令吉 OR 马股 OR 财政部 OR 财案 OR 大马 OR 马来西亚",
        "sites": {"sinchew.com.my": "星洲日報"},
        "edition": ZH_TW,
        "simplified": True,  # 簡體標題轉繁體
        "category": SEA,
        "require_place": ["大马", "马来西亚", "马股", "令吉", "国家银行", "安华", "首相",
                          "财政部", "财案", "吉隆坡", "拓马", "马国"],
        "require": ["经济", "利率", "国家银行", "令吉", "马股", "财政", "财案", "预算",
                    "通胀", "GDP", "出口", "进口", "投资", "关税", "汇率", "成长", "贸易",
                    "税", "债", "银行", "油价", "电费", "补贴", "外资"],
        # 排除他國新聞與個別公司財報
        "exclude": ["中国", "印尼", "澳洲", "欧元", "美股", "日本", "韩国", "新加坡",
                    "净利", "派息", "配股", "季报", "营收"],
    },
    # 泰國：Bangkok Post、Nation Thailand（英文）
    {
        "query": '"Bank of Thailand" OR baht OR economy OR GDP OR inflation OR '
                 '"interest rate" OR budget OR exports OR tariff OR "SET index"',
        "sites": {"bangkokpost.com": "Bangkok Post", "nationthailand.com": "Nation Thailand"},
        "edition": "hl=en-TH&gl=TH&ceid=TH:en",
        "category": SEA,
        "require": ["Bank of Thailand", "econom", "GDP", "inflation",
                    "interest rate", "policy rate", "budget", "export", "tariff",
                    "trade deal", "fiscal", "SET index", "stock", "investment",
                    "World Bank", "IMF", "debt", "Finance Ministry", "finance minister",
                    "stimulus", "growth", "power tariff", "electricity", "FDI"],
        "exclude": ["murder", "police", "football", "festival", "concert", "gold slips",
                    "Brent", "Korea", "Myanmar", "Airline", "airport"],
    },
]

# ── 分類與關鍵字 ─────────────────────────────────────────
# 順序 = 優先順序：一則新聞只歸入第一個命中的分類
# 「bonus_sections」：來自這些版面的新聞，命中分類關鍵字時分數加權
CATEGORIES = [
    {
        "name": "🚗 租賃業情報",
        "keywords": [
            "租賃", "融資租賃", "租賃公會", "中租", "裕融", "和潤", "迪和",
            "合迪", "仲信", "裕富", "台中銀租賃", "兆豐租賃", "華南租賃",
            "第一金租賃", "上海商銀租賃", "應收帳款", "分期付款", "車貸",
            "設備融資", "動產擔保",
        ],
        # 「租賃住宅」「包租代管」等房屋租賃不算租賃業
        "exclude": ["租屋", "包租代管", "社會住宅", "租金補貼", "房東", "房客", "租賃住宅"],
        # 標題含這些字＝贊助、公益、活動等非商業新聞，不收
        "exclude_title": [
            "贊助", "冠名", "基金會", "公益", "論壇", "捐贈", "捐款", "志工", "獎學金",
            "活動", "試辦", "球賽", "羽球", "路跑", "音樂會", "頒獎", "獲獎", "表揚",
            "尾牙", "關懷", "淨灘", "植樹", "愛心", "慈善", "校園", "力挺",
        ],
        # 標題含這些字＝新產品、新業務、政策法規、營運財務，排序優先
        "boost": [
            "推出", "新產品", "新業務", "新服務", "首創", "首家", "上線", "方案", "專案",
            "融資", "授信", "放款", "業務", "金管會", "公會", "法規", "修法", "規範",
            "條例", "利率", "財報", "獲利", "EPS", "營收", "逾放", "資產品質", "併購",
            "布局", "擴展", "新市場", "中小企業", "設備", "綠能", "太陽能", "電動車",
        ],
        "bonus_sections": [],
    },
    {
        "name": SEA,
        "keywords": [
            "馬來西亞", "大馬", "令吉", "吉隆坡", "安華", "國家銀行",
            "泰國", "泰銖", "曼谷", "泰國央行",
        ],
        "require_any": [  # 須同時有金融經濟字眼，排除旅遊、社會新聞
            "經濟", "GDP", "央行", "利率", "降息", "升息", "匯率", "通膨",
            "CPI", "出口", "進口", "投資", "貿易", "關稅", "財政", "預算",
            "股", "債", "銀行", "金融", "產業", "外資", "台商", "設廠",
            "政策", "稅", "融資", "租賃", "資料中心", "半導體", "製造",
        ],
        "exclude": ["旅遊", "觀光客", "景點", "美食", "演唱會"],
        "bonus_sections": ["國際"],
    },
    {
        "name": "🏦 央行與國家經濟政策",
        "keywords": [
            "央行", "楊金龍", "理監事", "升息", "降息", "利率", "存款準備率",
            "信用管制", "貨幣政策", "新台幣", "匯率", "金管會", "彭金隆",
            "國發會", "主計總處", "經濟部", "財政部", "行政院", "立法院",
            "總預算", "特別預算", "關稅", "232", "對等關稅", "稅制", "政策",
        ],
        "exclude": [],
        "bonus_sections": ["要聞"],
    },
    {
        "name": "🇨🇳 大陸重大經濟",
        "keywords": [
            "大陸", "中國", "陸股", "人民幣", "人行", "人民銀行", "國務院",
            "中共", "北京", "上證", "深證", "港股", "陸企", "一帶一路",
            "中美", "美中", "兩岸",
        ],
        "require_any": [  # 大陸新聞須同時有經濟字眼，排除純政治軍事
            "經濟", "GDP", "CPI", "PPI", "出口", "進口", "消費", "房地產",
            "債", "股", "匯", "利率", "降準", "貿易", "關稅", "產業", "企業",
            "投資", "製造", "PMI", "財政", "刺激", "人民幣", "銀行", "營收",
            "經貿", "外資", "信貸",
        ],
        "exclude": [],
        "bonus_sections": ["兩岸"],
    },
    {
        "name": "💰 重大金融時事",
        "keywords": [
            "銀行", "金控", "壽險", "保險", "證券", "券商", "台股", "加權指數",
            "外資", "投信", "債券", "公司債", "殖利率", "Fed", "聯準會",
            "鮑爾", "美元", "美債", "呆帳", "逾放", "授信", "放款", "房貸",
            "存款", "金融", "股市", "併購", "IPO", "上市", "掛牌", "董事會",
            "資本", "警示帳戶", "詐騙",
        ],
        # 排除 ETF 行銷、個股盤勢等軟性內容
        "exclude": ["受益人", "績效王", "爆天量", "最夯", "募集", "進場"],
        "bonus_sections": ["金融"],
    },
    {
        "name": "📈 台灣經濟動態",
        "keywords": [
            "經濟成長", "GDP", "景氣", "出口", "外銷訂單", "進口", "物價",
            "CPI", "通膨", "失業", "薪資", "PMI", "NMI", "製造業", "工業生產",
            "內需", "消費", "零售", "投資台灣", "經濟", "產值",
            "缺工", "電價", "能源", "核電", "產業政策",
        ],
        # 個別公司月營收、參展新聞量太大，排除
        "exclude": ["月營收", "營收年增", "營收創", "參展"],
        "bonus_sections": ["要聞", "產業", "財經"],
    },
]

# 標題含這些字一律剔除（廣告、生活軟性新聞）
GLOBAL_EXCLUDE = [
    "優惠", "抽獎", "開箱", "美食", "旅遊", "星座", "穿搭", "天氣",
    "藝人", "球賽", "直播",
]
