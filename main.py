import discord
from discord.ext import commands
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
from discord import Embed
from discord.ext.commands import CommandNotFound

load_dotenv()

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

PENDING_COMMANDS_FILE = 'pending_commands.txt'

@bot.event
async def on_command_error(ctx, error):
    # Abaikan error jika command tidak ditemukan
    if isinstance(error, CommandNotFound):
        return
    
    # Tetap munculkan error lain yang mungkin penting di terminal
    raise error

async def disconnect_user(member, channel, disconnect_time):
    delay = (disconnect_time - datetime.now()).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
    
    if member.voice and member.voice.channel:
        await member.move_to(None)
    
    with open(PENDING_COMMANDS_FILE, 'r+') as f:
        lines = f.readlines()
        f.seek(0)
        f.truncate()
        for line in lines:
            if not line.startswith(f'{member.id} {channel.id} {disconnect_time.isoformat()}'):
                f.write(line)

@bot.event
async def on_ready():
    print(f'{bot.user.name} is online.')

    if os.path.exists(PENDING_COMMANDS_FILE):
        with open(PENDING_COMMANDS_FILE, 'r') as f:
            lines = f.readlines()
        for line in lines:
            if not line.strip():
                continue

            user_id, channel_id, disconnect_time_str = line.strip().split()
            user_id = int(user_id)
            channel_id = int(channel_id)
            disconnect_time = datetime.fromisoformat(disconnect_time_str)
            guild = bot.guilds[0]  
            member = guild.get_member(user_id)
            channel = bot.get_channel(channel_id)
            
            if datetime.now() >= disconnect_time:
                if member and member.voice and member.voice.channel:
                    await member.move_to(None)
                
                with open(PENDING_COMMANDS_FILE, 'r+') as f:
                    file_lines = f.readlines()
                    f.seek(0)
                    f.truncate()
                    for file_line in file_lines:
                        if not file_line.startswith(f'{user_id} {channel_id} {disconnect_time.isoformat()}'):
                            f.write(file_line)
            else:
                asyncio.create_task(disconnect_user(member, channel, disconnect_time))

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    if message.content.startswith('!disconnect') or message.content.startswith('!d'):
        parts = message.content.split()
        if len(parts) < 3:
            await message.channel.send('Invalid command format. Use `!disconnect <user/all> <time>` (example: `!disconnect @user 10m` or `!disconnect all 5m`).')
            return

        time_str = parts[-1]
        
        try:
            delay_value = int(time_str[:-1])
            if delay_value <= 0:
                await message.channel.send('Time must be greater than 0.')
                return

            unit = time_str[-1].lower()
            if unit == 's':
                delay = timedelta(seconds=delay_value)
            elif unit == 'm':
                delay = timedelta(minutes=delay_value)
            elif unit == 'h':
                if delay_value > 24:
                    await message.channel.send('The maximum queue time is 24 hours.')
                    return
                delay = timedelta(hours=delay_value)
            else:
                raise ValueError
        except ValueError:
            await message.channel.send('Invalid time format. Use a number followed by s, m, or h (example: 10m).')
            return

        disconnect_time = datetime.now() + delay
        target_members = []

        if parts[1].lower() == 'all':
            if message.author.voice and message.author.voice.channel:
                target_members = message.author.voice.channel.members
                if not target_members:
                    await message.channel.send('Voice channel is empty.')
                    return
            else:
                await message.channel.send('You must be in a voice channel to use the "all" command.')
                return
        elif message.mentions:
            target_members = message.mentions
        else:
            await message.channel.send('Tag the user you want to disconnect or use the "all" argument.')
            return
        
        existing_queued_users = []
        if os.path.exists(PENDING_COMMANDS_FILE):
            with open(PENDING_COMMANDS_FILE, 'r') as f:
                for line in f:
                    if line.strip():
                        existing_queued_users.append(int(line.split()[0]))

        final_targets = [m for m in target_members if m.id not in existing_queued_users]
        
        if not final_targets:
            await message.channel.send('Mentioned targets already have a disconnect schedule.')
            return

        with open(PENDING_COMMANDS_FILE, 'a') as f:
            for member in final_targets:
                f.write(f'{member.id} {message.channel.id} {disconnect_time.isoformat()}\n')
                asyncio.create_task(disconnect_user(member, message.channel, disconnect_time))

        if parts[1].lower() == 'all':
            mentions_str = ", ".join([m.mention for m in message.author.voice.channel.members])
            await message.channel.send(f'Disconnect schedule initiated for {mentions_str} in channel {message.author.voice.channel.mention}. Action in {time_str}...')
            
        else:
            mentions_str = ", ".join([m.mention for m in final_targets])
            await message.channel.send(f'{mentions_str} will be disconnected in {time_str}.')

    if message.content.startswith('!cancel') or message.content.startswith('!c'):
        parts = message.content.split()
        
        target_members = []
        if len(parts) > 1 and parts[1].lower() == 'all':
             if message.author.voice and message.author.voice.channel:
                target_members = message.author.voice.channel.members
             else:
                await message.channel.send('You must be in a voice channel to cancel "all".')
                return
        elif message.mentions:
            target_members = message.mentions
        else:
            await message.channel.send('Tag the user you want to cancel or use "all".')
            return

        target_ids = [m.id for m in target_members]

        with open(PENDING_COMMANDS_FILE, 'r+') as f:
            lines = f.readlines()
            f.seek(0)
            f.truncate()
            removed_count = 0
            for line in lines:
                if not line.strip(): continue
                user_id, channel_id, _ = line.strip().split()
                if int(user_id) in target_ids and int(channel_id) == message.channel.id:
                    removed_count += 1
                else:
                    f.write(line)
            
            if removed_count > 0:
                await message.channel.send(f'Successfully cancelled {removed_count} disconnect schedules.')
            else:
                await message.channel.send('No disconnect schedules found for the specified targets.')

    if message.content.startswith('!queue') or message.content.startswith('!q'):
        try:
            with open(PENDING_COMMANDS_FILE, 'r') as f:
                lines = f.readlines()
            if len(lines) == 0:
                await message.channel.send('The queue is empty.')
            else:
                queue_list = [f'{get_member_name(line)} will be disconnected at \n{get_disconnect_time(line)} or after {get_time_remaining(line)}' for line in lines]
                embed = Embed(title='Queue Overview', description='\n'.join([f'{i+1}. {item}' for i, item in enumerate(queue_list)]))
                await message.channel.send(embed=embed)
        except FileNotFoundError:
            await message.channel.send('The queue is empty.')
        except Exception as e:
            print(e)

    if message.content.startswith('!ping'):
        latency = round(bot.latency * 1000)
        await message.channel.send(f'🏓 Pong! Bot latency is {latency}ms.')
    
    await bot.process_commands(message)

def get_member_name(line):
    user_id = int(line.split()[0])
    guild = bot.guilds[0]
    member = guild.get_member(user_id)
    return member.name if member else "Unknown User"

def get_disconnect_time(line):
    disconnect_time_str = line.split()[2]
    disconnect_time = datetime.fromisoformat(disconnect_time_str)
    timestamp = int(disconnect_time.timestamp())
    return f'<t:{timestamp}:T>'

def get_time_remaining(line):
    disconnect_time_str = line.split()[2]
    disconnect_time = datetime.fromisoformat(disconnect_time_str)
    remaining_time = disconnect_time - datetime.now()
    
    days, seconds = remaining_time.days, remaining_time.seconds
    years, days = divmod(days, 365)
    months, days = divmod(days, 30)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    time_str = ""
    if years > 0: time_str += f"```{years} Years``` "
    if months > 0: time_str += f"```{months} Months``` "
    if days > 0: time_str += f"```{days} Days``` "
    if hours > 0: time_str += f"```{hours} Hours``` "
    if minutes > 0: time_str += f"```{minutes} Minutes``` "
    if seconds > 0: time_str += f"```{seconds} Seconds``` "
    
    return time_str.strip()

bot.run(os.getenv("TOKEN"))