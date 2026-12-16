import json

from openai import OpenAI
from pathlib import Path


OPENROUTER_API_KEY = ''
MODEL = 'z-ai/glm-5.3-flash'
FULL_URL = 'https://openrouter.ai/api/v1/chat/completions'
URL = 'https://openrouter.ai/api/v1'
# URL = https://api.mistral.ai/v1/
# URL = https://api.provod.ai/v1/

client = OpenAI(base_url=URL, api_key=OPENROUTER_API_KEY)

tools = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read and return the full content of a file.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "File path"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "File content"}},
                "required": ["path", "content"]
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_file",
            "description": "Search a file on the computer by its name",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Filename"
                        }
                },
                "required": ["filename"]
            }
        }
    }
]


def read_file(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_file(path: str, content: str) -> str:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Saved {len(content)} characters to {path}"


def search_file(filename: str) -> list:
    # домашняя директория
    search_directory = Path.home()
    # ищет во вложенных папках тоже
    files = list(search_directory.rglob(filename))
    # возвращает абсолютный путь
    return [str(file.resolve()) for file in files if file.is_file()]


# в вызов функции передаем модель, контекст (вопросы и ответы),тулзы
def call_llm(messages):
    return client.chat.completions.create(model=MODEL, messages=messages, tools=tools)


context = []

while True:
    question = input("Your question: ")
    context.append({'role': 'user', 'content': question})
    # headers = {
    #     'Authorization': f'Bearer {OPENROUTER_API_KEY}',
    #     'Content-Type': 'application/json'
    # }
    # body = {
    #     'model': MODEL,
    #     'messages': [{'role': 'user', 'content': question}]
    # }
    # response = requests.post(
    #     FULL_URL,
    #     headers=headers,
    #     json=body
    # )
    #
    # answer = response.json()['choices'][0]['message']['content']
    # print(answer)

    # отправляем запрос модели с контекстом и получаем ответ
    response = call_llm(context)
    message = response.choices[0].message
    answer = message.content
    # когда от llm придет текстовый ответ с message, мы его сохраним
    if answer:
        context.append({'role': 'assistant', 'content': answer})
    # когда от llm придет tool call (запрос на выполнение инструментов)
    tool_call = message.tool_calls
    if tool_call:
        call = tool_call[0]
        # сохраняем сообщение модели с запросом на выполнение функции
        context.append(message.model_dump(exclude_none=True))
        # получаем название функции, которую хочет вызвать модель
        function_name = call.function.name
        # модель передаёт аргументы в формате JSON, преобразуем в словарь
        args = json.loads(call.function.arguments)
        result = ''
        # проверяем, какую функцию запросила модель
        if function_name == "read_file":
            result = read_file(**args)
        elif function_name == "write_file":
            result = write_file(**args)
        elif function_name == "search_file":
            result = search_file(**args)
        # передаём результат выполнения функции модели
        context.append({'role': 'tool', 'content': str(result), 'tool_call_id': call.id})

        # повторно вызываем модель
        response = call_llm(context)
        message = response.choices[0].message
        answer = message.content

        if answer:
            context.append({
                'role': 'assistant',
                'content': answer
            })
    print(answer)

# Run
# python agent.py
# - Создай программу калькулятор, которая умеет только складывать два числа
# - А теперь измени эту программу - пусть она еще умеет и умножать два числа
# - Подскажи, где лежит файл newfile.txt (для проверки: он в папке /Users/julia/new_files)

# Алгоритм:
# Отправляем вопрос модели, она получает вопрос и context
# Модель понимает, что нужно найти файл и вызывает search_file
# Python ищет файл и получает путь
# Передаем результат обратно модели, она понимает, что поиск завершен
# Модель дает финальный ответ
