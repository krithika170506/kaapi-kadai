from decimal import Decimal

from django.conf import settings

from .models import Product

MAX_QTY = 10


class Cart:
    """Session-backed cart: {product_id: quantity}."""

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.setdefault(settings.CART_SESSION_ID, {})

    def _save(self):
        self.session.modified = True

    def add(self, product, quantity=1):
        key = str(product.id)
        qty = self.data.get(key, 0) + quantity
        self.data[key] = max(1, min(qty, MAX_QTY, product.stock))
        self._save()

    def set(self, product, quantity):
        if quantity <= 0:
            self.remove(product)
            return
        self.data[str(product.id)] = min(quantity, MAX_QTY, product.stock)
        self._save()

    def remove(self, product):
        self.data.pop(str(product.id), None)
        self._save()

    def clear(self):
        self.session[settings.CART_SESSION_ID] = {}
        self._save()

    def lines(self):
        products = Product.objects.filter(id__in=self.data.keys(), is_active=True)
        lines = []
        for p in products:
            qty = min(self.data[str(p.id)], p.stock)
            if qty > 0:
                lines.append({'product': p, 'quantity': qty, 'subtotal': p.price * qty})
        return lines

    def count(self):
        return sum(self.data.values())

    def total(self):
        return sum((l['subtotal'] for l in self.lines()), Decimal('0'))
