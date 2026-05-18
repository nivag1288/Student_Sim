"""
commands.py — Slash command definitions for Student Sim.

Contains the SimCommands Cog with /startsim and /stopsim.

Each slash command delegates to a _handle_* method so unit tests can
call the business logic directly without unwrapping app_commands decorators.

How deferred responses work:
  interaction.response.defer() tells Discord "I'm working on it" (shows a
  loading state). The actual reply comes later via interaction.followup.send().
  This is required for /startsim because starting the simulation is async work
  that takes longer than Discord's 3-second interaction timeout.

Loaded by main.py via bot.load_extension("commands"), which calls setup().
"""

import asyncio
import random

import discord
from discord import app_commands
from discord.ext import commands

from simulation import create_simulation, is_running, run_simulation, stop_simulation
from students import STUDENTS
from topics import TOPICS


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
        """Core logic for /startsim — defers, creates simulation, fires the loop as a task.

        Rejects with an ephemeral message if a simulation is already running in
        this channel, so two sims can never overlap in the same channel.
        """
        turn_count = turns.value if turns else 5

        if is_running(interaction.channel.id):
            await interaction.response.send_message(
                "⚠️ A simulation is already running in this channel. "
                "Use `/stopsim` to stop it first.",
                ephemeral=True,
            )
            return

        await interaction.response.defer()

        topic = random.choice(TOPICS)
        simulation = create_simulation(interaction.channel.id, topic, turn_count)

        await interaction.followup.send(
            f"🎓 **Student sim started** | Topic: *{topic}* | {turn_count} turns"
        )
        asyncio.create_task(run_simulation(interaction.channel, simulation, STUDENTS))

    # ------------------------------------------------------------------ #
    # /stopsim                                                             #
    # ------------------------------------------------------------------ #

    @app_commands.command(name="stopsim", description="Stop the running simulation in this channel")
    async def stopsim(self, interaction: discord.Interaction) -> None:
        await self._handle_stopsim(interaction)

    async def _handle_stopsim(self, interaction: discord.Interaction) -> None:
        """Core logic for /stopsim — sets the stop flag on any active simulation."""
        stopped = stop_simulation(interaction.channel.id)
        if stopped:
            await interaction.response.send_message("🛑 Simulation stopped.")
        else:
            await interaction.response.send_message(
                "No simulation is currently running in this channel."
            )


async def setup(bot: commands.Bot) -> None:
    """Extension entry point called by bot.load_extension('commands')."""
    await bot.add_cog(SimCommands(bot))
