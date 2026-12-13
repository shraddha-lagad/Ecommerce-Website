from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from .serializers import (
    UserSerializer, RegisterSerializer, CartSerializer, CartItemSerializer,
    AddToCartSerializer, UpdateCartItemSerializer, WishlistSerializer,
    WishlistItemSerializer, ToggleWishlistSerializer, ProductSerializer
)
from .permissions import IsAdminUser, IsRegularUser
from .models import Cart, CartItem, Product, Wishlist, WishlistItem

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

User = get_user_model()

class RegisterApiView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def profile_api(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminUser])
def admin_only_api(request):
    return Response({'detail': 'This data is visible only to admin users.'}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsRegularUser])
def user_only_api(request):
    return Response({'detail': 'This data is visible only to regular users.'}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminUser])
def users_list_api(request):
    users = User.objects.all().order_by('id')
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


# ─────────────── CART VIEWSET ───────────────────────────────────────────
class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Get user's cart"""
        cart, created = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def add_item(self, request):
        """Add item to cart"""
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        product = Product.objects.get(id=serializer.validated_data['product_id'])
        quantity = serializer.validated_data['quantity']
        
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not item_created:
            cart_item.quantity += quantity
            if cart_item.quantity > product.stock:
                cart_item.quantity -= quantity
                raise ValidationError(f"Only {product.stock} items available")
            cart_item.save()
        
        return Response({
            'success': True,
            'message': f'{product.product_name} added to cart',
            'cart_count': cart.get_total_items(),
            'cart_total': float(cart.get_total_price())
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'])
    def update_item(self, request):
        """Update cart item quantity"""
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']
        
        cart = get_object_or_404(Cart, user=request.user)
        
        if quantity == 0:
            CartItem.objects.filter(cart=cart, product_id=product_id).delete()
            message = 'Item removed from cart'
        else:
            cart_item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
            cart_item.quantity = quantity
            cart_item.save()
            message = 'Cart updated'
        
        return Response({
            'success': True,
            'message': message,
            'cart_count': cart.get_total_items(),
            'cart_total': float(cart.get_total_price())
        })
    
    @action(detail=False, methods=['post'])
    def remove_item(self, request):
        """Remove item from cart"""
        product_id = request.data.get('product_id')
        if not product_id:
            raise ValidationError("product_id is required")
        
        cart = get_object_or_404(Cart, user=request.user)
        cart_item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
        product_name = cart_item.product.product_name
        cart_item.delete()
        
        return Response({
            'success': True,
            'message': f'{product_name} removed from cart',
            'cart_count': cart.get_total_items(),
            'cart_total': float(cart.get_total_price())
        })
    
    @action(detail=False, methods=['post'])
    def clear(self, request):
        """Clear entire cart"""
        cart = get_object_or_404(Cart, user=request.user)
        cart.items.all().delete()
        
        return Response({
            'success': True,
            'message': 'Cart cleared',
            'cart_count': 0,
            'cart_total': 0
        })
    
    @action(detail=False, methods=['get'])
    def count(self, request):
        """Get cart item count"""
        cart, created = Cart.objects.get_or_create(user=request.user)
        return Response({
            'cart_count': cart.get_total_items(),
            'cart_total': float(cart.get_total_price())
        })


# ─────────────── WISHLIST VIEWSET ───────────────────────────────────────
# ─────────────── PRODUCTS API ───────────────────────────────────────────
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def products_list(request):
    """
    Get list of products with optional category filtering.
    Query params:
    - category: comma-separated category slugs (e.g., 'saree,skincare')
    - search: search term for product name
    - sort: 'price_asc', 'price_desc', 'rating'
    - max_price: maximum price filter
    """
    products = Product.objects.filter(is_available=True).select_related('category')
    
    # Category filtering
    category_param = request.query_params.get('category', '').strip()
    if category_param:
        categories = [cat.strip() for cat in category_param.split(',') if cat.strip()]
        if categories:
            products = products.filter(category__slug__in=categories)
    
    # Search filtering
    search_term = request.query_params.get('search', '').strip()
    if search_term:
        products = products.filter(product_name__icontains=search_term)
    
    # Price filtering
    max_price = request.query_params.get('max_price')
    if max_price:
        try:
            max_price = float(max_price)
            products = products.filter(price__lte=max_price)
        except (ValueError, TypeError):
            pass
    
    # Sorting
    sort_by = request.query_params.get('sort', 'popular')
    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'rating':
        products = products.order_by('-id')  # Placeholder - would need rating field
    
    serializer = ProductSerializer(products, many=True)
    return Response({
        'count': len(serializer.data),
        'results': serializer.data
    })


class WishlistViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Get user's wishlist"""
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        serializer = WishlistSerializer(wishlist)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def toggle(self, request):
        """Toggle product in wishlist"""
        serializer = ToggleWishlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        product_id = serializer.validated_data['product_id']
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        product = Product.objects.get(id=product_id)
        
        wishlist_item = WishlistItem.objects.filter(
            wishlist=wishlist,
            product_id=product_id
        ).first()
        
        if wishlist_item:
            wishlist_item.delete()
            is_in_wishlist = False
            message = f'{product.product_name} removed from wishlist'
        else:
            WishlistItem.objects.create(wishlist=wishlist, product=product)
            is_in_wishlist = True
            message = f'{product.product_name} added to wishlist'
        
        return Response({
            'success': True,
            'message': message,
            'is_in_wishlist': is_in_wishlist,
            'wishlist_count': wishlist.get_total_items()
        })
    
    @action(detail=False, methods=['get'])
    def count(self, request):
        """Get wishlist item count"""
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        return Response({
            'wishlist_count': wishlist.get_total_items()
        })
    
    @action(detail=False, methods=['get'])
    def check_product(self, request):
        """Check if product is in wishlist"""
        product_id = request.query_params.get('product_id')
        if not product_id:
            raise ValidationError("product_id query parameter is required")
        
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        is_in_wishlist = WishlistItem.objects.filter(
            wishlist=wishlist,
            product_id=product_id
        ).exists()
        
        return Response({
            'product_id': product_id,
            'is_in_wishlist': is_in_wishlist
        })


