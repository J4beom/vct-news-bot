import requests
import asyncio
from bs4 import BeautifulSoup
from modules.translate import translate

# Crawling Meta Info
VLRGG_URL = 'https://www.vlr.gg'
HEADER = {'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36'}

# 뉴스를 크롤링 하는 함수
# 뉴스의 제목, 작성자, 작성일자, 내용, 국기, 뉴스링크를 반환해준다
# 반복 상황시에는 최근 뉴스의 제목을 받아와서 비교함.
async def crawling_news(recent) -> list[str, str, str, str, str, str]:
    # 번역할 텍스트(= 크롤링으로 추출한 텍스트)
    result_detail = ''
    result_title = ''
    result_author = ''
    result_time = ''
    result_link = ''
    newsFlag = ''
    
    # 1. vlr.gg의 웹크롤링 진행
    data = requests.get(VLRGG_URL, headers=HEADER)
    crawling_result = BeautifulSoup(data.text, 'html.parser')

    # 2. 크롤링된 정보 중 뉴스페이지 부분을 가져온다.
    vlr_news = crawling_result.select_one('#wrapper > div.col-container > div.col.mod-2 > div.js-home-news') # 뉴스페이지 부분
    # newsTitles = vlr_news.select('.wf-module-item.news-item > div.news-item-title.text-of:not(.wf-spoiler-alt)') # 뉴스 제목을 전부 뽑아온다

    # 3. 제일 최근 뉴스가 나온 날짜를 본다.
    newsCount = vlr_news.select('.wf-label > span.wf-tag') # 뉴스의 날짜를 확인한다.

    # 처음 실행하거나 뉴스 제목이 이전과 다르다면 진행한다.
    if recent == '' or recent != vlr_news.select('div.news-item-title.text-of')[00].get_text(separator='\n', strip=True):
        result_recent = vlr_news.select('div.news-item-title.text-of')[00].get_text(separator='\n', strip=True)
        
        # 4. 만약 오늘이면 뉴스의 a태그의 href를 가져온다 / 어느 국가관련 뉴스인지 국기 정보를 가져온다. i.class에 들어있음.
        # -> 당일 뉴스만 가져옴
        for date in newsCount:
            if date.get_text(strip=True) == 'Today':
                newsLink = vlr_news.select_one('div:nth-child(2) > a').attrs['href']
                #wrapper > div.col-container > div.col.mod-2 > div.js-home-news > div:nth-child(2) > a.wf-module-item.news-item.mod-first
                newsCountry = vlr_news.select_one('a > div.news-item-flag > i').attrs['class']
                newsFlag = newsCountry[-1][-2:]

                result_link = VLRGG_URL + newsLink

                # 해당 href를 url에 추가해 새로 웹크롤링을 진행한다.
                # 뉴스기사의 제목, 작성자, 작성시간, 내용을 전부 가져온다.
                data = requests.get(result_link, headers=HEADER)
                newsPage = BeautifulSoup(data.text, 'html.parser')
                newsPageHeader = newsPage.select_one('#wrapper > div.col-container > div.col.mod-3 > div.wf-card.mod-article > div.article-header')

                # 제목
                newsPageTitle = newsPageHeader.select_one('h1')
                result_title = newsPageTitle.get_text(separator='\n', strip=True)

                # 작성자 -> 몇몇 기사들은 카테고리로 잡히기 때문에 확실하게 클래스 명을 적어주었음
                newsPageAuthor = newsPageHeader.select_one('div > div > a.article-meta-author')
                result_author = newsPageAuthor.get_text(separator='\n', strip=True)
                
                # 작성시간
                newsPageTime = newsPageHeader.select_one('div > div > div > span')
                result_time = newsPageTime.attrs['title']

                # 내용 원문
                newsPageDetail = newsPage.select_one('.article-body')

                # 추출한 내용이 더럽게 뽑혀서 클리닝을 진행한다. 
                # ㄱ. 텍스트 추출을 방해하는 '카드 정보' 전체를 삭제
                for card in newsPageDetail.select('.wf-hover-card, style, script'):
                    card.decompose()

                # ㄴ. p태그와 ul태그를 가진 친구들을 블록별로 나눈다.
                blocks = newsPageDetail.find_all(['p', 'ul'], recursive=False)
                # 각 블록 내부의 텍스트를 정리
                # <ul> 블록인 경우: 각 <li> 항목을 한 줄씩 출력
                # <p> 블록인 경우: 문단 텍스트를 한 덩어리로 출력
                for block in blocks:
                    if block.name == 'ul':
                        items = block.find_all('li')
                        for item in items:
                            # 항목 내 지저분한 공백 정리
                            clean_item = ' '.join(item.get_text().split())
                            if clean_item:
                                result_detail = result_detail + clean_item + '\n'
                    else:
                        # 항목 내 지저분한 공백 정리
                        clean_p = ' '.join(block.get_text().split())
                        if clean_p:
                            result_detail = result_detail + clean_p + '\n\n'

        # 뉴스 제목과 내용을 번역
        result_title = await translate(result_title)

        # detail이 너무 길면 3000자 정도로 제한 (여유 있게)
        if len(result_detail) > 3000:
            result_detail = result_detail[:3000]
            result_detail = await translate(result_detail)
            result_detail = result_detail + '\n... (이하 생략)'
            
        else:
            result_detail = await translate(result_detail)

        # return 제목, 작성자, 작성일자, 내용, 국기, 뉴스링크
        return result_title, result_author, result_time, result_detail, ':flag_'+str(newsFlag)+':', result_link, result_recent
    
    # 뉴스 제목이 이전과 같다면 None을 반환한다.
    else:
        return None, None, None, None, None, None, recent

# asyncio.run(crawling_news(''))