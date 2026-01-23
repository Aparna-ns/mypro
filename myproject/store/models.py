from django.db import models
from django.contrib.auth.models import User

# ---------------- Menu Items ----------------
class MenuItem(models.Model):
    name = models.CharField(max_length=200)
    price = models.FloatField()  # FloatField allows decimal prices
    image = models.ImageField(upload_to="menu", blank=True, null=True)  # optional image

    def __str__(self):
        return self.name
    
# ------------------product -----------------
class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.FloatField()
    image = models.ImageField(upload_to='products/')

    def __str__(self):
        return self.name


# ---------------- Cart ----------------
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)  # cannot be negative

    def subtotal(self):
        """Return total price for this cart item."""
        return self.quantity * self.item.price

    def __str__(self):
        return f"{self.quantity} x {self.item.name} ({self.user.username})"


# ---------------- Table Booking ----------------
class TableBooking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    date = models.DateField()
    time = models.TimeField()
    persons = models.PositiveIntegerField()  # cannot be negative

    def __str__(self):
        return f"{self.name} - {self.date} {self.time} ({self.persons} persons)"

class Order(models.Model):
    PAYMENT_CHOICES = (
        ('COD', 'Cash On Delivery'),
        ('ONLINE', 'Online Payment'),
    )

    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    address = models.TextField()

    payment_mode = models.CharField(
        max_length=10,
        choices=PAYMENT_CHOICES,
        default='COD'          # ✅ DEFAULT
    )

    payment_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='PENDING'      # ✅ DEFAULT
    )

    created_at = models.DateTimeField(auto_now_add=True)
