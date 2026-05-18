"""
main.py — Entry point for the Student Sim Discord bot.

Bot setup sequence:
  1. Creates a commands.Bot with message_content and default intents.
  2. Loads the SimCommands cog from commands.py via load_extension.
  3. on_ready syncs slash commands to Discord and logs confirmation.
  4. Runs the event loop with the token from config.

Run with:
    python main.py
"""

import asyncio
import discord
from discord.ext import commands as discord_commands

import config


intents = discord.Intents.default()
# message_content intent is required to read message text for conversation context
intents.message_content = True

bot = discord_commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready() -> None:
    """Sync slash commands to Discord after connecting."""
    synced = await bot.tree.sync()
    print(f"Logged in as {bot.user} | Synced {len(synced)} slash command(s)")


async def main() -> None:
    """Load extensions and start the bot."""
    async with bot:
        await bot.load_extension("commands")
        await bot.start(config.DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
