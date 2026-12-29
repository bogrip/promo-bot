"""Збирає акції з відкритих Telegram-каналів і публікує у ваш канал."""
import hashlib, html, json, os, re, sys, time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# Канали-джерела (без @). Додавайте свої.
SOURCES = ["rozetka_ua", "allonews", "epicentrk_sale", "foxtrotcomua", "uamoyo",
           "elmir_ua", "skay_ua", "silposilpo", "novapostcorp", "OGoMono",
           "polis4u", "hotlinefinance"]
MAX_AGE_DAYS = 3     # щоб перший запуск не вивалив увесь архів
STATE = Path(__file__).with_name("seen.json")

GIVEAWAY = re.compile(
    r"розіграш|розіграє|розігру|конкурс|виграй|виграти|вигравай|giveaway|\bприз(и|ів|ом|у)?\b", re.I)


def category(text: str) -> str | None:
    """Публікуємо лише розіграші."""
    return "🎉 Розіграш" if GIVEAWAY.search(text) else None


def fingerprint(text: str) -> str:
    """Однаковий текст, опублікований двічі, дає той самий відбиток."""
    plain = re.sub(r"\W+", "", text.lower())
    return "h:" + hashlib.sha1(plain.encode()).hexdigest()[:16]


def parse(page: str) -> list[dict]:
    posts = []
    for msg in BeautifulSoup(page, "html.parser").select("div.tgme_widget_message[data-post]"):
        body = msg.select_one(".tgme_widget_message_text")
        stamp = msg.select_one("a.tgme_widget_message_date time[datetime]")
        if body and stamp:
            posts.append({"id": msg["data-post"],
                          "text": body.get_text("\n", strip=True),
                          "date": datetime.fromisoformat(stamp["datetime"])})
    return posts


def deadline(text: str, today: date) -> date | None:
    """Найпізніша дата виду 31.12 або 31.12.2026 у тексті."""
    found = []
    for d, m, y in re.findall(r"(?<![\d.])(\d{1,2})\.(\d{2})(?:\.(\d{4}))?(?![\d.]*\d)", text):
        try:
            value = date(int(y) if y else today.year, int(m), int(d))
        except ValueError:
            continue
        # "05.01" без року в грудні означає наступний рік
        if not y and (today - value).days > 180:
            value = value.replace(year=today.year + 1)
        found.append(value)
    return max(found, default=None)


def is_fresh(post: dict, seen: set, now: datetime) -> bool:
    end = deadline(post["text"], now.date())
    return (post["id"] not in seen
            and fingerprint(post["text"]) not in seen
            and now - post["date"] <= timedelta(days=MAX_AGE_DAYS)
            and (end is None or end >= now.date()))


def render(post: dict, today: date) -> str:
    title = post["text"][:300].strip()
    if len(post["text"]) > 300:
        title = title.rsplit(" ", 1)[0] + "…"
    label = category(post["text"])
    lines = [f"<b>{label}</b>"] if label else []
    lines.append(html.escape(title))
    end = deadline(post["text"], today)
    if end:
        lines.append(f"⏳ До {end:%d.%m.%Y}")
    lines.append(f'<a href="https://t.me/{post["id"]}">Деталі та правила</a>')
    return "\n\n".join(lines)


def send(token: str, chat: str, message: str) -> None:
    for _ in range(3):
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": message, "parse_mode": "HTML"},
                          timeout=20)
        if r.status_code != 429:
            break
        time.sleep(r.json()["parameters"]["retry_after"] + 1)
    if not r.ok:
        sys.exit(f"Telegram: {r.status_code} {r.text}")


def main() -> None:
    dry = "--dry" in sys.argv
    token, chat = os.environ.get("BOT_TOKEN"), os.environ.get("CHAT_ID")
    skipped = os.environ.get("SKIPPED_CHAT_ID")  # необов'язково
    if not dry and not (token and chat):
        sys.exit("Задайте BOT_TOKEN і CHAT_ID (або запустіть з --dry)")
    seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    now = datetime.now(timezone.utc)

    posts = []
    for name in SOURCES:
        try:
            r = requests.get(f"https://t.me/s/{name}", timeout=20)
            r.raise_for_status()
            found = parse(r.text)
            print(f"{name}: {len(found)} постів" + ("" if found else "  <-- перевірте джерело"))
            posts += found
        except requests.RequestException as e:
            print(f"{name}: помилка {e}")

    for post in sorted(posts, key=lambda p: p["date"]):
        if not is_fresh(post, seen, now):
            continue
        target = chat if category(post["text"]) else skipped
        if dry:
            if category(post["text"]):
                print("---\n" + render(post, now.date()))
        elif target:
            send(token, target, render(post, now.date()))
            time.sleep(3)
        else:
            continue
        seen.update({post["id"], fingerprint(post["text"])})
        if not dry:
            STATE.write_text(json.dumps(sorted(seen)))


if __name__ == "__main__":
    main()
