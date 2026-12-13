from django.contrib import admin
from django.contrib.auth.models import User
from .models import category,Product,Payment

# Register your models here.


# admin.site.register(PasswordReset)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('category_name',)}
    list_display = ('category_name', 'slug')
admin.site.register(category)
class ProductAdmin(admin.ModelAdmin):
    list_display=('product_name','stock','price''created_at','updated_at','category')
    prepopulated_fields={'slug': ('product_name')}
admin.site.register(Product)
admin.site.register(Payment)