import os
import discord 
import logging
import aiohttp
import feedparser
from discord.ext import commands
from dotenv import load_dotenv
from email.utils import parsedate_to_datetime

RELEASES_CHANNEL_ID = 1579758392795340832

load_dotenv()
token = os.getenv('DISCORD_TOKEN')

# Logging
handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')

# Specify intent here and on dev dash
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='$', intents=intents)

@bot.event
async def on_ready():
    print(f"\n {bot.user.name} is now online. ")

async def fetch_feed(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            print(resp.status)
            if resp.status != 200:
                return None
            d = feedparser.parse(await resp.text())
            if not d.entries:
                return None
            return d



@bot.command()
async def rss(ctx, url):
    if not url.startswith("https://feeds.soundcloud.com/"):
        await ctx.send("[!] Error reading that URL. Maybe a typo?")
        return None
    
    feed = await fetch_feed(url)
    if feed is None:
        await ctx.send("[!] Error reading that URL. (Example: $latest https://feeds.soundcloud.com/users/soundcloud:users:1234567890/sounds.rss)")
        return None
    
    date = parsedate_to_datetime(feed.entries[0].published)
    nice_date = discord.utils.format_dt(date, "D")
    releases = bot.get_channel(RELEASES_CHANNEL_ID)
    if releases is None:
        print("Error. Channel id is wrong.")
        return None
    await releases.send(f"{ctx.author.mention} Posted: {feed.entries[0].title}\n{feed.entries[0].link}\n{nice_date}")
    await ctx.send("Connected!")

# *ping
@bot.command()
async def ping(ctx):
    await ctx.send(f"Pong {ctx.author.mention}")

@bot.command()
async def whoami(ctx):
    await ctx.send(f"You are {ctx.author.mention} you joined the server {ctx.author.joined_at}")

bot.run(token, log_handler=handler, log_level=logging.DEBUG)
