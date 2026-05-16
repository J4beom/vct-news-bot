import requests
import time
import json

with open('security.json') as f:
    data = json.load(f)

# 외부 연결 api
API_URL = data['apiUrl']

# return dict에 대해 미리 만들어둔 템플릿
template = {
    "team_one_name": "",
    "team_two_name": "",
    "team_one_score": "",
    "team_two_score": "",
    "match_url": "",
    "event_name": "",
    "event_icon_url": "",
    "match_time": "",
    "eta": ""
}

PARAMS = {
    "theme": "light"
#   "theme": "dark"
}

# 캐시 저장소 (메모리)
upcomming_cache = {
    "data": None,
    "expires_at": 0
}

result_cache = {
    "data": None,
    "expires_at": 0
}

# 캐시 유효 시간 (예: 10분 = 600초)
CACHE_DURATION = 600

def get_vct_data(url):
    current_time = time.time()
    
    if url.split('/')[3] == 'upcoming':
        # 1. 캐시가 존재하고 아직 유효한지 확인
        if upcomming_cache["data"] is not None:
            if current_time < upcomming_cache["expires_at"]:
                # print("DEBUG: 캐시된 데이터를 반환합니다.")
                return upcomming_cache["data"]

        # 2. 캐시가 없거나 만료되었다면 실제 API 호출
        try:
            response = requests.get(API_URL + url, PARAMS)
            if response.status_code == 200:
                data = response.json()
                
                # 3. 새로운 데이터를 캐시에 저장
                upcomming_cache["data"] = data
                upcomming_cache["expires_at"] = current_time + CACHE_DURATION
                
                # print("DEBUG: API에서 새로운 데이터를 가져왔습니다.")
                return data
            
        except Exception as e:
            print(f"API 호출 중 오류 발생: {e}")
            return None
        
    elif url.split('/')[3] == 'results':
        # 1. 캐시가 존재하고 아직 유효한지 확인
        if result_cache["data"] is not None:
            if current_time < result_cache["expires_at"]:
                # print("DEBUG: 캐시된 데이터를 반환합니다.")
                return result_cache["data"]

        # 2. 캐시가 없거나 만료되었다면 실제 API 호출
        try:
            response = requests.get(API_URL + url, PARAMS)
            if response.status_code == 200:
                data = response.json()
                
                # 3. 새로운 데이터를 캐시에 저장
                result_cache["data"] = data
                result_cache["expires_at"] = current_time + CACHE_DURATION
                
                # print("DEBUG: API에서 새로운 데이터를 가져왔습니다.")
                return data
            
        except Exception as e:
            print(f"API 호출 중 오류 발생: {e}")
            return None

# 경기 예정 버튼을 누를 경우
async def upcomming_match() -> dict:
    upcomming_count = 0

    match_list = {"matches": [template.copy() for _ in range(5)]}

    data = get_vct_data('/api/matches/upcoming')

    # 만약 eta가 없다면 그건 Live, 경기가 진행중인 것
    for i, data in enumerate(data['matches']):
        if 'VCT' in data['event_name']:
            match_list["matches"][i]['team_one_name'] = data['team_one_name']
            match_list["matches"][i]['team_two_name'] = data['team_two_name']
            match_list["matches"][i]['match_url'] = data['match_url']
            match_list["matches"][i]['event_name'] = data['event_name']
            match_list["matches"][i]['event_icon_url'] = data['event_icon_url']
            match_list["matches"][i]['match_time'] = data['match_time']
            match_list["matches"][i]['eta'] = data['eta']
            upcomming_count += 1
        
        if upcomming_count == 5:
            break

    return match_list

# 경기 결과 버튼을 누를 경우
async def match_result() -> dict:
    result_count = 0

    result_list = {"results": [template.copy() for _ in range(5)]}

    data = get_vct_data('/api/matches/results')

    # 여기서 말하는 시간, eta는 경기가 끝난지 얼마나 지났는가에 대해 나타냄.
    for i, data in enumerate(data['matches']):
        if 'VCT' in data['event_name']:
            result_list["results"][result_count]['team_one_name'] = data['team_one_name']
            result_list["results"][result_count]['team_two_name'] = data['team_two_name']
            result_list["results"][result_count]['team_one_score'] = data['team_one_score']
            result_list["results"][result_count]['team_two_score'] = data['team_two_score']
            result_list["results"][result_count]['match_url'] = data['match_url']
            result_list["results"][result_count]['event_name'] = data['event_name']
            result_list["results"][result_count]['event_icon_url'] = data['event_icon_url']
            result_list["results"][result_count]['match_time'] = data['match_time']
            result_list["results"][result_count]['eta'] = data['eta']
            result_count += 1
        
        if result_count == 5:
            break
    
    return result_list