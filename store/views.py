from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, RegisterForm
from .models import Category, Order, OrderItem, Product

SORTS = {
    'new': ('Newest', '-created'),
    'low': ('Price: low to high', 'price'),
    'high': ('Price: high to low', '-price'),
    'name': ('Name', 'name'),
}


def product_list(request):
    products = Product.objects.filter(is_active=True).select_related('category')
    categories = Category.objects.all()

    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', '')
    sort = request.GET.get('sort', 'new')
    if sort not in SORTS:
        sort = 'new'

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat:
        products = products.filter(category__slug=cat)
    products = products.order_by(SORTS[sort][1])

    return render(request, 'store/product_list.html', {
        'products': products, 'categories': categories,
        'q': q, 'active_category': cat, 'sort': sort,
        'sorts': [(k, v[0]) for k, v in SORTS.items()],
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    related = (Product.objects.filter(category=product.category, is_active=True)
               .exclude(pk=product.pk)[:4])
    return render(request, 'store/product_detail.html', {
        'product': product, 'related': related,
        'qty_range': range(1, min(product.stock, 10) + 1),
    })


# ---- cart -------------------------------------------------------------

def _wants_json(request):
    return request.headers.get('X-Requested-With') == 'fetch'


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    cart = Cart(request)
    if not product.in_stock:
        msg, ok = f'{product.name} is out of stock.', False
    else:
        try:
            qty = int(request.POST.get('quantity', 1))
        except ValueError:
            qty = 1
        cart.add(product, max(1, qty))
        msg, ok = f'Added {product.name} to your cart.', True

    if _wants_json(request):
        return JsonResponse({'ok': ok, 'message': msg, 'count': cart.count()}, status=200 if ok else 409)
    (messages.success if ok else messages.error)(request, msg)
    nxt = request.POST.get('next', '')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect('cart_detail')


@require_POST
def cart_update(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    try:
        qty = int(request.POST.get('quantity', 1))
    except ValueError:
        qty = 1
    Cart(request).set(product, qty)
    return redirect('cart_detail')


@require_POST
def cart_remove(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    Cart(request).remove(product)
    messages.info(request, f'Removed {product.name}.')
    return redirect('cart_detail')


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'store/cart.html', {'lines': cart.lines(), 'total': cart.total()})


# ---- checkout and orders ----------------------------------------------

@login_required
def checkout(request):
    cart = Cart(request)
    if not cart.lines():
        messages.info(request, 'Your cart is empty.')
        return redirect('product_list')

    initial = {'full_name': request.user.get_full_name() or request.user.username}
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                ids = [l['product'].id for l in cart.lines()]
                # Lock rows so two buyers cannot take the last unit at once.
                locked = {p.id: p for p in Product.objects.select_for_update().filter(id__in=ids)}
                order = form.save(commit=False)
                order.user = request.user
                order.save()
                total = 0
                for line in cart.lines():
                    p = locked[line['product'].id]
                    qty = cart.data[str(p.id)]      # what the buyer asked for, not the clamped view
                    if p.stock < qty:
                        raise ValueError(f'Only {p.stock} of {p.name} left.')
                    p.stock -= qty
                    p.save(update_fields=['stock'])
                    OrderItem.objects.create(order=order, product=p, name=p.name,
                                             price=p.price, quantity=qty)
                    total += p.price * qty
                order.total = total
                order.save(update_fields=['total'])
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect('cart_detail')
        cart.clear()
        messages.success(request, f'Order #{order.pk} placed. Thank you!')
        return redirect('order_detail', pk=order.pk)

    return render(request, 'store/checkout.html', {'form': form, 'lines': cart.lines(), 'total': cart.total()})


@login_required
def order_list(request):
    return render(request, 'store/order_list.html', {'orders': request.user.orders.prefetch_related('items')})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})


def register(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome, {user.username}.')
        nxt = request.GET.get('next', '')
        if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
            return redirect(nxt)
        return redirect('product_list')
    return render(request, 'registration/register.html', {'form': form})
