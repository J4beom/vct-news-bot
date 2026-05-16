import discord, asyncio
from discord.ext import commands, tasks
from discord.utils import get
import requests
import random
import json
import os
# import emoji

from modules.news import crawling_news
from modules.botlogging import Logger
from modules.api import upcomming_match, match_result
from modules.match import posting_vct_result, generate_screenshot

# 토큰은 json를 통해 받아오기
with open('security.json') as f:
    data = json.load(f)

TOKEN = data['token']
SERVERID = data['serverId']
NEWSTHREADNAME = data['newsThreadName']
MATCHTHREADNAME = data['matchThreadName']
VCTCHANNELID = data['vctChannelId']
RESENT_NEWS = ''


# 로거 설정
Logger.create_logger()
bot_logger = Logger.load_logger()


# 인텐트
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.voice_states = True
intents.message_content = True

# game = discord.Game('VCT뉴스봇')
prefix = '/'
bot = commands.Bot(command_prefix=prefix, intents=intents)


@bot.event
async def on_ready():
    bot_logger.info(f"봇이 켜졌습니다. {bot.user}")
    await find_newsthread(bot)
    await find_matchthread(bot)
    await vct_match(bot)
    checking_news.start()
    checking_vct_result.start()
    await bot.tree.sync()

@tasks.loop(seconds=180)
async def checking_news():
    try:
        # 1. 대상 채널 가져오기 (채널 ID 필요) -> 채널 ID가 아니라 채널 명으로만으로도 구분하는 법이 있는지 확인할것.
        channel = bot.get_channel(NEWS_THREAD_ID)
        
        if channel:
            # 2. 랜덤 시간 대기 (예: 10초 ~ 60초 사이)
            wait_time = random.randint(10, 60)
            await asyncio.sleep(wait_time)

            bot_logger.info("새 뉴스가 있는지 찾아봅니다.")
            # 3. 작업 수행
            global RESENT_NEWS
            title, author, time, detail, flag, link, RESENT_NEWS = await crawling_news(RESENT_NEWS)
            if title == None:
                bot_logger.info("새 뉴스가 없습니다.")
            else:
                await channel.send(f"# {flag} {title}\n-# {author}\n-# {time}\n{detail}\n\n-# (원문) {link}\n-# 해당 컨텐츠는 Google Translator로 번역되었습니다.")

    except Exception as e:
        # 이 루프 자체가 죽지 않도록 하는 최종 방어선
        print(f"CRITICAL ERROR in checking_news: {e}")            

@checking_news.before_loop
async def before_random_task():
    await bot.wait_until_ready()

@tasks.loop(hours=1)
async def checking_vct_result():
    try:
        # 1. 대상 채널 가져오기 (채널 ID 필요) -> 채널 ID가 아니라 채널 명으로만으로도 구분하는 법이 있는지 확인할것.
        channel = bot.get_channel(VCT_THREAD_ID)
        
        if channel:
            bot_logger.info("포스팅하지 않은 경기 결과가 있는지 찾아봅니다.")

            data, index = await posting_vct_result()
            
            if data == None and index == None:
                bot_logger.info("포스팅하지 않은 경기 결과가 없습니다.")

            elif data == None and index == 0:
                bot_logger.info("새로 종료된 경기가 없습니다.")

            else:
                bot_logger.info("포스팅하지 않은 경기가 있습니다. 포스팅을 시작합니다.")
                for i in range(index):
                    embed=discord.Embed(title="VCT 경기 결과", url=f"https://{data[i]['match_url']}", description="자세한 스탯은 제목을 클릭하세요!", color=0xff4654)
                    embed.set_author(name="VCT뉴스봇", icon_url="https://storage.ensigame.com/logos/tournaments/396c565b32a94df24121a4256dbe8a71.png")
                    embed.set_thumbnail(url=f"https:{data[i]['event_icon_url']}")
                    embed.add_field(name=f"{data[i]['event_name']}", value=f"{'🏆' if data[i]['team_one_score'] > data[i]['team_two_score'] else '💀'} **{data[i]['team_one_name']} {data[i]['team_one_score']}** 🆚 **{data[i]['team_two_score']} {data[i]['team_two_name']}** {'🏆' if data[i]['team_one_score'] < data[i]['team_two_score'] else '💀'}", inline=False)
                    embed.set_footer(text=f"Game ended {data[i]['eta']} ago.")

                    try:
                        await channel.send(embed=embed)
                        image_path = await generate_screenshot("https://"+data[i]['match_url'])
                        await channel.send(file=discord.File(image_path, filename="match_result.png"))
                        os.remove(image_path)
                    except discord.HTTPException as e:
                        print(f"디스코드 전송 실패 (데이터 오류): {e}")
                        continue # 다음 경기로 넘어감

    except Exception as e:
        # 이 루프 자체가 죽지 않도록 하는 최종 방어선
        print(f"CRITICAL ERROR in checking_vct_result: {e}")

@checking_vct_result.before_loop
async def before_random_task():
    await bot.wait_until_ready()

# 뉴스 쓰레드가 있는지 찾음
async def find_newsthread(bot):
    bot_logger.info("VCT뉴스 쓰레드를 찾고있어요!")
    
    found_thread = None

    ctx = bot.get_guild(SERVERID)

    # 1. 서버 내 모든 텍스트 채널과 포럼 채널을 순회
    for channel in ctx.channels:
        # 채팅 채널(text) 또는 포럼 채널(forum)인 경우만 확인
        # if isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
        if isinstance(channel, (discord.ForumChannel)):
            
            # 활성화된 쓰레드에서 검색
            found_thread = discord.utils.get(channel.threads, name=NEWSTHREADNAME)
            
            # 활성 목록에 없으면 보관된 쓰레드에서 검색
            if not found_thread:
                async for archived_thread in channel.archived_threads():
                    if archived_thread.name == NEWSTHREADNAME:
                        found_thread = archived_thread
                        break
            
            # 찾았다면 반복문 탈출
            if found_thread:
                break

    # 2. 결과 처리
    if found_thread:
        bot_logger.info("VCT뉴스 쓰레드를 찾았습니다!")
        global NEWS_THREAD_ID
        NEWS_THREAD_ID = found_thread.id

    else:
        # 찾지 못했을 경우, 명령어를 입력한 채널에 새로 생성 (혹은 지정된 채널)
        bot_logger.warning("VCT뉴스 쓰레드를 찾는데 실패했습니다.")
        bot_logger.warning("VCT뉴스 쓰레드를 새로 생성합니다.")

        for channel in ctx.channels:
            if isinstance(channel, (discord.ForumChannel)):
                new_thread = await channel.create_thread(
                    name=NEWSTHREADNAME,
                    # type=discord.ChannelType.public_thread,
                    auto_archive_duration=1440,
                    content='VCT 관련 소식이 올라오는 VCT뉴스 쓰레드입니다.'
                )
                if new_thread:
                    bot_logger.info("VCT뉴스 쓰레드를 성공적으로 생성했습니다!")
                    news_thread = new_thread.thread if hasattr(new_thread, 'thread') else new_thread
                    NEWS_THREAD_ID = news_thread.id
                    break

# 경기 결과 쓰레드가 있는지 찾음
async def find_matchthread(bot):
    bot_logger.info("VCT경기결과 쓰레드를 찾고있어요!")
    
    found_thread = None

    ctx = bot.get_guild(SERVERID)

    # 1. 서버 내 모든 텍스트 채널과 포럼 채널을 순회
    for channel in ctx.channels:
        # 채팅 채널(text) 또는 포럼 채널(forum)인 경우만 확인
        # if isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
        if isinstance(channel, (discord.ForumChannel)):
            
            # 활성화된 쓰레드에서 검색
            found_thread = discord.utils.get(channel.threads, name=MATCHTHREADNAME)
            
            # 활성 목록에 없으면 보관된 쓰레드에서 검색
            if not found_thread:
                async for archived_thread in channel.archived_threads():
                    if archived_thread.name == MATCHTHREADNAME:
                        found_thread = archived_thread
                        break
            
            # 찾았다면 반복문 탈출
            if found_thread:
                break

    # 2. 결과 처리
    if found_thread:
        bot_logger.info("VCT경기결과 쓰레드를 찾았습니다!")
        global VCT_THREAD_ID
        VCT_THREAD_ID = found_thread.id

    else:
        # 찾지 못했을 경우, 명령어를 입력한 채널에 새로 생성 (혹은 지정된 채널)
        bot_logger.warning("VCT경기결과 쓰레드를 찾는데 실패했습니다.")
        bot_logger.warning("VCT경기결과 쓰레드를 새로 생성합니다.")

        for channel in ctx.channels:
            if isinstance(channel, (discord.ForumChannel)):
                new_thread = await channel.create_thread(
                    name=MATCHTHREADNAME,
                    # type=discord.ChannelType.public_thread,
                    auto_archive_duration=1440,
                    content='VCT경기결과가 올라오는 VCT경기결과 쓰레드입니다.'
                )
                if new_thread:
                    bot_logger.info("VCT경기결과 쓰레드를 성공적으로 생성했습니다!")
                    match_thread = new_thread.thread if hasattr(new_thread, 'thread') else new_thread
                    VCT_THREAD_ID = match_thread.id
                    break

# VCT뉴스봇 채널이 있는지 찾음
async def find_vctbotchannel(bot):
    bot_logger.info("VCT경기결과 쓰레드를 찾고있어요!")
    
    found_channel = None

    ctx = bot.get_guild(SERVERID)

    # 1. 서버 내 모든 텍스트 채널과 포럼 채널을 순회
    for channel in ctx.channels:
        # 채팅 채널(text) 또는 포럼 채널(forum)인 경우만 확인
        # if isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
        if isinstance(channel, (discord.TextChannel)):
            
            # 활성화된 쓰레드에서 검색
            found_thread = discord.utils.get(channel.threads, name=MATCHTHREADNAME)
            
            # 활성 목록에 없으면 보관된 쓰레드에서 검색
            if not found_thread:
                async for archived_thread in channel.archived_threads():
                    if archived_thread.name == MATCHTHREADNAME:
                        found_thread = archived_thread
                        break
            
            # 찾았다면 반복문 탈출
            if found_thread:
                break

    # 2. 결과 처리
    if found_thread:
        bot_logger.info("VCT경기결과 쓰레드를 찾았습니다!")
        global VCT_THREAD_ID
        VCT_THREAD_ID = found_thread.id

    else:
        # 찾지 못했을 경우, 명령어를 입력한 채널에 새로 생성 (혹은 지정된 채널)
        bot_logger.warning("VCT경기결과 쓰레드를 찾는데 실패했습니다.")
        bot_logger.warning("VCT경기결과 쓰레드를 새로 생성합니다.")

        for channel in ctx.channels:
            if isinstance(channel, (discord.ForumChannel)):
                new_thread = await channel.create_thread(
                    name=MATCHTHREADNAME,
                    # type=discord.ChannelType.public_thread,
                    auto_archive_duration=1440,
                    content='VCT경기결과가 올라오는 VCT경기결과 쓰레드입니다.'
                )
                if new_thread:
                    bot_logger.info("VCT경기결과 쓰레드를 성공적으로 생성했습니다!")
                    match_thread = new_thread.thread if hasattr(new_thread, 'thread') else new_thread
                    VCT_THREAD_ID = match_thread.id
                    break


@bot.command()
async def vct_match(bot):
    channel = bot.get_channel(VCTCHANNELID)

    upcomming_button = discord.ui.Button(style=discord.ButtonStyle.success, label="경기 예정")
    result_button = discord.ui.Button(style=discord.ButtonStyle.danger, label="경기 결과")

    view = discord.ui.View(timeout=None)
    embed = discord.Embed(title = f"{bot.user.name}입니다!", description = f"VCT 경기에 대해 궁금한게 있으신가요?", colour = discord.Colour.orange())
    
    view.add_item(upcomming_button)
    view.add_item(result_button)
    
    if channel:
        await channel.send(embed = embed, view=view)

    async def upcomming_button_callback(interaction: discord.Interaction):
        upcomming = upcomming_match()

        embed=discord.Embed(title="VCT 경기 예정", url="https://www.vlr.gg/matches", description="다음 VCT 경기는 어느 팀일까요?", color=0xff4654)
        embed.set_author(name="VCT뉴스봇", icon_url="https://storage.ensigame.com/logos/tournaments/396c565b32a94df24121a4256dbe8a71.png")
        embed.set_thumbnail(url=f"https:{upcomming['matches'][0]['event_icon_url']}")
        for i, data in enumerate(upcomming['matches']):
            embed.add_field(name=f"{'🔴LIVE ' if data['eta'] == '' else ''}{data['event_name']} {'/ ' if data['eta'] != '' else ''}{data['match_time'] if data['eta'] != '' else ''}{' 시작' if data['eta'] != '' else ''}", value=f"**{data['team_one_name']}** 🆚 **{data['team_two_name']}**", inline=False)

        # await channel.send(embed=embed, ephemeral=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def result_button_callback(interaction: discord.Interaction):
        result = match_result()

        embed=discord.Embed(title="VCT 경기 결과", url="https://www.vlr.gg/matches/results", description="최근 VCT 경기 결과는?", color=0xff4654)
        embed.set_author(name="VCT뉴스봇", icon_url="https://storage.ensigame.com/logos/tournaments/396c565b32a94df24121a4256dbe8a71.png")
        embed.set_thumbnail(url=f"https:{result['results'][0]['event_icon_url']}")

        for i, data in enumerate(result['results']):
            embed.add_field(name=f"{data['event_name']}", value=f"{'🏆' if data['team_one_score'] > data['team_two_score'] else '💀'} **{data['team_one_name']} {data['team_one_score']}** 🆚 **{data['team_two_score']} {data['team_two_name']}** {'🏆' if data['team_one_score'] < data['team_two_score'] else '💀'}", inline=False)

        # await channel.send(embed=embed, ephemeral=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    upcomming_button.callback = upcomming_button_callback
    result_button.callback = result_button_callback

def run_bot():
    bot_logger.info("봇 시작 중...")
    # 실행
    bot.run(TOKEN)