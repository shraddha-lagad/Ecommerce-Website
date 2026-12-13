from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.contrib.auth.decorators import login_required

from .views import (
    home, shop, product, product_detail, cart, checkout, payment, wishlist, orders, profile,
    passwordResetConfirm, passwordResetSent, registerview, loginPage,
    resetpage, indexview, logoutview, passwordReset,
    view_cart, create_razorpay_order, verify_razorpay_payment,
    order_success, create_upi_deeplink, handle_upi_payment_webhook,
    get_shipping_methods, apply_coupon, get_cart_info
)
from .api_views import (
    RegisterApiView,
    profile_api,
    admin_only_api,
    user_only_api,
    users_list_api,
    products_list,
    CartViewSet,
    WishlistViewSet,
)

# DRF Router for ViewSets
router = DefaultRouter()
router.register(r'cart', CartViewSet, basename='api-cart')
router.register(r'wishlist', WishlistViewSet, basename='api-wishlist')

urlpatterns = [
    # ──── MAIN PAGES ────────────────────────────────────────────────────
   path('', login_required(home), name='home'),
    path('shop/', shop, name='shop'),
    path('product/', product, name='product'),
    path('product-detail/', product_detail, name='product_detail'),
    path('cart/', cart, name='cart'),
    path('checkout/', checkout, name='checkout'),
    path('payment/', payment, name='payment'),
    path('wishlist/', wishlist, name='wishlist'),
    path('orders/', orders, name='orders'),
    path('profile/', profile, name='profile'),
    path('register/', registerview, name='register'),
    path('login/', loginPage, name='login'),
    path('reset/', resetpage, name='reset'),
    path('index/', indexview, name='mainpage'),
    path('logout/', logoutview, name='logout'),
    path('resetpage/', resetpage, name='resetpage'),
    path('passwordreset/<str:reset_id>/', passwordReset, name='passwordReset'),
    path('passwordresetconfirm/<str:reset_id>/', passwordResetConfirm, name='passwordResetConfirm'),
    path('passwordresetsent/', passwordResetSent, name='passwordResetSent'),
    path('cart/view/', view_cart, name='view_cart'),

    # ──── RAZORPAY PAYMENT ENDPOINTS ────────────────────────────────────
    path('api/payment/create-order/', create_razorpay_order, name='create_razorpay_order'),
    path('api/payment/verify/', verify_razorpay_payment, name='verify_razorpay_payment'),
    path('order-success/', order_success, name='order_success'),

    # ──── CHECKOUT ENDPOINTS ────────────────────────────────────────────
    path('api/checkout/shipping-methods/', get_shipping_methods, name='get_shipping_methods'),
    path('api/checkout/apply-coupon/', apply_coupon, name='apply_coupon'),
    path('api/cart/info/', get_cart_info, name='get_cart_info'),
   
    # ──── UPI PAYMENT ENDPOINTS ─────────────────────────────────────────
    path('api/payment/upi-deeplink/', create_upi_deeplink, name='create_upi_deeplink'),
    path('api/payment/upi-webhook/', handle_upi_payment_webhook, name='handle_upi_payment_webhook'),


    # ──── DRF ROUTER ENDPOINTS ──────────────────────────────────────────
    path('api/v1/', include(router.urls)),

    # ──── LEGACY API ENDPOINTS ─────────────────────────────────────────
    # For backward compatibility with existing code
    path('api/register/', RegisterApiView.as_view(), name='api_register'),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/profile/', profile_api, name='api_profile'),
    path('api/admin-data/', admin_only_api, name='api_admin_data'),
    path('api/user-data/', user_only_api, name='api_user_data'),
    path('api/users/', users_list_api, name='api_users_list'),
    path('api/products/', products_list, name='api_products_list'),
]
