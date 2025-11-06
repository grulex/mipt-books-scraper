import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from scraper import get_book_data, scrape_books

def test_book_fields():
    url = 'http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html'
    book = get_book_data(url)
    assert book.get('title') is not None
    assert book.get('price') is not None
    assert book.get('rating') is not None
    assert book.get('availability_count') is not None

def test_book_field_values():
    url = 'http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html'
    book = get_book_data(url)
    assert book.get('title'), 'A Light in the Attic'
    assert book.get('price'), '£51.77'
    assert book.get('rating'), 'Three'
    assert book.get('availability_count'), 'In stock (22 available)'

def test_scrape_books():
    books = scrape_books(is_save=False)

    assert books is not None
    assert len(books) == 1000
