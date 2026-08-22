import os
import re
from datetime import datetime, timedelta, timezone

from telegram import Update, ChatPermissions
from telegram.ext import Application, MessageHandler, ContextTypes, filters


BOT_TOKEN = os.environ["BOT_TOKEN"]
MUTE_MINUTES = 10


# Detect X / Twitter links
X_LINK_REGEX = re.compile(
    r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[^\s]+",
    re.IGNORECASE
)


def is_valid_x_status(url: str) -> bool:
    """
    Valid:
    https://x.com/username/status/123456
    https://twitter.com/username/status/123456

    Invalid:
    https://x.com/i/status/123456
    https://x.com/username?s=09
    https://x.com/username
    https://x.com/home
    https://x.com/search?q=test
    """

    url = url.rstrip(".,!?;:)]}>\"'")

    pattern = re.compile(
        r"^https?://(?:www\.)?(?:x\.com|twitter\.com)/"
        r"(?!i/status/)"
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

    # Only work inside groups
    if chat.type not in ["group", "supergroup"]:
        return

    # Ignore admins and group owners
    member = await chat.get_member(user.id)

    if member.status in ["administrator", "creator"]:
        return

    text = message.text or message.caption or ""

    # Find X/Twitter links
    links = X_LINK_REGEX.findall(text)

    # No X link = ignore
    if not links:
        return

    # Check every X link
    invalid_links = [
        link for link in links
        if not is_valid_x_status(link)
    ]

    # Everything is valid
    if not invalid_links:
        return

    # Delete the message
    try:
        await message.delete()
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
                can_send_messages=False
            ),
            until_date=until_date
        )

        print(
            f"Muted {user.username or user.id} "
            f"for {MUTE_MINUTES} minutes"
        )

    except Exception as e:
        print(f"Mute error: {e}")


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
