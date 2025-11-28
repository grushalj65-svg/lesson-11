import requests
import sqlite3
from html.parser import HTMLParser

BASE_URL = "http://books.toscrape.com/"
CATALOG = BASE_URL + "catalogue/"

conn = sqlite3.connect("books.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    price TEXT,
    availability TEXT,
    rating TEXT,
    url TEXT
)
""")
conn.commit()

class BooksParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.books = []
        self.capture_price = False
        self.capture_availability = False
        self.current_title = None
        self.current_price = None
        self.current_availability = None
        self.current_rating = None
        self.current_url = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "title" in attrs:
            self.current_title = attrs["title"]
            self.current_url = CATALOG + attrs["href"]
        if tag == "p" and attrs.get("class") == "price_color":
            self.capture_price = True
        if tag == "p" and attrs.get("class") == "instock availability":
            self.capture_availability = True
        if tag == "p" and attrs.get("class", "").startswith("star-rating"):
            classes = attrs["class"].split()
            for c in classes:
                if c != "star-rating":
                    self.current_rating = c

    def handle_data(self, data):
        if self.capture_price:
            self.current_price = data.strip()
        if self.capture_availability:
            txt = data.strip()
            if txt:
                self.current_availability = txt

    def handle_endtag(self, tag):
        if tag == "article":
            if self.current_title:
                self.books.append({
                    "title": self.current_title,
                    "price": self.current_price,
                    "availability": self.current_availability,
                    "rating": self.current_rating,
                    "url": self.current_url
                })
            self.current_title = None
            self.current_price = None
            self.current_availability = None
            self.current_rating = None
            self.current_url = None
        self.capture_price = False
        self.capture_availability = False

def scrape_page(url):
    html = requests.get(url).text
    parser = BooksParser()
    parser.feed(html)
    for b in parser.books:
        cur.execute("""
            INSERT INTO books (title, price, availability, rating, url)
            VALUES (?, ?, ?, ?, ?)
        """, (b["title"], b["price"], b["availability"], b["rating"], b["url"]))
    conn.commit()

for page in range(1, 51):
    if page == 1:
        url = BASE_URL
    else:
        url = CATALOG + f"page-{page}.html"
    scrape_page(url)

cur.execute("SELECT * FROM books")
rows = cur.fetchall()

for row in rows:
    print(row)

conn.close()