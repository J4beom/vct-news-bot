import logging
import os
from logging.handlers import TimedRotatingFileHandler

# 현재 파일 경로 및 파일명 찾기
# current_dir = os.path.dirname(os.path.realpath(__file__))
# current_file = os.path.basename(__file__)
LOG_FILENAME = 'log-bot'

# --- 경로 설정 ---
# 1. 현재 파일(logger_file.py)의 절대 경로: /project/src/logger_file.py
current_dir = os.path.dirname(os.path.realpath(__file__))

# 2. 상위 폴더(project)로 이동 후 logs 폴더 결합: /project/logs
log_dir = os.path.abspath(os.path.join(current_dir, '..', 'logs'))

# 3. 폴더가 없으면 생성
os.makedirs(log_dir, exist_ok=True)


# 로그 기록 생성
# 아직 완성본 아님 -> 완료되면 이 주석 지우기
class Logger(object):
    logger = None

    @staticmethod
    def create_logger():
        if Logger.logger is not None:
            return Logger.logger
        
        Logger.logger = logging.getLogger('discord')
        Logger.logger.setLevel(logging.DEBUG)
        
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s: %(message)s'))

        file_handler = TimedRotatingFileHandler(filename="discord_bot", when='midnight', interval=1, encoding='utf-8')
        file_handler.suffix = 'log-bot-%Y%m%d' # 파일명 끝에 붙여줌; ex. log-20190811

        file_handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s:%(name)s: %(message)s'))

        Logger.logger.addHandler(file_handler)
        Logger.logger.addHandler(console_handler)

    @classmethod
    def load_logger(cls):
        if cls.logger is None:
            return cls.create_logger()
        return cls.logger



# def load_botvenv():
#     # 1. 로거 설정
#     logger = logging.getLogger('discord')
#     logger.setLevel(logging.DEBUG) # 어느 수준까지 기록할지 (INFO, WARNING, ERROR 등)

#     # 2. 파일 저장 설정 (log_file.log 파일에 기록)
#     # file_handler = logging.FileHandler(filename='discord_bot.log', encoding='utf-8', mode='w')
#     file_handler = logging.handlers.TimedRotatingFileHandler(
#         filename='discord_bot', when='midnight', interval=1,  encoding='utf-8'
#     )
#     file_handler.suffix = 'log-bot-%Y%m%d' # 파일명 끝에 붙여줌; ex. log-20190811

#     # 로거에 핸들러 추가
#     logger.addHandler(file_handler)
#     file_handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s:%(name)s: %(message)s'))

#     # 3. 콘솔(터미널) 출력 설정
#     console_handler = logging.StreamHandler()
#     console_handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s: %(message)s'))
#     logger.addHandler(console_handler)

    # 이제 봇 안에서 load_botvenv() 등을 쓰면 파일과 콘솔에 동시에 찍힙니다.