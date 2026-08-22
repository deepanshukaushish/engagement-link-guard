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

await context.bot.send_message(
    chat_id=chat.id,
    text=(
        f"⚠️ Invalid X link\n\n"
        f"{user.first_name} has been muted for {MUTE_MINUTES} minutes.\n\n"
        f"❌ Only direct X post links are allowed.\n"
        f"✅ Example:\n"
        f"https://x.com/username/status/123456"
    )
)
