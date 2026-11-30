"""텔레그램 설정 진단 (조회만 함, 메시지를 보내지 않음).

- 토큰이 어느 봇의 것인지 (getMe)
- 최근 이 봇에게 메시지를 보낸 채팅 목록 (getUpdates) 과 TELEGRAM_CHAT_ID 가 일치하는지

공개 저장소의 Actions 기록에 개인 텔레그램 ID 가 남지 않도록, ID 는 끝 3자리만 보여 준다.
실행: python -m telegram_bot.diagnose
"""
from __future__ import annotations

import sys

import requests

from config.settings import settings


def _tail(v) -> str:
    s = str(v)
    return f"…{s[-3:]}" if len(s) > 3 else "…"


def main() -> int:
    token, want = settings.telegram_token, settings.telegram_chat_id
    if not token:
        print("❌ TELEGRAM_TOKEN 이 비어 있습니다.")
        return 1
    base = f"https://api.telegram.org/bot{token}"
    me = requests.get(f"{base}/getMe", timeout=20)
    if me.status_code != 200:
        print(f"❌ 토큰이 올바르지 않습니다 (HTTP {me.status_code}). BotFather 의 '숫자:영문' 토큰만 넣으세요.")
        return 1
    bot = me.json().get("result", {})
    print(f"✅ 토큰 정상 — 이 토큰의 봇: @{bot.get('username')} (이름: {bot.get('first_name')})")
    print("   ↳ 텔레그램에서 '시작'을 누르고 메시지를 보낸 봇이 바로 이 봇이어야 합니다.")

    wh = requests.get(f"{base}/getWebhookInfo", timeout=20).json().get("result", {})
    if wh.get("url"):
        print("⚠️ 이 봇에 웹훅이 설정되어 있어 최근 메시지 목록을 볼 수 없습니다(다른 서비스가 이 봇을 쓰는 중).")

    ups = requests.get(f"{base}/getUpdates", params={"limit": 100}, timeout=20).json().get("result", [])
    chats: dict[str, tuple[str, str]] = {}
    for u in ups:
        msg = u.get("message") or u.get("edited_message") or u.get("channel_post") or u.get("my_chat_member") or {}
        chat = msg.get("chat") or {}
        if "id" in chat:
            chats[str(chat["id"])] = (chat.get("type", "?"), chat.get("first_name") or chat.get("title") or "")
    print(f"\n최근 24시간 안에 이 봇에게 메시지를 보낸 채팅: {len(chats)}개")
    for cid, (ctype, _name) in chats.items():  # 공개 기록이므로 이름은 출력하지 않는다
        print(f"   - 종류 {ctype}, ID 끝자리 {_tail(cid)}")

    print(f"\n설정된 TELEGRAM_CHAT_ID: {'비어 있음' if not want else '끝자리 ' + _tail(want)}"
          f"{'' if want.lstrip('-').isdigit() or not want else ' ⚠️ 숫자가 아님'}")
    if want and str(bot.get("id")) == want:
        print("❌ TELEGRAM_CHAT_ID 에 '봇 자신의 번호'(토큰의 ':' 앞 숫자)가 들어 있습니다. 내 채팅 ID 로 바꾸세요.")
        return 1
    if want in chats:
        print("✅ 일치 — 설정된 채팅 ID 가 이 봇과 대화한 채팅입니다.")
        return 0
    if not chats:
        print("❌ 이 봇에게 메시지를 보낸 채팅이 없습니다. 텔레그램에서 위의 봇을 찾아 '시작'을 누르고 "
              "아무 메시지나 보낸 뒤 다시 진단하세요.")
    elif len(chats) == 1:
        print("❌ 불일치 — 이 봇과 대화한 채팅은 1개인데, 설정된 ID 와 다릅니다. 위 목록의 끝자리와 맞는 숫자로 "
              "TELEGRAM_CHAT_ID 를 바꾸세요.")
    else:
        print("❌ 불일치 — 위 목록 중 내 채팅의 ID 로 TELEGRAM_CHAT_ID 를 바꾸세요.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
