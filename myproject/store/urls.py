from django.urls import path
from . import views

urlpatterns = [
    # Home & Authentication
    path("", views.index, name="index"),
    path("login/", views.login_user, name="login"),
    path("logout/", views.logout_user, name="logout"),
    path("register/", views.register, name="register"),

    # Menu & Cart
    path("menu/", views.menu, name="menu"),
    path("add-to-cart/<int:id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/", views.cart, name="cart"),
    path("cart/increase/<int:cart_id>/", views.increase_quantity, name="increase_quantity"),
    path("cart/decrease/<int:cart_id>/", views.decrease_quantity, name="decrease_quantity"),
    path("cart/remove/<int:cart_id>/", views.remove_item, name="remove_item"),

    # Booking & Payment
    path("book/", views.book_table, name="book"),
    path("payment/", views.place_order, name="payment"),

    # About page
    path("about/", views.about, name="about"),
    #path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('checkout/', views.check_out, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path("success/", views.order_success, name="order_success"),
    path("payment-success/", views.payment_success, name="payment_success"),


]
