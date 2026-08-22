import os
import re
from datetime import datetime, timedelta, timezone

from telegram import Update, ChatPermissions
from telegram.ext import Application, MessageHandler, ContextTypes, filters

BOT_TOKEN = os.environ["BOT_TOKEN"]

MUTE_MINUTES = 10

X_LINK_REGEX = re.compile(
    r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[^\s]+",
    re.IGNORECASE
)


def is_valid_x_status(url: str) -> bool:
    url = url.rstrip(".,!?;:)]}>\"'")

    pattern = re.compile(
        r"^https?://(?:www\.)?(?:x\.com|twitter\.com)/"
        r"[A-Za-z0-9_]+/status/\d+/?$",
        re.IGNORECASE
    )

    return bool(pattern.fullmatch(url))


async def check_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    if not message or not user or not chat:
        return

    if chat.type not in ["group", "supergroup"]:
        return

    # Don't punish admins/owner
    member = await chat.get_member(user.id)

    if member.status in ["administrator", "creator"]:
        return

    text = message.text or message.caption or ""

    links = X_LINK_REGEX.findall(text)

    if not links:
        return

    invalid_links = [
        link for link in links
        if not is_valid_x_status(link)
    ]

    if not invalid_links:
        return

    # Delete invalid message
    try:
        await message.delete()
        print(f"Deleted invalid link from {user.id}")
    except Exception as e:
        print(f"Delete error: {e}")

    # Mute for 10 minutes
    until_date = datetime.now(timezone.utc) + timedelta(
        minutes=MUTE_MINUTES
    )

    try:
        await context.bot.restrict_chat_member(
            chat_id=chat.id,
            user_id=user.id,
            permissions=ChatPermissions(
                can_send_messages=False,
                can_send_audios=False,
                can_send_documents=False,
                can_send_photos=False,
                can_send_videos=False,
                can_send_video_notes=False,
                can_send_voice_notes=False,
                can_send_polls=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False,
                can_change_info=False,
                can_invite_users=False,
                can_pin_messages=False
            ),
            until_date=until_date
        )

        print(
            f"SUCCESS: Muted {user.username or user.id} "
            f"for {MUTE_MINUTES} minutes"
        )

    except Exception as e:
        print(f"MUTE ERROR: {type(e).__name__}: {e}")


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(
        MessageHandler(
            filters.TEXT | filters.CAPTION,
            check_link
        )
    )

    print("Engagement Link Guard is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
