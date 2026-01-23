from django.contrib import admin
from django.utils.html import format_html
from .models import MenuItem, Cart

# Register MenuItem so you can add products
@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'price', 'image_tag')  # added image_tag column
    search_fields = ('name',)

    def image_tag(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "-"
    image_tag.short_description = 'Image'  # column name in admin

# Register Cart to see user orders
@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'item', 'quantity')
    list_filter = ('user',)
