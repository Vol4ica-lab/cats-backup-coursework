import json
import logging

import requests
from tqdm import tqdm


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

YANDEX_DISK_API = "https://cloud-api.yandex.net/v1/disk/resources/upload"
YANDEX_RESOURCES_API = "https://cloud-api.yandex.net/v1/disk/resources"
FOLDER_NAME = "Netology_Group_Cats"


def get_cat_image() -> bytes:
    """Получает изображение кошки через Wikipedia/MediaWiki API.

    В исходном задании использовался cataas.com, но сервис может быть
    недоступен из РФ. Для демонстрации механики загрузки используется
    стабильный источник изображения, а имя файла формируется из текста
    пользователя.
    """
    api_url = "https://ru.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "titles": "Кошка",
        "prop": "pageimages",
        "pithumbsize": "800",
        "format": "json",
    }
    headers = {"User-Agent": "NetologyStudentBot/1.0"}

    logger.info("Загружаю изображение кошки через Wikipedia API...")

    response = requests.get(api_url, params=params, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        raise RuntimeError("Wikipedia API не вернул данные о странице.")

    page = next(iter(pages.values()))
    thumbnail = page.get("thumbnail", {})
    image_url = thumbnail.get("source")
    if not image_url:
        raise RuntimeError("Не удалось найти изображение на странице Wikipedia.")

    image_response = requests.get(image_url, headers=headers, timeout=10)
    image_response.raise_for_status()
    return image_response.content


def create_folder(token: str, path: str) -> None:
    """Создаёт папку на Яндекс.Диске, если её ещё нет."""
    headers = {
        "Authorization": f"OAuth {token}",
        "User-Agent": "PythonRequests/2.31.0",
    }
    response = requests.put(
        YANDEX_RESOURCES_API,
        headers=headers,
        params={"path": path},
        timeout=10,
    )

    if response.status_code in (201, 409):
        logger.info("Папка '%s' готова.", path)
        return

    raise RuntimeError(f"Не удалось создать папку: {response.text}")


def upload_to_yandex(token: str, file_content: bytes, filename: str, folder_path: str) -> str:
    """Загружает файл на Яндекс.Диск и возвращает путь на диске."""
    headers = {"Authorization": f"OAuth {token}"}
    full_path = f"{folder_path}/{filename}.jpg"

    response = requests.get(
        YANDEX_DISK_API,
        headers=headers,
        params={"path": full_path, "overwrite": "true"},
        timeout=10,
    )
    response.raise_for_status()
    upload_url = response.json()["href"]

    # tqdm показывает прогресс по одному шагу загрузки.
    for _ in tqdm([0], desc="Загрузка на Яндекс.Диск"):
        put_response = requests.put(upload_url, data=file_content, timeout=30)
        put_response.raise_for_status()

    logger.info("Файл '%s' успешно загружен.", filename)
    return full_path


def save_report(report: list[dict], filename: str = "report.json") -> None:
    """Сохраняет отчёт о загрузке в JSON-файл."""
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=4)
    logger.info("Отчёт сохранён в %s", filename)


def main() -> None:
    text = input("Введите текст для названия картинки: ").strip()
    token = input("Введите токен Яндекс.Диска: ").strip()

    if not text or not token:
        logger.error("Текст и токен не могут быть пустыми.")
        return

    try:
        create_folder(token, FOLDER_NAME)
        image_data = get_cat_image()
        file_path = upload_to_yandex(token, image_data, text, FOLDER_NAME)

        report = [
            {
                "filename": f"{text}.jpg",
                "path_on_disk": file_path,
                "size_bytes": len(image_data),
            }
        ]
        save_report(report)

        print("\nРезервное копирование завершено успешно.")

    except requests.RequestException as error:
        logger.error("Ошибка сети или API: %s", error)
    except Exception as error:
        logger.error("Произошла ошибка: %s", error)


if __name__ == "__main__":
    main()
