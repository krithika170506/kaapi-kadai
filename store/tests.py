from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product


class ShopTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Coffee', slug='coffee')
        self.p1 = Product.objects.create(category=cat, name='Kaapi', slug='kaapi', description='d',
                                         unit='250 g', price=100, stock=5)
        self.p2 = Product.objects.create(category=cat, name='Empty', slug='empty', description='d',
                                         unit='1', price=50, stock=0)
        self.checkout_data = dict(full_name='A B', phone='9876543210', address='12 Main St',
                                  city='Chennai', pincode='600045')

    def test_pages_load(self):
        self.assertContains(self.client.get(reverse('product_list')), 'Kaapi')
        self.assertContains(self.client.get(self.p1.get_absolute_url()), 'Add to cart')
        self.assertContains(self.client.get(self.p2.get_absolute_url()), 'Out of stock')

    def test_search_and_sort(self):
        r = self.client.get(reverse('product_list'), {'q': 'kaapi', 'sort': 'low'})
        self.assertContains(r, 'Kaapi')
        self.assertNotContains(r, 'Empty')

    def test_cart_add_update_remove(self):
        self.client.post(reverse('cart_add', args=[self.p1.id]), {'quantity': 2})
        r = self.client.get(reverse('cart_detail'))
        self.assertContains(r, '₹200')
        self.client.post(reverse('cart_update', args=[self.p1.id]), {'quantity': 99})
        self.assertEqual(self.client.session['cart'][str(self.p1.id)], 5)   # capped by stock
        self.client.post(reverse('cart_remove', args=[self.p1.id]))
        self.assertContains(self.client.get(reverse('cart_detail')), 'cart is empty')

    def test_cannot_add_out_of_stock(self):
        r = self.client.post(reverse('cart_add', args=[self.p2.id]), HTTP_X_REQUESTED_WITH='fetch')
        self.assertEqual(r.status_code, 409)

    def test_ajax_add_returns_count(self):
        r = self.client.post(reverse('cart_add', args=[self.p1.id]), {'quantity': 3},
                             HTTP_X_REQUESTED_WITH='fetch')
        self.assertEqual(r.json()['count'], 3)

    def test_checkout_requires_login(self):
        self.client.post(reverse('cart_add', args=[self.p1.id]))
        r = self.client.get(reverse('checkout'))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('checkout')}")

    def test_register_login_checkout_flow(self):
        r = self.client.post(reverse('register'), {'username': 'ravi', 'email': 'r@x.com',
                                                   'password1': 'S3cure-pass-99', 'password2': 'S3cure-pass-99'})
        self.assertRedirects(r, reverse('product_list'))
        self.client.post(reverse('cart_add', args=[self.p1.id]), {'quantity': 2})
        r = self.client.post(reverse('checkout'), self.checkout_data)
        order = Order.objects.get()
        self.assertRedirects(r, reverse('order_detail', args=[order.pk]))
        self.assertEqual(order.total, 200)
        self.assertEqual(order.items.get().quantity, 2)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 3)
        self.assertEqual(self.client.session['cart'], {})

    def test_invalid_phone_rejected(self):
        User.objects.create_user('u', 'u@x.com', 'pw12345678')
        self.client.login(username='u', password='pw12345678')
        self.client.post(reverse('cart_add', args=[self.p1.id]))
        r = self.client.post(reverse('checkout'), {**self.checkout_data, 'phone': '123'})
        self.assertContains(r, '10-digit')
        self.assertEqual(Order.objects.count(), 0)

    def test_stock_race_blocked(self):
        User.objects.create_user('u', 'u@x.com', 'pw12345678')
        self.client.login(username='u', password='pw12345678')
        self.client.post(reverse('cart_add', args=[self.p1.id]), {'quantity': 4})
        Product.objects.filter(pk=self.p1.pk).update(stock=1)   # someone else bought it
        self.client.post(reverse('checkout'), self.checkout_data)
        self.assertEqual(Order.objects.count(), 0)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 1)

    def test_orders_are_private(self):
        a = User.objects.create_user('a', 'a@x.com', 'pw12345678')
        User.objects.create_user('b', 'b@x.com', 'pw12345678')
        o = Order.objects.create(user=a, **self.checkout_data)
        self.client.login(username='b', password='pw12345678')
        self.assertEqual(self.client.get(reverse('order_detail', args=[o.pk])).status_code, 404)

    def test_no_open_redirect(self):
        r = self.client.post(reverse('cart_add', args=[self.p1.id]), {'next': 'https://evil.example'})
        self.assertRedirects(r, reverse('cart_detail'))
