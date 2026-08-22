import os
import re
from datetime import datetime, timedelta, timezone

from telegram import ChatPermissions, Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters


# ==============================
# SETTINGS
# ==============================

BOT_TOKEN = os.environ["BOT_TOKEN"]
MUTE_MINUTES = 10


# ==============================
# X / TWITTER LINK DETECTION
# ==============================

X_LINK_REGEX = re.compile(
    r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[^\s]+",
    re.IGNORECASE
)


def is_valid_x_status(url: str) -> bool:
    """
    Accept only:

    https://x.com/username/status/123456
    https://twitter.com/username/status/123456

    Reject:

    https://x.com/i/status/123456
    https://x.com/username?s=09
    https://x.com/username
    https://x.com/search?q=test
    """

    # Remove punctuation that may be attached to the URL
    url = url.rstrip(".,!?;:)]}>\"'")

    pattern = re.compile(
        r"^https?://(?:www\.)?(?:x\.com|twitter\.com)/"
        r"[A-Za-z0-9_]+/status/\d+/?$",
        re.IGNORECASE
    )

    return bool(pattern.fullmatch(url))


# ==============================
# MESSAGE HANDLER
# ==============================

async def check_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    # Safety checks
    if not message or not user or not chat:
        return

    # Only work in groups
    if chat.type not in ("group", "supergroup"):
        return

    # ==============================
    # IGNORE ADMINS / OWNER
    # ==============================

    member = await chat.get_member(user.id)

    if member.status in ("administrator", "creator"):
        return

    # ==============================
    # GET MESSAGE TEXT
    # ==============================

    text = message.text or message.caption or ""

    if not text:
        return

    # ==============================
    # FIND X LINKS
    # ==============================

    links = X_LINK_REGEX.findall(text)

    if not links:
        return

    # ==============================
    # CHECK LINKS
    # ==============================

    invalid_links = [
        link
        for link in links
        if not is_valid_x_status(link)
    ]

    # Everything is valid
    if not invalid_links:
        return

    # ==============================
    # DELETE MESSAGE
    # ==============================

    try:

        await message.delete()

        print(
            f"Deleted invalid X link from "
            f"{user.username or user.id}"
        )

    except Exception as e:

        print(
            f"DELETE ERROR: {type(e).__name__}: {e}"
        )

        return

    # ==============================
    # MUTE USER
    # ==============================

    until_date = (
        datetime.now(timezone.utc)
        + timedelta(minutes=MUTE_MINUTES)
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
            f"SUCCESS: Muted "
            f"{user.username or user.id} "
            f"for {MUTE_MINUTES} minutes"
        )

    except Exception as e:

        print(
            f"MUTE ERROR: {type(e).__name__}: {e}"
        )

        return

    # ==============================
    # WARNING MESSAGE
    # SAME TOPIC / SESSION
    # ==============================

    name = user.first_name or "User"

    try:

        # Get the topic where the violation happened
        thread_id = message.message_thread_id

        warning_text = (
            "⚠️ <b>Invalid X Link</b>\n\n"

            f"👤 <b>{name}</b> has been muted "
            f"for <b>{MUTE_MINUTES} minutes</b>.\n\n"

            "❌ Only direct X post links are allowed.\n\n"

            "✅ <b>Correct format:</b>\n"
            "<code>https://x.com/username/status/123456</code>"
        )

        # Send warning inside the same topic
        if thread_id:

            await context.bot.send_message(

                chat_id=chat.id,

                message_thread_id=thread_id,

                text=warning_text,

                parse_mode="HTML"
            )

        else:

            # Normal group message (no topic)
            await context.bot.send_message(

                chat_id=chat.id,

                text=warning_text,

                parse_mode="HTML"
            )

        print(
            f"Warning message sent for {user.id}"
        )

    except Exception as e:

        print(
            f"WARNING MESSAGE ERROR: "
            f"{type(e).__name__}: {e}"
        )


# ==============================
# START BOT
# ==============================

def main():

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .build()
    )

    # Listen for normal messages and captions
    app.add_handler(
        MessageHandler(
            filters.TEXT | filters.CAPTION,
            check_link
        )
    )

    print(
        "Engagement Link Guard is running..."
    )

    app.run_polling()


# ==============================
# RUN
# ==============================

if __name__ == "__main__":
    main()
