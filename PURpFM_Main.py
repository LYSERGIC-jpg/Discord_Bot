import os
import discord 
import logging
import aiohttp
import feedparser
import json
from pathlib import Path
from discord.ext import tasks, commands
from dotenv import load_dotenv
from email.utils import parsedate_to_datetime


# Release channel on THA POSSE
RELEASES_CHANNEL_ID = 1579758392795340832

#rss.json read and write code
RSS_FILE = Path(__file__).with_name("rss.json")

# Loading, reading, and writing of the JSON File
def load_artists():
    if not RSS_FILE.exists() or RSS_FILE.stat().st_size == 0:
        return []
    with RSS_FILE.open(encoding="utf-8") as f:
        return json.load(f)
def save_artists(artists):
    RSS_FILE.write_text(json.dumps(artists, indent=2), encoding="utf-8")

# get bot token
load_dotenv()
token = os.getenv('DISCORD_TOKEN')

# Logging
handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')

# Specify intent here and on dev dash
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

# $command
bot = commands.Bot(command_prefix='$', intents=intents)

# bot online dev notice
@bot.event
async def on_ready():
    print(f"\n {bot.user.name} is now online. ")

async def fetch_feed(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return None
            d = feedparser.parse(await resp.text())
            if not d.entries:
                return None
            return d


# rss command: Lets a user add their RSS feed(s) to the bot
@bot.command()
async def rss(ctx, url):

    if not url.startswith("https://feeds.soundcloud.com/"):
        await ctx.send("[!] Error reading that URL. Maybe a typo?")
        return None 

    artists = load_artists()

    feed = await fetch_feed(url)
    if feed is None:
        await ctx.send("[!] Error reading that URL. (Example: $rss https://feeds.soundcloud.com/users/soundcloud:users:1234567890/sounds.rss)")
        return None
    
    date = parsedate_to_datetime(feed.entries[0].published)
    nice_date = discord.utils.format_dt(date, "D")
    releases = bot.get_channel(RELEASES_CHANNEL_ID)

    if releases is None:
        print("Error. Channel id is wrong.")
        return None

    entry = {
        "name": ctx.author.display_name,
        "discord_id": ctx.author.id,
        "rss_url": url,
        "last_seen_trackID": feed.entries[0].id,
    }

    for i, artist in enumerate(artists):
        if artist.get("discord_id") == ctx.author.id:
            if artist.get("rss_url") == url:
                await ctx.send("You are already connected.")
                return None
            artists[i] = entry
            break
    else:
        artists.append(entry)
    

    save_artists(artists)   

    await releases.send(f"{ctx.author.mention} Posted: {feed.entries[0].title}\n{feed.entries[0].link}\n{nice_date}")
    await ctx.send(f"Connected {ctx.author.mention} - your feed is saved.")


@bot.event
async def setup_hook():
    feed_watch.start()


@tasks.loop(minutes=10)
async def feed_watch():
    releases = bot.get_channel(RELEASES_CHANNEL_ID)
    if releases is None:
        print("Error. Channel ID is incorrect")
        return
    artists = load_artists()

    for artist in artists:
        feed = await fetch_feed(artist["rss_url"])
        if feed is None:
            continue

        newest = feed.entries[0]
        if artist.get("last_seen_trackID") == newest.id:
            continue

    
        date = parsedate_to_datetime(newest.published)
        nice_date = discord.utils.format_dt(date, "D")
        await releases.send(f"<@{artist['discord_id']}> Posted: {newest.title}\n{newest.link}\n{nice_date}")
        artist['last_seen_trackID'] = newest.id
    
    save_artists(artists)


@feed_watch.before_loop
async def before_watch():
    print("\n Waiting... ")
    await bot.wait_until_ready()


# unrss command: deletes a users RSS feed
@bot.command()
async def unrss(ctx):
    artists = load_artists()
    for i, artist in enumerate(artists):
        if artist.get("discord_id") == ctx.author.id:
            del artists[i]
            save_artists(artists)
            await ctx.send("Your feed is deleted.")
            break
    else:
        await ctx.send("You don't have a feed connected. Use $rss <link> ")


bot.run(token, log_handler=handler, log_level=logging.DEBUG)