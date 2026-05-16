from googletrans import Translator


# 번역하는 함수
async def translate(text: str) -> str:
    # 번역기
    trans = Translator()

    # 번역 실행
    translated = await trans.translate(text, src='en', dest='ko')

    # 결과값 반환
    print(translated.text)
    return translated.text