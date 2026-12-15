# 台灣金融經濟新聞每日摘要

每天早上自動抓 **工商時報、經濟日報、中央社** 的新聞，並以 **東方日報、星洲日報**（馬來西亞中文媒體，自動轉繁體）補充馬來西亞與泰國消息；RSS 版面沒收錄的新聞用 Bing／Google 新聞搜尋補抓。依下列分類篩選，寄 HTML Email 給收件人（依此順序排列）：

1. 🏦 央行與國家經濟政策（央行、利率、匯率、金管會、國發會、主計總處…）
2. 💰 重大金融時事（限台灣：台股、銀行、壽險、金控…）
3. 📈 台灣經濟動態
4. 🚗 租賃業情報（中租、裕融、新鑫、和潤等主要租賃公司，排除贊助、公益活動）
5. 🇨🇳 大陸重大經濟
6. 🌏 馬來西亞・泰國（只收中文新聞）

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
   | `MAIL_TO` | `a@company.com,b@company.com` | **收件人**，多人用逗號分隔 |

3. 到 **Actions** 頁面 → 「每日金融新聞摘要」→ **Run workflow** 手動跑一次測試。

### 寄件信箱怎麼選
- **Gmail（最簡單）**：開兩步驟驗證 → [應用程式密碼](https://myaccount.google.com/apppasswords) 產生 16 碼密碼填入 `SMTP_PASSWORD`。
  寄到公司信箱前可先請 IT 確認不會被擋成垃圾信。
- **公司信箱**：向 IT 索取 SMTP 主機與帳號。若公司用 Microsoft 365，通常是 `smtp.office365.com:587`，
  但需 IT 開啟該帳號的「SMTP AUTH」。

## 📝 新聞挑選器（自選新聞產生 Word 簡報）

每天信件上方有「挑選新聞，產生 Word 簡報」按鈕，連到
https://0220yunn0220.github.io/tw-news/

- 勾選要的新聞，可修改摘要、加評論，按「產生 Word 簡報」下載 `.docx`
- Word 檔在瀏覽器內產生，不經過任何伺服器；勾選狀態存在自己電腦的瀏覽器
- 網頁每天跟著信件更新（只保留當天）
- Word 版面依 `templates/新聞格式規範.md`（樣張：`templates/新聞摘錄模板.docx`）：
  首頁 LOGO＋「YYYY/MM/DD 新聞報導摘錄」＋可點的編號目錄；之後各則新聞連續排列，
  標題「N. 標題(來源 YYYY.MM.DD)」、內文左右對齊、每則結尾「回首頁」；每頁有「日盛台駿國際租賃版權所有」浮水印
- 公司 LOGO：把 PNG 檔放在 `assets/logo.png` 就會出現在 Word 首頁
- 網頁由 `picker_template.html` 產生，Word 版面在這個檔案的 `buildDocx` 調整
- 只想更新網頁不寄信：Actions →「每日金融新聞摘要」→ Run workflow，取消勾選「是否寄信」

首次啟用：repo 的 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。

## 本機執行

```bash
pip install -r requirements.txt
python news_digest.py --dry-run      # 只產生 output/news_YYYYMMDD.html 預覽，不寄信
```

寄信需先設定環境變數 `SMTP_HOST`、`SMTP_PORT`、`SMTP_USER`、`SMTP_PASSWORD`。

## 調整
- **改收件人**：GitHub Secrets 的 `MAIL_TO`（多人用逗號分隔）
- **改分類順序**：`config.py` 的 `DISPLAY_ORDER`
- **追蹤其他租賃公司**：`config.py` 租賃業分類的 `keywords`，以及 `BING_NEWS_SEARCHES`、`GOOGLE_NEWS_SEARCHES` 的搜尋字
- **改寄送時間**：`daily.yml` 的 `cron`（UTC 時間，台北 = UTC+8）
- **漏抓／多抓**：在 `config.py` 對應分類的 `keywords` 加字，或在 `exclude` 加排除字
- **新增來源**：在 `FEEDS` 加一行 RSS 網址，或在 `GOOGLE_NEWS_SEARCHES` 加一組 Google 新聞搜尋
