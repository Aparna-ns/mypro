from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse

from .forms import RegisterForm
from .models import MenuItem, Cart, TableBooking, Order

import razorpay

# ===================== CONSTANTS =====================
TAX_PERCENT = 5        # 5% tax
DELIVERY_CHARGE = 40   # flat delivery charge


# ===================== AUTH =====================
def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, "Registration successful. Please login.")
        else:
            for field in form.errors:
                for error in form.errors[field]:
                    messages.error(request, f"{field}: {error}")
    return redirect("index")


def login_user(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password")
        )
        if user:
            login(request, user)
            messages.success(request, "Login successful")
        else:
            messages.error(request, "Invalid credentials")
    return redirect("index")


def logout_user(request):
    logout(request)
    messages.success(request, "Logged out successfully")
    return redirect("index")


# ===================== PAGES =====================
def index(request):
    cart_count = 0
    if request.user.is_authenticated:
        cart_count = Cart.objects.filter(user=request.user).count()
    return render(request, "index.html", {"cart_count": cart_count})


def menu(request):
    items = MenuItem.objects.all()
    return render(request, "menu.html", {"items": items})


def about(request):
    return render(request, "about.html")


def login_required_message(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "⚠ You must login first!")
            return redirect("index")
        return view_func(request, *args, **kwargs)
    return wrapper


# ===================== CART =====================
@login_required_message
def add_to_cart(request, id):
    item = get_object_or_404(MenuItem, id=id)
    cart_item, created = Cart.objects.get_or_create(user=request.user, item=item)
    if not created:
        cart_item.quantity += 1
    cart_item.save()
    return redirect("cart")


@login_required_message
def cart(request):
    items = Cart.objects.filter(user=request.user)
    subtotal = sum(item.item.price * item.quantity for item in items)
    tax = subtotal * TAX_PERCENT / 100
    total = subtotal + tax + DELIVERY_CHARGE

    return render(request, "cart.html", {
        "items": items,
        "subtotal": subtotal,
        "tax": tax,
        "delivery": DELIVERY_CHARGE,
        "total": total
    })


@login_required_message
def increase_quantity(request, cart_id):
    cart_item = get_object_or_404(Cart, id=cart_id, user=request.user)
    cart_item.quantity += 1
    cart_item.save()
    return redirect("cart")


@login_required_message
def decrease_quantity(request, cart_id):
    cart_item = get_object_or_404(Cart, id=cart_id, user=request.user)
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete()
    return redirect("cart")


@login_required_message
def remove_item(request, cart_id):
    get_object_or_404(Cart, id=cart_id, user=request.user).delete()
    return redirect("cart")


# ===================== CHECKOUT =====================
@login_required_message
def check_out(request):
    cart_items = Cart.objects.filter(user=request.user)
    subtotal = sum(item.item.price * item.quantity for item in cart_items)
    tax = subtotal * TAX_PERCENT / 100
    total = subtotal + tax + DELIVERY_CHARGE

    return render(request, "checkout.html", {
        "cart_items": cart_items,
        "subtotal": subtotal,
        "tax": tax,
        "delivery": DELIVERY_CHARGE,
        "total": total
    })


# ===================== PLACE ORDER =====================
@login_required_message
def place_order(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name")
        address = request.POST.get("address")
        city = request.POST.get("city")
        pincode = request.POST.get("pincode")
        payment_method = request.POST.get("payment_method")

        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return JsonResponse({"status": "error", "message": "Cart is empty"})

        subtotal = sum(item.item.price * item.quantity for item in cart_items)
        tax = subtotal * TAX_PERCENT / 100
        total_amount = subtotal + tax + DELIVERY_CHARGE

        # Save temporary order info in session
        request.session["order_address"] = f"{full_name}, {address}, {city} - {pincode}"
        request.session["order_total"] = total_amount

        # ---------- CASH ON DELIVERY ----------
        if payment_method == "COD":
            for item in cart_items:
                Order.objects.create(
                    user=request.user,
                    item=item.item,
                    quantity=item.quantity,
                    price=item.item.price,
                    address=request.session["order_address"],
                    payment_mode="COD",
                    payment_status="PENDING"
                )
            cart_items.delete()
            # Return JSON for JS or redirect
            return JsonResponse({"status": "ok", "message": "COD order placed"})

        # ---------- ONLINE PAYMENT ----------
        elif payment_method == "ONLINE":
            client = razorpay.Client(
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
            )
            try:
                razorpay_order = client.order.create({
                    "amount": int(total_amount * 100),  # amount in paise
                    "currency": "INR",
                    "payment_capture": 1
                })
                return JsonResponse({
                    "status": "ok",
                    "razorpay_key": settings.RAZORPAY_KEY_ID,
                    "amount": int(total_amount * 100),
                    "razorpay_order_id": razorpay_order["id"]
                })
            except Exception as e:
                return JsonResponse({"status": "error", "message": str(e)})

    return JsonResponse({"status": "error", "message": "Invalid request"})


# ===================== PAYMENT SUCCESS =====================
@csrf_exempt
@login_required_message
def payment_success(request):
    if request.method == "POST":
        user = request.user
        cart_items = Cart.objects.filter(user=user)
        address = request.session.get("order_address", "")

        if not cart_items.exists():
            messages.error(request, "Your cart is empty.")
            return redirect("cart")

        razorpay_payment_id = request.POST.get("razorpay_payment_id")
        razorpay_order_id = request.POST.get("razorpay_order_id")
        razorpay_signature = request.POST.get("razorpay_signature")

        if razorpay_payment_id and razorpay_order_id and razorpay_signature:
            # Online payment
            client = razorpay.Client(
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
            )
            try:
                client.utility.verify_payment_signature({
                    "razorpay_payment_id": razorpay_payment_id,
                    "razorpay_order_id": razorpay_order_id,
                    "razorpay_signature": razorpay_signature
                })
                payment_mode = "ONLINE"
                payment_status = "PAID"
                messages.success(request, "Payment successful!")
            except razorpay.errors.SignatureVerificationError:
                payment_mode = "ONLINE"
                payment_status = "FAILED"
                messages.error(request, "Payment verification failed!")
                return redirect("cart")
        else:
            # COD case
            payment_mode = "COD"
            payment_status = "PENDING"
            messages.success(request, "Order placed successfully (COD)")

        # Save all cart items as orders
        for item in cart_items:
            Order.objects.create(
                user=user,
                item=item.item,
                quantity=item.quantity,
                price=item.item.price,
                address=address,
                payment_mode=payment_mode,
                payment_status=payment_status
            )

        # Clear cart and session
        cart_items.delete()
        request.session.pop("order_address", None)
        request.session.pop("order_total", None)

        return redirect("order_success")

    return redirect("cart")


# ===================== ORDER SUCCESS =====================
@login_required_message
def order_success(request):
    return render(request, "success.html")


# ===================== TABLE BOOKING =====================
@login_required_message
def book_table(request):
    if request.method == "POST":
        TableBooking.objects.create(
            user=request.user,
            name=request.POST["name"],
            phone=request.POST["phone"],
            date=request.POST["date"],
            time=request.POST["time"],
            persons=request.POST["persons"]
        )
        messages.success(request, "Table booked successfully")
        return redirect("index")

    return render(request, "book.html")
