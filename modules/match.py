# import html2image

# 1. 6시간마다 결과를 가져오고 캐싱
# 2. 그 결과들을 이미지로 출력(html2image)
# 3. 쓰레드에 글 씀
# 4. 6시간 후에 결과를 가져왔을 때 캐싱 데이터와 비교를 진행한다
# 5. 다른 데이터가 있다면 그 결과들을 이미지로 출력(html2image)
# 6. 그 후 이 데이터들을 새로 캐싱 메모리에 저장.

import os
import asyncio
from modules.api import match_result
from playwright.async_api import async_playwright

HEADER = {'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36'}

posting_cache = {
    "data": None
}

async def generate_screenshot(result_url) -> str:
    image_path = "match_result.png"
    os.makedirs("captures", exist_ok=True) # captures 폴더가 없으면 생성
    save_path = os.path.join("captures", image_path)
    async with async_playwright() as p:
        # headless=True가 창을 띄우지 않게 만듭니다.
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        await page.goto(result_url) # 브라우저가 알아서 CSS까지 다 불러옴
        # 특정 영역(예: 경기 결과 테이블)만 딱 찍기
        element = await page.query_selector("div.vm-stats") 
        await element.screenshot(path=save_path)
        await browser.close()

        return "captures/"+image_path

async def posting_vct_result() -> list[dict, int]:
    diff_index = 0
    
    current_data = await match_result()

    if not current_data:
        print("데이터를 가져오는 데 실패했습니다.")
        return None, None
    
    # 처음 실행해서 캐시에 데이터가 아예 없을때
    if posting_cache['data'] is None:
        posting_cache['data'] = []
        print("캐시에 데이터가 없습니다! 이미지 생성 및 전송을 시작합니다.")
        for i, new_data in enumerate(current_data['results'][:5]):
            posting_cache['data'].append(new_data)
        return posting_cache['data'], 5
    
    elif posting_cache['data'][0]['match_url'] != current_data[:5][0]['match_url']:
        print("새로운 데이터 감지! 이미지 생성 및 전송을 시작합니다.")
        for i, new_data in enumerate(current_data['results'][:5]): # 새로 가져온 데이터
            for j, cache_data in enumerate(posting_cache['data']): # 원래 캐싱되어있던 데이터
                if (cache_data['team_one_name'] == new_data['team_one_name']) and (cache_data['team_two_name'] == new_data['team_two_name']):
                    diff_index = i
                    posting_cache['data'] = current_data['results'][:5]
                    break

        return posting_cache['data'], diff_index
    
    elif posting_cache['data'][0]['match_url'] == current_data[:5][0]['match_url']:
        print("바뀐 데이터가 없습니다.")

        return None, diff_index
    
    
# asyncio.run(posting_vct_result())