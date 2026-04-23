from vk_api.keyboard import VkKeyboard, VkKeyboardColor


def main_keyboard() -> str:
    keyboard = VkKeyboard(one_time=False)

    keyboard.add_button('Тема', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('Угрозы', color=VkKeyboardColor.NEGATIVE)
    keyboard.add_line()

    keyboard.add_button('Защита', color=VkKeyboardColor.POSITIVE)
    keyboard.add_button('Чек-лист', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()

    keyboard.add_button('Тест', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('Результат', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()

    keyboard.add_button('Статистика', color=VkKeyboardColor.SECONDARY)

    return keyboard.get_keyboard()


def answers_keyboard() -> str:
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('1', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('2', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('3', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('4', color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button('Стоп тест', color=VkKeyboardColor.NEGATIVE)
    return keyboard.get_keyboard()
