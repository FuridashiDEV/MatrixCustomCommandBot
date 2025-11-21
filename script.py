import os
import asyncio
from nio import AsyncClient, MatrixRoom, RoomMessageText
from dotenv import load_dotenv

# Загрузка переменных из .env
load_dotenv()
MATRIX_SERVER = os.getenv("MATRIX_SERVER")  # URL сервера Matrix
USER_ID = os.getenv("USER_ID")  # Ваш Matrix ID
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")  # Токен доступа
ADMIN_USERNAMES = set(username.strip().lower() for username in os.getenv("ADMIN_USERNAMES", "").split(","))

# Проверка обязательных переменных
if not MATRIX_SERVER or not USER_ID or not ACCESS_TOKEN:
    raise ValueError("Проверьте наличие MATRIX_SERVER, USER_ID и ACCESS_TOKEN в .env файле")

if not ADMIN_USERNAMES:
    raise ValueError("Не указаны ADMIN_USERNAMES в .env файле")

# Инициализация клиента
client = AsyncClient(MATRIX_SERVER, USER_ID)

# Словарь для хранения пользовательских команд и сообщений
custom_commands = {}

# Проверка прав администратора
def is_admin(username: str) -> bool:
    return username.lower() in ADMIN_USERNAMES

# Обработчик сообщений
async def message_callback(room: MatrixRoom, event: RoomMessageText):
    sender = event.sender
    message = event.body.strip()
    
    # Если сообщение начинается с set_command
    if message.startswith("set_command"):
        if not is_admin(sender):
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": "Извините, только администраторы могут добавлять команды."},
            )
            return

        try:
            _, command_name, *command_text = message.split()
            command_name = command_name.lower()
            command_text = " ".join(command_text)
        except ValueError:
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": "Использование: set_command <command> <message>"},
            )
            return

        custom_commands[command_name] = command_text
        await client.room_send(
            room.room_id,
            message_type="m.room.message",
            content={"msgtype": "m.text", "body": f"Команда {command_name} успешно добавлена!"},
        )
        return

    # Если сообщение начинается с delete_command
    elif message.startswith("delete_command"):
        if not is_admin(sender):
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": "Извините, только администраторы могут удалять команды."},
            )
            return

        try:
            _, command_name = message.split()
            command_name = command_name.lower()
        except ValueError:
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": "Использование: delete_command <command>"},
            )
            return

        if command_name in custom_commands:
            del custom_commands[command_name]
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": f"Команда {command_name} успешно удалена!"},
            )
        else:
            await client.room_send(
                room.room_id,
                message_type="m.room.message",
                content={"msgtype": "m.text", "body": "Команда не найдена."},
            )
        return

    # Если это пользовательская команда
    elif message in custom_commands:
        await client.room_send(
            room.room_id,
            message_type="m.room.message",
            content={"msgtype": "m.text", "body": custom_commands[message]},
        )
    else:
        await client.room_send(
            room.room_id,
            message_type="m.room.message",
            content={"msgtype": "m.text", "body": "Команда не найдена. Обратитесь к администратору для добавления."},
        )

# Основная функция
async def main():
    # Логин в Matrix
    await client.login(ACCESS_TOKEN)
    print("Бот подключён к Matrix!")

    # Регистрация обработчика событий
    client.add_event_callback(message_callback, RoomMessageText)

    # Начало синхронизации
    await client.sync_forever(timeout=30000)

# Запуск программы
if __name__ == "__main__":
    asyncio.run(main())
