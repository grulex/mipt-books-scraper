import json
import time

import schedule
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

"""
HTTP запросы делаем через единую сессию.
Это значительно ускоряет сбор данных,
так как TCP соединение переиспользуется, а не устанавливается повторно
"""
request_session = requests.Session()


def get_book_data(book_url: str) -> dict:
    """
    Получить в виде словаря информацию о книге, включая название,
    цену, рейтинг, количество в наличии, описание и
    дополнительные характеристики из таблицы Product Information

    Args:
        book_url (str): URL адрес веб-страницы с информацией о книге
    Raises:
        HTTPError: неуспешный запрос
    Returns:
        dict: Словарь, содержащий информацию о книге, или пустой словарь,
              если содержательных элементов на странице не найдено
    """

    if not book_url:
        return {}
    page = request_session.get(book_url)
    if page.status_code != requests.codes.ok:
        raise requests.HTTPError('Не удалось получить информацию о книге, статус код ' + str(page.status_code))

    result = {}
    soup = BeautifulSoup(page.content, 'html.parser')
    main_info = soup.find('div', class_='product_main')
    if main_info is None:
        return result

    title_html = main_info.find('h1')
    if title_html:
        result['title'] = title_html.get_text()
    price_html = main_info.find('p', class_='price_color')
    if price_html:
        result['price'] = price_html.get_text()
    raring_html = main_info.find('p', class_='star-rating')
    if raring_html:
        class_list = raring_html.get_attribute_list('class')
        result['rating'] = class_list[1] if len(class_list) > 0 else None
    availability_html = main_info.find('p', class_='availability')
    if availability_html:
        result['availability_count'] = availability_html.get_text().strip()

    description_title = soup.find(id='product_description')
    if description_title:
        description_html = description_title.find_next_sibling()
        result['description'] = description_html.get_text() if description_html else None

    additional_info_html = soup.find('table', class_='table-striped')
    if additional_info_html:
        data_rows = additional_info_html.find_all('tr')
        for row in data_rows:
            name_html = row.find('th')
            value_html = row.find('td')
            if not name_html or not value_html:
                continue
            name = row.find('th').get_text()
            value = row.find('td').get_text()
            result[name] = value

    return result


def scrape_books(is_save: bool = True) -> list[dict]:
    """
    Сбор информации обо всех книгах из каталога 
    сайта books.toscrape.com

    Args:
        is_save (bool): флаг, нужно ли сохранять информацию о книгах в файл
    Raises:
        HTTPError: Ошибка во время выполнения запроса
    Returns:
        list[dict]: Список книг с информацией
    """

    url_mask = 'http://books.toscrape.com/catalogue/page-{N}.html'
    base_book_url = 'http://books.toscrape.com/catalogue/{sub_path}'
    books = []
    for i in tqdm(range(1, 51), desc="Загрузка страниц"):
        url = url_mask.format(N=i)
        response = request_session.get(url)
        if response.status_code == 404:
            break
        if response.status_code != requests.codes.ok:
            raise requests.HTTPError(f'{url} Не удалось получить список книг, статус код {response.status_code}')

        soup = BeautifulSoup(response.content, 'html.parser')
        link_list = soup.find('ol', class_='row')
        books_html = link_list.find_all('article', class_='product_pod') if link_list else []
        if not link_list or not books_html:
            continue
        for book_html in books_html:
            link_html = book_html.find('a')
            book_path = book_html.find('a')['href'] if link_html else None
            if not book_path:
                continue

            try:
                book_data = get_book_data(base_book_url.format(sub_path=book_path))
            except requests.HTTPError as e:
                print(e)
                continue

            if book_data and len(book_data) > 0:
                book_data['url'] = base_book_url.format(sub_path=book_path)
                books.append(book_data)

    if is_save:
        with open('./artifacts/books_data.txt', 'wb') as f:
            json_result = json.dumps(books)
            f.write(json_result.encode('utf-8'))

    return books


def start_scheduler():
    """
    Запускает планировщик, выполняющий скрапинг в 19:00 каждый день
    """
    schedule.every().day.at('19:00').do(lambda: scrape_books(is_save=True))
    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == '__main__':
    start_scheduler()
