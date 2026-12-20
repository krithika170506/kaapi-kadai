# Kaapi Kadai: Django e-commerce demo

A small online store for South Indian coffee, pantry items and sweets.

**Stack:** Django (Python), SQLite, HTML/CSS, vanilla JavaScript.

## Run it

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed            # loads 12 sample products
python manage.py createsuperuser # optional, for /admin/
python manage.py runserver
```

Open http://127.0.0.1:8000/

## Features

| Feature | Where |
|---|---|
| Product listing, search, category filter, sort | `store/views.py: product_list` |
| Product details page | `product_detail` + `product_detail.html` |
| Shopping cart (session based, stock aware) | `store/cart.py`, cart views |
| Add to cart without reload | `static/store/app.js` |
| Registration, login, logout | `register` view + Django auth |
| Checkout and order processing | `checkout` view (atomic, locks stock rows) |
| Order history and order detail | `order_list`, `order_detail` |
| Admin for products and order status | `store/admin.py` |

## Database tables

`Category`, `Product`, `Order`, `OrderItem` (plus Django's built-in `User` and `Session`).
Order items copy the product name and price so old orders stay correct.

## Tests

```bash
python manage.py test
```
