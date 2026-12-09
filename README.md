# 台灣金融經濟新聞每日摘要

每天早上自動抓 **工商時報、經濟日報、中央社** 的新聞，並以 **Malay Mail（馬來西亞，英文）、Bangkok Post（泰國，英文）** 補充馬來西亞與泰國消息；租賃業等 RSS 版面沒有收錄的新聞，用 Bing／Google 新聞搜尋補抓，依下列分類篩選，寄 HTML Email 給收件人：

1. 🚗 租賃業情報（中租、裕融、和潤、融資租賃…）
2. 🌏 馬來西亞・泰國（央行、財政預算、經濟成長、股匯市、投資）
3. 🏦 央行與國家經濟政策（央行、利率、匯率、金管會、國發會、主計總處…）
4. 🇨🇳 大陸重大經濟
5. 💰 重大金融時事
6. 📈 台灣經濟動態

同一則新聞多家媒體報導會合併，並標示所有來源（多家報導的排序較前）。

## 檔案

| 檔案 | 用途 |
|---|---|
| `config.py` | **收件人、新聞來源、分類關鍵字**，要調整都改這裡 |
| `news_digest.py` | 主程式 |
| `.github/workflows/daily.yml` | GitHub Actions 排程（週一至週五 07:17 台北時間） |

## 部署（GitHub Actions，免開電腦）

1. 在 GitHub 建一個 **Private** repo，把這個資料夾推上去。
2. 到 repo 的 **Settings → Secrets and variables → Actions → New repository secret**，新增：

   | 名稱 | 範例 | 說明 |
   |---|---|---|
   | `SMTP_HOST` | `smtp.gmail.com` | 寄信伺服器 |
   | `SMTP_PORT` | `587` | 587（STARTTLS）或 465（SSL） |
   | `SMTP_USER` | `yourbot@gmail.com` | 寄件帳號 |
   | `SMTP_PASSWORD` | `xxxx xxxx xxxx xxxx` | 密碼（Gmail 要用「應用程式密碼」） |
   | `MAIL_FROM` | （可省略） | 寄件人地址，預設同 `SMTP_USER` |

3. 到 **Actions** 頁面 → 「每日金融新聞摘要」→ **Run workflow** 手動跑一次測試。

### 寄件信箱怎麼選
- **Gmail（最簡單）**：開兩步驟驗證 → [應用程式密碼](https://myaccount.google.com/apppasswords) 產生 16 碼密碼填入 `SMTP_PASSWORD`。
  寄到公司信箱前可先請 IT 確認不會被擋成垃圾信。
- **公司信箱**：向 IT 索取 SMTP 主機與帳號。若公司用 Microsoft 365，通常是 `smtp.office365.com:587`，
  但需 IT 開啟該帳號的「SMTP AUTH」。

## 本機執行

```bash
pip install -r requirements.txt
python news_digest.py --dry-run      # 只產生 output/news_YYYYMMDD.html 預覽，不寄信
```

寄信需先設定環境變數 `SMTP_HOST`、`SMTP_PORT`、`SMTP_USER`、`SMTP_PASSWORD`。

## 調整
- **改收件人**：`config.py` 的 `MAIL_TO`
- **改寄送時間**：`daily.yml` 的 `cron`（UTC 時間，台北 = UTC+8）
- **漏抓／多抓**：在 `config.py` 對應分類的 `keywords` 加字，或在 `exclude` 加排除字
- **新增來源**：在 `FEEDS` 加一行 RSS 網址，或在 `GOOGLE_NEWS_SEARCHES` 加一組 Google 新聞搜尋
