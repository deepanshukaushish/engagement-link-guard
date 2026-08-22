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

# =========================
# SETTINGS
# =========================

MUTE_MINUTES = 10

# Your "Report" forum topic
REPORT_TOPIC_ID = 8

# Detect X / Twitter links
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

    # Ignore admins and owner
    try:
        member = await chat.get_member(user.id)

        if member.status in ["administrator", "creator"]:
            return

    except Exception as e:
        print(f"Member check error: {e}")
        return

    # Get message text/caption
    text = message.text or message.caption or ""

    # Check for X/Twitter link
    match = X_LINK_REGEX.search(text)

    if not match:
        return

    # User display name
    if user.username:
        display_name = f"@{user.username}"
    else:
        display_name = user.full_name

    # Save the original link
    detected_link = match.group(0)

    # Save the topic where violation happened
    original_topic_id = message.message_thread_id

    # =========================
    # 1. DELETE MESSAGE
    # =========================

    deleted = False

    try:
        await message.delete()
        deleted = True

        print(
            f"Deleted X/Twitter link from {display_name}"
        )

    except Exception as e:
        print(f"Delete error: {e}")

    # =========================
    # 2. MUTE USER
    # =========================

    until_date = (
        datetime.now(timezone.utc)
        + timedelta(minutes=MUTE_MINUTES)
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
            f"Muted {display_name} "
            f"for {MUTE_MINUTES} minutes"
        )

    except Exception as e:
        print(f"Mute error: {e}")

    # =========================
    # 3. REPORT MESSAGE
    # =========================

    if muted:
        action_text = (
            f"🔇 <b>Muted for {MUTE_MINUTES} minutes</b>"
        )
    else:
        action_text = (
            "⚠️ <b>Mute failed — admin action required</b>"
        )

    warning = (
        "🚨 <b>Engagement Link Guard</b>\n\n"
        f"👤 <b>User:</b> {display_name}\n"
        f"🔗 <b>Violation:</b> X/Twitter link\n"
        f"{action_text}\n\n"
        "🗑️ <b>Message:</b> Removed\n"
        "⚠️ <b>Reason:</b> X/Twitter links are not "
        "allowed in this group.\n\n"
        f"🔗 <b>Link:</b> {detected_link}\n\n"
        "Please follow the engagement rules."
    )

    # =========================
    # 4. SEND TO REPORT TOPIC
    # =========================

    try:
        await context.bot.send_message(
            chat_id=chat.id,
            text=warning,
            parse_mode="HTML",
            message_thread_id=REPORT_TOPIC_ID,
            disable_web_page_preview=True,
        )

        print(
            f"Report sent to Report topic "
            f"(topic ID {REPORT_TOPIC_ID})"
        )

    except Exception as e:
        print(f"Report message error: {e}")

        # If the report topic ID is wrong,
        # this will appear in GitHub Actions logs.
        print(
            "Check REPORT_TOPIC_ID. "
            f"Currently set to {REPORT_TOPIC_ID}"
        )


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Monitor text messages and captions
    app.add_handler(
        MessageHandler(
            filters.TEXT | filters.CAPTION,
            check_link,
        )
    )

    print("===================================")
    print("Engagement Link Guard is running...")
    print(f"Report topic ID: {REPORT_TOPIC_ID}")
    print(f"Mute duration: {MUTE_MINUTES} minutes")
    print("===================================")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
