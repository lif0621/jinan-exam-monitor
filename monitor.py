import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
import os
import json

# 从 GitHub Secrets 读取配置
EMAIL_USER = os.environ.get("EMAIL_USER")
EMAIL_PASS = os.environ.get("EMAIL_PASS")
TO_EMAIL = os.environ.get("TO_EMAIL")

# 监控列表
TARGETS = [
    {"name": "公务员", "url": "https://jinan.dtdjzx.gov.cn/", "keyword": "考试录用公务员"},
    {"name": "事业单位", "url": "http://jnhrss.jinan.gov.cn/col/col18625/index.html", "keyword": "市属事业单位公开招聘"}
]

# 记录已发送链接的文件
HISTORY_FILE = "sent_links.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(list(history), f)

def send_email(subject, content):
    msg = MIMEText(content, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = EMAIL_USER
    msg["To"] = TO_EMAIL
    try:
        server = smtplib.SMTP_SSL("smtp.qq.com", 465) # 默认用QQ邮箱，如果用其他邮箱需修改
        server.login(EMAIL_USER, EMAIL_PASS)
        server.sendmail(EMAIL_USER, [TO_EMAIL], msg.as_string())
        server.quit()
        print("邮件发送成功")
    except Exception as e:
        print(f"邮件发送失败: {e}")

def main():
    history = load_history()
    new_links_found = False

    for target in TARGETS:
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(target["url"], headers=headers, timeout=30)
            resp.encoding = 'utf-8' # 确保中文不乱码
            soup = BeautifulSoup(resp.text, "html.parser")
            
            for a in soup.find_all("a"):
                text = a.get_text(strip=True)
                href = a.get("href")
                if target["keyword"] in text and ("公告" in text or "简章" in text):
                    # 补全相对链接
                    if href and not href.startswith("http"):
                        base_url = "https://jinan.dtdjzx.gov.cn" if "dtdjzx" in target["url"] else "http://jnhrss.jinan.gov.cn"
                        href = base_url + ("" if href.startswith("/") else "/") + href
                    
                    if href and href not in history:
                        print(f"发现新公告: {text}")
                        subject = f"【济南考试提醒】{target['name']}有新公告"
                        content = f"标题：{text}\n链接：{href}\n\n请尽快查看！"
                        send_email(subject, content)
                        history.add(href)
                        new_links_found = True
        except Exception as e:
            print(f"检查 {target['name']} 失败: {e}")

    if new_links_found:
        save_history(history)

if __name__ == "__main__":
    main()
