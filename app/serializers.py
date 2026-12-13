from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Product, Cart, CartItem, Wishlist, WishlistItem



User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'is_staff')



class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'first_name', 'last_name')

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email'),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )
        return user


# ─────────────── PRODUCT SERIALIZER ──────────────────────────────────────
class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.category_name', read_only=True)
    
    class Meta:
        model = Product
        fields = ('id', 'product_name', 'slug', 'price', 'discount_price', 'stock', 
                  'product_img', 'category', 'category_name', 'is_available')


# ─────────────── CART ITEM SERIALIZER ────────────────────────────────────
class CartItemSerializer(serializers.ModelSerializer):
    product_detail = ProductSerializer(source='product', read_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = CartItem
        fields = ('id', 'product', 'product_detail', 'quantity', 'subtotal', 'added_at')
        read_only_fields = ('id', 'added_at')
    
    def get_subtotal(self, obj):
        """Calculate subtotal for cart item"""
        return float(obj.get_subtotal())


# ─────────────── CART SERIALIZER ────────────────────────────────────────
class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    
    class Meta:
        model = Cart
        fields = ('id', 'user', 'items', 'total_price', 'total_items', 'created_at', 'updated_at')
        read_only_fields = ('id', 'user', 'created_at', 'updated_at')
    
    def get_total_price(self, obj):
        """Get total price of cart"""
        return float(obj.get_total_price())
    
    def get_total_items(self, obj):
        """Get total items in cart"""
        return obj.get_total_items()


# ─────────────── ADD TO CART SERIALIZER ─────────────────────────────────
class AddToCartSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=True)
    quantity = serializers.IntegerField(required=True, min_value=1)
    
    def validate_product_id(self, value):
        """Validate product exists and is available"""
        try:
            product = Product.objects.get(id=value, is_available=True)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        return value
    
    def validate(self, data):
        """Validate stock availability"""
        product = Product.objects.get(id=data['product_id'])
        if product.stock < data['quantity']:
            raise serializers.ValidationError(
                f"Only {product.stock} items available in stock"
            )
        return data


# ─────────────── UPDATE CART ITEM SERIALIZER ────────────────────────────
class UpdateCartItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=True)
    quantity = serializers.IntegerField(required=True, min_value=0)
    
    def validate_product_id(self, value):
        """Validate product exists"""
        try:
            Product.objects.get(id=value)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found")
        return value
    
    def validate(self, data):
        """Validate stock availability"""
        if data['quantity'] > 0:
            product = Product.objects.get(id=data['product_id'])
            if product.stock < data['quantity']:
                raise serializers.ValidationError(
                    f"Only {product.stock} items available in stock"
                )
        return data


# ─────────────── WISHLIST ITEM SERIALIZER ───────────────────────────────
class WishlistItemSerializer(serializers.ModelSerializer):
    product_detail = ProductSerializer(source='product', read_only=True)
    
    class Meta:
        model = WishlistItem
        fields = ('id', 'product', 'product_detail', 'added_at')
        read_only_fields = ('id', 'added_at')


# ─────────────── WISHLIST SERIALIZER ────────────────────────────────────
class WishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemSerializer(many=True, read_only=True)
    total_items = serializers.SerializerMethodField()
    
    class Meta:
        model = Wishlist
        fields = ('id', 'user', 'items', 'total_items', 'created_at', 'updated_at')
        read_only_fields = ('id', 'user', 'created_at', 'updated_at')
    
    def get_total_items(self, obj):
        """Get total items in wishlist"""
        return obj.get_total_items()


# ─────────────── TOGGLE WISHLIST SERIALIZER ─────────────────────────────
class ToggleWishlistSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=True)
    
    def validate_product_id(self, value):
        """Validate product exists"""
        try:
            Product.objects.get(id=value)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found")
        return value


