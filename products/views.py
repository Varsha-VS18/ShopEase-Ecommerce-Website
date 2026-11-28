
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.contrib.auth import login as auth_login, authenticate, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Category, Product, CartItem
from .forms import CustomerRegistrationForm


# HOME PAGE
def home(request):
    categories = Category.objects.all()
    products = Product.objects.all()

    search_query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category')

    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    if category_id:
        products = products.filter(category_id=category_id)

    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            min_price = ''

    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            max_price = ''

    context = {
        'categories': categories,
        'products': products,
        'search_query': search_query,
        'min_price': min_price,
        'max_price': max_price,
    }

    return render(request, 'home.html', context)


# ADD TO CART
def add_to_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)

        if not request.session.session_key:
            request.session.create()

        cart_item, created = CartItem.objects.get_or_create(
            product=product,
            session_key=request.session.session_key,
            defaults={'quantity': 1}
        )

        if not created:
            cart_item.quantity += 1
            cart_item.save()

    return redirect('home')


# VIEW CART
def cart(request):
    if not request.session.session_key:
        return render(request, 'cart.html', {
            'cart_items': [],
            'total': 0
        })

    cart_items = CartItem.objects.filter(
        session_key=request.session.session_key
    )

    total = 0

    for item in cart_items:
        item.subtotal = item.product.price * item.quantity
        total += item.subtotal

    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'total': total
    })


# REMOVE FROM CART
def remove_from_cart(request, item_id):
    if request.method == 'POST':
        if request.session.session_key:
            CartItem.objects.filter(
                id=item_id,
                session_key=request.session.session_key
            ).delete()

    return redirect('cart')


# UPDATE CART
def update_cart(request, item_id):
    if request.method == 'POST':
        if request.session.session_key:
            item = get_object_or_404(
                CartItem,
                id=item_id,
                session_key=request.session.session_key
            )

            try:
                quantity = int(request.POST.get('quantity', 1))

                if quantity >= 1:
                    item.quantity = quantity
                    item.save()

            except ValueError:
                pass

    return redirect('cart')


# CUSTOMER REGISTRATION
def register(request):
    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('customer_dashboard')
    else:
        form = CustomerRegistrationForm()

    return render(request, 'register.html', {'form': form})


# COMMON LOGIN (ADMIN AND CUSTOMER)
def customer_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            auth_login(request, user)

            if user.is_staff:
                return redirect('/admin/')

            return redirect('customer_dashboard')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


# CUSTOMER DASHBOARD
@login_required(login_url='login')
def customer_dashboard(request):
    if request.user.is_staff:
        return redirect('/admin/')

    return render(request, 'customer_dashboard.html')


# LOGOUT
def customer_logout(request):
    logout(request)
    return redirect('home')
