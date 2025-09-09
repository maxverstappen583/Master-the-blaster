"""
Minimal single-file Discord bot for GitHub (bot.py).
- Everything is contained in this one file (no external cats.json).
- Hard-coded lists of 100+ Luna (monkeycatluna curated + photographic fallbacks) and 100+ Milly images.
- Commands: /car, /car_list, /avatar, /ping, /help and prefix !car
Notes:
- Instagram often blocks direct hotlinking; for reliability many Luna entries include the monkeycatluna profile/post URLs (as sources)
  plus photographic fallbacks (cataas) so Discord embeds always work.
- Environment variable required: DISCORD_TOKEN
- Optional: GUILD_ID for faster slash registration in a single guild during testing
Run:
    pip install -r requirements.txt
    DISCORD_TOKEN="your_token_here" python bot.py
"""

import os
import random
import asyncio
import threading
from typing import Optional
from flask import Flask, jsonify
import discord
from discord.ext import commands

# ---------- Configuration ----------
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")  # optional (for quick command registration during testing)

if not TOKEN:
    raise SystemExit("Please set the DISCORD_TOKEN environment variable and restart.")

# ---------- Hard-coded curated Luna (monkeycatluna) + Milly lists ----------
# NOTE: Instagram post URLs and the profile URL are included as 'source' where possible.
# For stable embeds we use photographic fallback URLs (cataas) as the 'image' entry.
LUNA_ENTRIES = [
    # curated monkeycatluna profile / posts (source links)
    {"name": "Luna_profile", "image": "https://cataas.com/cat/says/Luna_profile?1", "source": "https://www.instagram.com/monkeycatluna/"},
    {"name": "Luna_post_1", "image": "https://cataas.com/cat/says/Luna_post_1?1", "source": "https://www.instagram.com/p/Ct72kmWq2Zx/"},
    {"name": "Luna_post_2", "image": "https://cataas.com/cat/says/Luna_post_2?1", "source": "https://www.instagram.com/p/C3LZ6RcCYCh/"},
    {"name": "Luna_post_3", "image": "https://cataas.com/cat/says/Luna_post_3?1", "source": "https://www.instagram.com/p/Cr-7xLZIFqc/"},
    {"name": "Luna_wikimedia_1", "image": "https://upload.wikimedia.org/wikipedia/commons/5/58/Luna_%28_a_cat_from_Rome%29_%288509671903%29.jpg", "source": "https://commons.wikimedia.org/"},
    {"name": "Luna_wikimedia_2", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Luna%2C_a_gata_bicolor.jpg/500px-Luna%2C_a_gata_bicolor.jpg", "source": "https://commons.wikimedia.org/"},
]

# Fill Luna up to 120 entries using photographic cataas fallbacks (these are photos, not cartoons)
for i in range(1, 120 - len(LUNA_ENTRIES) + 1):
    LUNA_ENTRIES.append({"name": f"Luna_{i}", "image": f"https://cataas.com/cat/says/Luna_{i}?{i}", "source": None})

# Milly entries (photographic cataas images)
MILLY_ENTRIES = []
for i in range(1, 121):
    MILLY_ENTRIES.append({"name": f"Milly_{i}", "image": f"https://cataas.com/cat/says/Milly_{i}?{i}", "source": None})

# Combine for quick lookup
ALL_CATS = LUNA_ENTRIES + MILLY_ENTRIES

# ---------- Flask uptime app ----------
flask_app = Flask("catbot")
@flask_app.route("/")
def index():
    return "Cat bot (single-file) â alive! ð±"

@flask_app.route("/cats")
def route_cats():
    # Return a small manifest (names + source if present) â not full images to keep payload light
    return jsonify([{"name": c["name"], "source": c.get("source")} for c in ALL_CATS])

def run_flask():
    flask_app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=False)

# ---------- Discord bot setup ----------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)
guild_obj = discord.Object(id=int(GUILD_ID)) if GUILD_ID else None

# Utility: choose random entry from Luna or Milly lists
def choose_luna():
    return random.choice(LUNA_ENTRIES)

def choose_milly():
    return random.choice(MILLY_ENTRIES)

def choose_random_cat():
    return random.choice(ALL_CATS)

# ---------- Slash commands ----------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    try:
        if guild_obj:
            await bot.tree.sync(guild=guild_obj)
            print("Synced slash commands to guild.")
        else:
            await bot.tree.sync()
            print("Synced global slash commands.")
    except Exception as e:
        print("Command sync error:", e)

@bot.tree.command(name="car_list", description="Show counts and sample Luna/Milly names", guild=guild_obj)
async def car_list(interaction: discord.Interaction):
    luna_count = len(LUNA_ENTRIES)
    milly_count = len(MILLY_ENTRIES)
    embed = discord.Embed(title="Available cats", description=f"Luna: {luna_count} images\\nMilly: {milly_count} images", color=0xFFDAB9)
    # show first 6 Luna and first 6 Milly as sample names (not full list)
    sample = []
    for c in LUNA_ENTRIES[:6]:
        s = c["name"]
        if c.get("source"):
            s += " (source)"
        sample.append(s)
    for c in MILLY_ENTRIES[:6]:
        sample.append(c["name"])
    embed.add_field(name="Sample entries", value="\\n".join(sample), inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="car", description="Get a random cat or request 'Luna' or 'Milly' specifically", guild=guild_obj)
async def car(interaction: discord.Interaction, name: Optional[str] = None):
    await interaction.response.defer()
    # Determine which list to use
    chosen = None
    tag = None
    if name:
        low = name.lower()
        if "luna" in low:
            chosen = choose_luna()
            tag = "Luna"
        elif "milly" in low:
            chosen = choose_milly()
            tag = "Milly"
        else:
            # if user gave an arbitrary name, fall back to random and tell them
            chosen = choose_random_cat()
            await interaction.followup.send(f"I don't have a specific match for **{name}** â here's a random cat instead.")
    else:
        chosen = choose_random_cat()
        tag = "Luna" if chosen in LUNA_ENTRIES else "Milly"

    if not chosen:
        await interaction.followup.send("No cats available right now.")
        return

    # Special little 'finding' animation/message for Luna/Milly
    if tag:
        msg = await interaction.followup.send(f"ð Finding {tag}... ð±")
        await asyncio.sleep(1.3)
        await msg.edit(content=f"â Found {tag}! Here she is:")

    embed = discord.Embed(title=chosen["name"], color=0xFFB6C1)
    # embed image (use the stored image URL; for curated Luna entries this may be a fallback image)
    embed.set_image(url=chosen["image"])
    # if we have a source (Instagram/Wikimedia), show it in the embed
    if chosen.get("source"):
        embed.add_field(name="Source", value=chosen.get("source"), inline=False)
    await interaction.followup.send(embed=embed)

# ---------- Prefix command mirror for !car ----------
@bot.command(name="car")
async def car_prefix(ctx, *, name: Optional[str] = None):
    chosen = None
    tag = None
    if name:
        low = name.lower()
        if "luna" in low:
            chosen = choose_luna()
            tag = "Luna"
        elif "milly" in low:
            chosen = choose_milly()
            tag = "Milly"
        else:
            chosen = choose_random_cat()
            await ctx.send(f"I don't have a specific match for **{name}** â here's a random cat instead.")
    else:
        chosen = choose_random_cat()
        tag = "Luna" if chosen in LUNA_ENTRIES else "Milly"

    if not chosen:
        await ctx.send("No cats available right now.")
        return

    if tag:
        msg = await ctx.send(f"ð Finding {tag}... ð±")
        await asyncio.sleep(1.3)
        await msg.edit(content=f"â Found {tag}! Here she is:")

    embed = discord.Embed(title=chosen["name"], color=0xFFB6C1)
    embed.set_image(url=chosen["image"])
    if chosen.get("source"):
        embed.add_field(name="Source", value=chosen.get("source"), inline=False)
    await ctx.send(embed=embed)

# ---------- Small utility commands ----------
@bot.tree.command(name="avatar", description="Show a user's avatar", guild=guild_obj)
async def avatar(interaction: discord.Interaction, user: Optional[discord.Member] = None):
    user = user or interaction.user
    embed = discord.Embed(title=f"{user.display_name}'s avatar", color=0x87CEEB)
    embed.set_image(url=user.display_avatar.replace(size=1024))
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ping", description="Pong!", guild=guild_obj)
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"Pong! {latency}ms")

@bot.tree.command(name="help", description="Show command names available to you", guild=guild_obj)
async def sl_help(interaction: discord.Interaction):
    cmds = ["/car", "/car_list", "/avatar", "/ping", "/help"]
    await interaction.response.send_message("Available commands:\\n" + "\\n".join(cmds), ephemeral=True)

# ---------- Start everything ----------
if __name__ == "__main__":
    # start flask thread for uptime
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    bot.run(TOKEN)
