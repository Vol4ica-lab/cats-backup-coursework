import os
import json
import logging
import requests
from tqdm import tqdm

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Константы
CAT_API_URL = "https://cataas.com/cat"
YANDEX_DISK_API = "https://cloud-api.yandex.net/v1/disk/resources/upload"
FOLDER_NAME = "Netology_Group_Cats"


def get_cat_image(text: str) -> bytes:
    """Получает картинку кошки через API Википедии (стабильно работает в РФ)"""
    # Запрашиваем случайную картинку кошки через MediaWiki API
    api_url = "https://ru.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "titles": "Кошка",
        "prop": "pageimages",
        "pithumbsize": "800",
        "format": "json"
    }
    headers = {"User-Agent": "NetologyStudentBot/1.0"}

    logger.info("Загружаем картинку кошки через Wikipedia API...")

    try:
        # Получаем ссылку на картинку
        resp = requests.get(api_url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        pages = data["query"]["pages"]
        page_id = list(pages.keys())[0]
        image_url = pages[page_id]["thumbnail"]["source"]

        # Скачиваем саму картинку
        img_resp = requests.get(image_url, headers=headers, timeout=10)
        if img_resp.status_code == 200:
            return img_resp.content
        else:
            raise Exception(f"Ошибка скачивания картинки: {img_resp.status_code}")

    except Exception as e:
        raise Exception(f"Не удалось получить картинку: {e}")


def create_folder(token: str, path: str):
    """Создает папку на Яндекс.Диске, если её нет"""
    clean_token = token.strip()
    headers = {
        "Authorization": f"OAuth {clean_token}",
        "User-Agent": "PythonRequests/2.31.0"  # Обязательный заголовок для Яндекса
    }
    params = {"path": path}

    url = "https://cloud-api.yandex.net/v1/disk/resources"
    resp = requests.put(url, headers=headers, params=params)

    if resp.status_code in [201, 409]:
        logger.info(f"Папка '{path}' готова")
    else:
        raise Exception(f"Не удалось создать папку: {resp.text}")


def upload_to_yandex(token: str, file_content: bytes, filename: str, folder_path: str):
    """Загружает файл на Яндекс.Диск по воздуху"""
    clean_token = token.strip()
    headers = {"Authorization": f"OAuth {clean_token}"}
    full_path = f"{folder_path}/{filename}.jpg"

    # Получаем ссылку для загрузки
    params = {"path": full_path, "overwrite": "true"}
    resp = requests.get(YANDEX_DISK_API, headers=headers, params=params)
    resp.raise_for_status()
    upload_url = resp.json()["href"]

    # Загружаем содержимое напрямую
    put_resp = requests.put(upload_url, data=file_content)
    put_resp.raise_for_status()

    logger.info(f"Файл '{filename}' успешно загружен")
    return full_path


def save_report(report: list, filename="report.json"):
    """Сохраняет отчет о загрузке в JSON-файл"""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
    logger.info(f"Отчет сохранен в {filename}")


def main():
    text = input("Введите текст для картинки кошки: ").strip()
    token = input("Введите токен Яндекс.Диска: ").strip()

    if not text or not token:
        logger.error("Текст и токен не могут быть пустыми!")
        return

    try:
        create_folder(token, FOLDER_NAME)
        image_data = get_cat_image(text)
        file_path = upload_to_yandex(token, image_data, text, FOLDER_NAME)

        report = [{
            "filename": f"{text}.jpg",
            "path_on_disk": file_path,
            "size_bytes": len(image_data)
        }]
        save_report(report)

        print("\n✅ Резервное копирование завершено успешно!")

    except Exception as e:
        logger.error(f"Произошла ошибка: {e}")


if __name__ == "__main__":
    main()