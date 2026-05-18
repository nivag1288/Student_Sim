"""
commands.py — Slash command definitions for Student Sim.

Contains the SimCommands Cog with /startsim and /stopsim.

Each slash command delegates to a _handle_* method so unit tests can
call the business logic directly without unwrapping app_commands decorators.

Loaded by main.py via bot.load_extension("commands"), which calls setup().
"""

import discord
from discord import app_commands
from discord.ext import commands

from webhook_manager import get_or_create_webhook, post_as_student


class SimCommands(commands.Cog):
    """Cog containing /startsim and /stopsim slash commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------------ #
    # /startsim                                                            #
    # ------------------------------------------------------------------ #

    @app_commands.command(name="startsim", description="Start the student chat simulation")
    @app_commands.describe(turns="Number of conversation turns (default: 5)")
    @app_commands.choices(turns=[
        app_commands.Choice(name="3 turns", value=3),
        app_commands.Choice(name="5 turns", value=5),
        app_commands.Choice(name="8 turns", value=8),
        app_commands.Choice(name="12 turns", value=12),
    ])
    async def startsim(
        self,
        interaction: discord.Interaction,
        turns: app_commands.Choice[int] = None,
    ) -> None:
        await self._handle_startsim(interaction, turns)

    async def _handle_startsim(
        self,
        interaction: discord.Interaction,
        turns: "app_commands.Choice[int] | None" = None,
    ) -> None:
        """Core logic for /startsim — defers, posts a webhook test message, then follows up."""
        turn_count = turns.value if turns else 5
        await interaction.response.defer()
        webhook = await get_or_create_webhook(interaction.channel)
        await post_as_student(webhook, "Hey everyone! Ready to chat? 👋", "Alex 📚")
        await interaction.followup.send(
            f"🎓 Starting student sim ({turn_count} turns)... — Phase 2 placeholder"
        )

    # ------------------------------------------------------------------ #
    # /stopsim                                                             #
    # ------------------------------------------------------------------ #

    @app_commands.command(name="stopsim", description="Stop the running simulation in this channel")
    async def stopsim(self, interaction: discord.Interaction) -> None:
        await self._handle_stopsim(interaction)

    async def _handle_stopsim(self, interaction: discord.Interaction) -> None:
        """Core logic for /stopsim — calls interaction.response.send_message."""
        await interaction.response.send_message("🛑 Stopping simulation... — Phase 1 placeholder")


async def setup(bot: commands.Bot) -> None:
    """Extension entry point called by bot.load_extension('commands')."""
    await bot.add_cog(SimCommands(bot))
