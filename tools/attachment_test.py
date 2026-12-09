# -*- coding: utf-8 -*-
"""測試公司信箱能否收到 HTML 附件。寄兩封信：A＝.html 附件，B＝.zip（內含 .html）附件。"""
import io
import os
import smtplib
import ssl
import sys
import zipfile
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

TEST_PAGE = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<title>附件測試</title></head>
<body style="font-family:'Microsoft JhengHei',Arial,sans-serif;max-width:600px;margin:40px auto">
<h2>✅ 附件可以正常開啟</h2>
<p>請按下面的按鈕，確認能下載 Word 檔：</p>
<button id="b" style="font-size:16px;padding:8px 20px">下載測試 Word 檔</button>
<p id="ok" style="color:green;display:none">✅ 按鈕可以運作（請確認已下載「測試.doc」並能用 Word 打開）</p>
<script>
document.getElementById('b').onclick = function () {
  var html = '<html><head><meta charset="utf-8"></head><body><h1>測試文件</h1>'
           + '<p>如果你能在 Word 看到這段文字，就代表網頁可以產生 Word 檔。</p></body></html>';
  var blob = new Blob(['\\ufeff', html], {type: 'application/msword'});
  var a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = '測試.doc';
  document.body.appendChild(a); a.click(); a.remove();
  document.getElementById('ok').style.display = 'block';
};
</script></body></html>"""


def send(subject, body, filename, data):
    user = os.environ["SMTP_USER"]
    sender = os.environ.get("MAIL_FROM") or user
    to = [a.strip() for a in (os.environ.get("MAIL_TO") or ",".join(config.MAIL_TO)).split(",") if a.strip()]
    if not to:
        sys.exit("沒有收件人：請在 GitHub Secrets 設定 MAIL_TO")
    msg = MIMEMultipart()
    msg["Subject"], msg["From"], msg["To"] = subject, formataddr(("金融新聞摘要", sender)), ", ".join(to)
    msg.attach(MIMEText(body, "html", "utf-8"))
    part = MIMEApplication(data, Name=filename)
    part.add_header("Content-Disposition", "attachment", filename=("utf-8", "", filename))
    msg.attach(part)
    port = int(os.environ.get("SMTP_PORT") or "587")
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=60) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(user, os.environ["SMTP_PASSWORD"])
        s.sendmail(sender, to, msg.as_string())
    print(f"已寄出：{subject} → {', '.join(to)}")


def main():
    html = TEST_PAGE.encode("utf-8")
    body = ("<p>這是<b>附件測試信</b>（{v}）。</p>"
            "<ol><li>請確認有沒有看到附件「{f}」</li>"
            "<li>{step}</li>"
            "<li>網頁打開後，按「下載測試 Word 檔」，確認能下載並用 Word 打開</li></ol>"
            "<p>沒收到這封信的話，請檢查垃圾信件匣。</p>")
    send("【附件測試 A】HTML 附件", body.format(v="A：HTML 附件", f="附件測試.html",
         step="點兩下附件，確認能用瀏覽器打開"), "附件測試.html", html)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("附件測試.html", html)
    send("【附件測試 B】ZIP 附件", body.format(v="B：ZIP 壓縮檔附件", f="附件測試.zip",
         step="解壓縮後，點兩下裡面的「附件測試.html」，確認能用瀏覽器打開"), "附件測試.zip", buf.getvalue())


if __name__ == "__main__":
    main()
