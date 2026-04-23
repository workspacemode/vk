import html
import logging
import time
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.utils import get_random_id

from config import ANTI_FLOOD_SECONDS, MAX_MESSAGE_LEN, VK_GROUP_ID, VK_GROUP_TOKEN
from database import Database
from keyboards import answers_keyboard, main_keyboard
from questions import QUESTIONS, Question
from texts import CHECKLIST_TEXT, HELP_TEXT, MEASURES_TEXT, RISKS_TEXT, TOPIC_TEXT, WELCOME_TEXT


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger('vk_security_bot')


db = Database()


@dataclass
class UserTestState:
    current_question: int = 0
    score: int = 0
    in_test: bool = False


user_last_message_time: Dict[int, float] = {}
user_states: Dict[int, UserTestState] = {}


def sanitize_text(text: Optional[str]) -> str:
    if not text:
        return ''
    text = html.escape(text.strip())
    text = ' '.join(text.split())
    return text[:MAX_MESSAGE_LEN]


def is_flood(user_id: int) -> bool:
    now = time.time()
    last_time = user_last_message_time.get(user_id, 0)
    if now - last_time < ANTI_FLOOD_SECONDS:
        user_last_message_time[user_id] = now
        return True
    user_last_message_time[user_id] = now
    return False


def send_message(vk, user_id: int, text: str, keyboard: Optional[str] = None) -> None:
    params = {
        'user_id': user_id,
        'message': text,
        'random_id': get_random_id(),
    }
    if keyboard is not None:
        params['keyboard'] = keyboard
    vk.messages.send(**params)


def ensure_user_state(user_id: int) -> UserTestState:
    if user_id not in user_states:
        user_states[user_id] = UserTestState()
    return user_states[user_id]


def start_test(user_id: int) -> None:
    user_states[user_id] = UserTestState(current_question=0, score=0, in_test=True)


def format_question(q: Question) -> str:
    lines = [q.text, '']
    for i, option in enumerate(q.options, start=1):
        lines.append(f'{i}. {option}')
    lines.append('')
    lines.append('Отправь цифру 1, 2, 3 или 4.')
    return '\n'.join(lines)


def get_result_text(score: int, total: int) -> str:
    percent = int((score / total) * 100)

    if score <= 3:
        level = 'низкий'
        recommendation = 'Стоит повторить базовые принципы: токены, валидация, антифлуд, логирование.'
    elif score <= 6:
        level = 'средний'
        recommendation = 'База есть, но лучше подтянуть практические меры защиты.'
    elif score <= 8:
        level = 'хороший'
        recommendation = 'Ты хорошо понимаешь основы защиты VK-ботов.'
    else:
        level = 'высокий'
        recommendation = 'Отличный результат. Тема усвоена очень хорошо.'

    return (
        f'Тест завершен.\n\n'
        f'Правильных ответов: {score} из {total}\n'
        f'Процент: {percent}%\n'
        f'Уровень: {level}\n\n'
        f'Комментарий: {recommendation}'
    )


def get_stats_text(user_id: int) -> str:
    stats = db.get_user_stats(user_id)
    if stats is None:
        return 'У тебя пока нет сохраненных результатов. Нажми «Тест».'

    attempts = stats['attempts']
    best_score = stats['best_score']
    avg_score = stats['avg_score']

    return (
        'Твоя статистика:\n\n'
        f'Попыток: {attempts}\n'
        f'Лучший результат: {best_score} из {len(QUESTIONS)}\n'
        f'Средний балл: {avg_score} из {len(QUESTIONS)}'
    )


def handle_regular_command(user_id: int, text: str) -> Tuple[str, Optional[str]]:
    normalized = text.lower()

    if normalized in ['/start', 'start', 'привет', 'начать', '/menu', 'меню']:
        return WELCOME_TEXT, main_keyboard()

    if normalized in ['/help', 'help', 'помощь']:
        return HELP_TEXT, main_keyboard()

    if normalized in ['/topic', 'topic', 'тема']:
        return TOPIC_TEXT, main_keyboard()

    if normalized in ['/risks', 'risks', 'угрозы', 'риски']:
        return RISKS_TEXT, main_keyboard()

    if normalized in ['/measures', 'measures', 'защита', 'меры защиты']:
        return MEASURES_TEXT, main_keyboard()

    if normalized in ['/checklist', 'checklist', 'чек-лист', 'чеклист']:
        return CHECKLIST_TEXT, main_keyboard()

    if normalized in ['/test', 'test', 'тест']:
        return '__START_TEST__', None

    if normalized in ['/result', 'result', 'результат']:
        last = db.get_last_result(user_id)
        if last is None:
            return 'Ты еще не проходил тест. Нажми «Тест».', main_keyboard()
        return (
            'Последний сохраненный результат:\n\n'
            f"Баллы: {last['score']} из {last['total_questions']}\n"
            f"Дата: {last['created_at']}\n\n"
            + get_result_text(last['score'], last['total_questions']),
            main_keyboard(),
        )

    if normalized in ['/stats', 'stats', 'статистика']:
        return get_stats_text(user_id), main_keyboard()

    return (
        'Я не понял сообщение.\n\n'
        'Нажми кнопку меню или напиши:\n'
        '/start, /topic, /risks, /measures, /checklist, /test, /stats',
        main_keyboard(),
    )


def handle_test_answer(user_id: int, text: str) -> Tuple[str, Optional[str]]:
    state = ensure_user_state(user_id)

    if text.lower() == 'стоп тест':
        state.in_test = False
        return 'Тест остановлен. Можешь начать заново кнопкой «Тест».', main_keyboard()

    if text not in {'1', '2', '3', '4'}:
        q = QUESTIONS[state.current_question]
        return 'Нужно отправить цифру 1, 2, 3 или 4.\n\n' + format_question(q), answers_keyboard()

    chosen_index = int(text) - 1
    q = QUESTIONS[state.current_question]
    response_parts = []

    if chosen_index == q.correct_index:
        state.score += 1
        response_parts.append('Верно.')
    else:
        response_parts.append('Неверно.')

    response_parts.append(q.explanation)
    state.current_question += 1

    if state.current_question >= len(QUESTIONS):
        state.in_test = False
        db.save_result(user_id, state.score, len(QUESTIONS))
        response_parts.append('')
        response_parts.append(get_result_text(state.score, len(QUESTIONS)))
        response_parts.append('')
        response_parts.append('Результат сохранен в SQLite.')
        return '\n'.join(response_parts), main_keyboard()

    next_q = QUESTIONS[state.current_question]
    response_parts.append('')
    response_parts.append(format_question(next_q))
    return '\n'.join(response_parts), answers_keyboard()


def process_message(user_id: int, text: str) -> Tuple[str, Optional[str]]:
    state = ensure_user_state(user_id)

    if state.in_test:
        return handle_test_answer(user_id, text)

    response, keyboard = handle_regular_command(user_id, text)

    if response == '__START_TEST__':
        start_test(user_id)
        first_question = format_question(QUESTIONS[0])
        return 'Начинаем тест по защите информации в VK-ботах.\n\n' + first_question, answers_keyboard()

    return response, keyboard


def main() -> None:
    logger.info('Запуск VK-бота')
    vk_session = vk_api.VkApi(token=VK_GROUP_TOKEN)
    vk = vk_session.get_api()
    longpoll = VkBotLongPoll(vk_session, VK_GROUP_ID)
    logger.info('Бот подключен к Bots Long Poll')

    for event in longpoll.listen():
        try:
            if event.type != VkBotEventType.MESSAGE_NEW:
                continue

            message = event.object.get('message', {})
            user_id = message.get('from_id')
            text = sanitize_text(message.get('text', ''))

            if not user_id:
                continue

            logger.info('Сообщение от user_id=%s', user_id)

            if is_flood(user_id):
                send_message(
                    vk,
                    user_id,
                    'Слишком часто. Подожди немного перед следующим сообщением.',
                    main_keyboard(),
                )
                continue

            response_text, keyboard = process_message(user_id, text)
            send_message(vk, user_id, response_text, keyboard)

        except Exception as exc:
            logger.exception('Ошибка обработки события: %s', str(exc))


if __name__ == '__main__':
    main()
