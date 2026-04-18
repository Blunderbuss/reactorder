import os
import discord
from discord.ext import commands

# Intents: make sure these are also enabled in the Discord Developer Portal
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)

TRACKED_GUILD_ID = 817953943002808331
TRACKED_CHANNEL_IDS = {
    1278192390959661067,
    818318181181030410,
}
TARGET_EMOJI = "✅"  # green & white check mark

# message_id -> ordered list of user_ids who reacted with TARGET_EMOJI
reaction_orders: dict[int, list[int]] = {}


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")


@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    # Only care about your guild and the two channels
    if payload.guild_id != TRACKED_GUILD_ID:
        return
    if payload.channel_id not in TRACKED_CHANNEL_IDS:
        return

    # Only track the specific emoji
    if str(payload.emoji) != TARGET_EMOJI:
        return

    user_id = payload.user_id

    # Ignore the bot itself
    if bot.user and user_id == bot.user.id:
        return

    # Get or create the list for this message
    msg_id = payload.message_id
    user_list = reaction_orders.setdefault(msg_id, [])

    # Append once per user to preserve unique order
    if user_id not in user_list:
        user_list.append(user_id)


@bot.command(name="list_reactors")
async def list_reactors(ctx: commands.Context, message_id: int):
    """
    Show the ordered list of users who reacted with ✅ on the given message ID
    in the tracked channels.
    """
    # Only allow use in the tracked guild (safety check)
    if ctx.guild is None or ctx.guild.id != TRACKED_GUILD_ID:
        await ctx.send("This command is only available in the target server.")
        return

    user_list = reaction_orders.get(message_id)
    if not user_list:
        await ctx.send(
            "No tracked ✅ reactions for that message. "
            "They may have happened before the bot started, "
            "while it was offline, or in a different channel."
        )
        return

    guild = ctx.guild

    lines = []
    for index, uid in enumerate(user_list, start=1):
        member = guild.get_member(uid)
        if member is not None:
            display_name = member.display_name
        else:
            # Fallback to global user object if not in cache
            try:
                user = await bot.fetch_user(uid)
                display_name = f"{user.name}#{user.discriminator}"
            except discord.NotFound:
                display_name = f"Unknown User ({uid})"
        lines.append(f"{index}. {display_name}")

    output = "\n".join(lines)
    await ctx.send(
        f"Users who reacted with {TARGET_EMOJI} on message `{message_id}` "
        "in reaction order:\n```text\n" + output + "\n```"
    )


def main():
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError(
            "DISCORD_TOKEN environment variable is not set. "
            "Configure it in Render's dashboard."
        )
    bot.run(token)


if __name__ == "__main__":
    main()