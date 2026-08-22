import os
import re
from datetime import datetime, timedelta, timezone

from telegram import Update, ChatPermissions
from telegram.ext import (
    Application,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.environ["BOT_TOKEN"]

# How long the user is muted
MUTE_MINUTES = 10

# Detect ANY X/Twitter link
X_LINK_REGEX = re.compile(
    r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[^\s]+",
    re.IGNORECASE,
)


async def check_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    if not message or not user or not chat:
        return

    # Only work in groups/supergroups
    if chat.type not in ["group", "supergroup"]:
        return

    # Ignore admins and group owner
    try:
        member = await chat.get_member(user.id)

        if member.status in ["administrator", "creator"]:
            return

    except Exception as e:
        print(f"Member check error: {e}")
        return

    # Get message text/caption
    text = message.text or message.caption or ""

    # Look for X/Twitter links
    if not X_LINK_REGEX.search(text):
        return

    username = user.username

    if username:
        display_name = f"@{username}"
    else:
        display_name = user.full_name

    # Remember the topic this message came from
    thread_id = message.message_thread_id

    # --------------------------------
    # 1. DELETE THE LINK MESSAGE
    # --------------------------------

    try:
        await message.delete()
        print(f"Deleted X/Twitter link from {display_name}")

    except Exception as e:
        print(f"Delete error: {e}")

    # --------------------------------
    # 2. MUTE THE USER
    # --------------------------------

    until_date = datetime.now(timezone.utc) + timedelta(
        minutes=MUTE_MINUTES
    )

    muted = False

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
            ),
            until_date=until_date,
        )

        muted = True

        print(
            f"Muted {display_name} for "
            f"{MUTE_MINUTES} minutes"
        )

    except Exception as e:
        print(f"Mute error: {e}")

    # --------------------------------
    # 3. SEND REPORT/WARNING
    # --------------------------------

    if muted:
        warning = (
            f"🚨 <b>Engagement Link Guard</b>\n\n"
            f"{display_name}, your message was removed "
            f"because X/Twitter links are not allowed "
            f"in this group.\n\n"
            f"🔇 <b>Action:</b> Muted for "
            f"{MUTE_MINUTES} minutes.\n\n"
            f"⚠️ Please follow the engagement rules."
        )
    else:
        warning = (
            f"🚨 <b>Engagement Link Guard</b>\n\n"
            f"{display_name}, your X/Twitter link "
            f"was removed because external X/Twitter "
            f"links are not allowed in this group.\n\n"
            f"⚠️ The bot could not mute the user. "
            f"Please contact an admin."
        )

    try:
        await context.bot.send_message(
            chat_id=chat.id,
            text=warning,
            parse_mode="HTML",
            message_thread_id=thread_id,
        )

        print("Warning message sent.")

    except Exception as e:
        print(f"Warning message error: {e}")


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Watch normal text messages and captions
    app.add_handler(
        MessageHandler(
            filters.TEXT | filters.CAPTION,
            check_link,
        )
    )

    print("Engagement Link Guard is running...")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
