from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from django.urls import reverse

from django.http import JsonResponse
import json
import random
from decimal import Decimal

import razorpay
from .models import PasswordReset, Product, Payment, Cart, CartItem, Wishlist, category
from accounts.models import Account
from .forms import AddToCartForm
from django.views.decorators.http import require_POST,require_GET


  

    # Example amou
def home(request):
    # This will be protected by middleware
    products = Product.objects.all().filter(is_available=True)

    context = {
        'products': products
    }

    return render(request, 'index.html', context)


def shop(request):
    products = Product.objects.all()
    
    # Get category filter from URL parameter (lowercase slug)
    category_slug = request.GET.get('category', '').lower().strip()
    selected_category = None
    
    if category_slug:
        products = products.filter(category__slug=category_slug)
        try:
            selected_category = category.objects.get(slug=category_slug)
        except category.DoesNotExist:
            selected_category = None
    
    # Get all categories for sidebar
    categories = category.objects.all()

    return render(request, 'shop.html', {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
        'selected_category_slug': category_slug
    })


def product_detail(request):
    """Display product detail page"""
    product_id = request.GET.get('id')
    
    try:
        product = Product.objects.get(id=product_id, is_available=True)
    except Product.DoesNotExist:
        messages.error(request, 'Product not found')
        return redirect('shop')
    
    # Get related products from same category
    related_products = Product.objects.filter(
        category=product.category,
        is_available=True
    ).exclude(id=product_id)[:4]
    
    context = {
        'product': product,
        'related_products': related_products
    }
    
    return render(request, 'product-detail.html', context)


def product(request):
    return render(request, 'product.html')


def _product_catalog():
    products = Product.objects.filter(is_available=True)
    return [
        {
            'id': product.pk,
            'name': product.product_name,
            'price': float(product.discount_price or product.price),
            'oldPrice': float(product.price),
            'image': product.product_img.url if product.product_img else '',
        }
        for product in products
    ]


def cart(request):
    """Display user's shopping cart"""
    cart_items = []
    total_price = 0
    total_items = 0
    
    if request.user.is_authenticated:
        # Database cart for logged-in users
        try:
            user_cart = Cart.objects.get(user=request.user)
            cart_items = user_cart.items.all()
            total_price = user_cart.get_total_price()
            total_items = user_cart.get_total_items()
        except Cart.DoesNotExist:
            cart_items = []
            total_price = 0
            total_items = 0
            user_cart = None
    else:
        # Session-based cart for anonymous users
        user_cart = None
        if 'cart' in request.session:
            cart_data = request.session['cart']
            total_items = sum(cart_data.values())
            
            # Create temporary cart items list from session
            for product_id, quantity in cart_data.items():
                try:
                    product = Product.objects.get(id=product_id)
                    # Create a temporary object to hold cart item data
                    class TempCartItem:
                        pass
                    
                    item = TempCartItem()
                    item.product = product
                    item.quantity = quantity
                    item.get_subtotal = lambda p=product, q=quantity: float(p.get_price()) * q
                    
                    cart_items.append(item)
                    total_price += item.get_subtotal()
                except Product.DoesNotExist:
                    # Remove non-existent products from session
                    del request.session['cart'][product_id]
                    request.session.modified = True

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_items': total_items,
        'product_catalog': _product_catalog(),
        'cart': user_cart
    }
    
    return render(request, 'cart.html', context)


def checkout(request):
    """Display checkout page with cart items and user data"""
    # Ensure user is authenticated
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Get cart items
    cart_items = []
    total_price = 0
    
    try:
        user_cart = Cart.objects.get(user=request.user)
        cart_items = user_cart.items.select_related('product').all()
        total_price = user_cart.get_total_price()
    except Cart.DoesNotExist:
        cart_items = []
        total_price = 0
    
    # Prepare user data for prefilling form
    user_data = {
        'first_name': request.user.first_name or '',
        'last_name': request.user.last_name or '',
        'email': request.user.email or '',
    }
    
    # Try to get additional info from Account model if it exists
    try:
        account = Account.objects.get(user=request.user)
        if hasattr(account, 'phone'):
            user_data['phone'] = account.phone or ''
    except:
        pass
    
    context = {
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID,
        'cart_items': cart_items,
        'total_price': total_price,
        'cart_items_count': len(cart_items),
        'user_data': user_data
    }
    
    return render(request, 'checkout.html', context)


def payment(request):
    return render(request, 'payment.html')


def wishlist(request):
    """Display user's wishlist with backend rendering"""
    wishlist_items = []
    
    if request.user.is_authenticated:
        try:
            user_wishlist = Wishlist.objects.get(user=request.user)
            # Get all wishlist items with related products
            wishlist_items = user_wishlist.items.select_related('product').all()
        except Wishlist.DoesNotExist:
            wishlist_items = []
    
    context = {
        'product_catalog': _product_catalog(),
        'wishlist_items': wishlist_items,
        'is_authenticated': request.user.is_authenticated
    }
    
    return render(request, 'wishlist.html', context)


def orders(request):
    return render(request, 'orders.html')


def profile(request):
    return render(request, 'profile.html')


def registerview(request):
    # If user is already logged in, redirect to home
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':

        firstname = request.POST.get('firstName')
        lastname = request.POST.get('lastName')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirmPassword')

        user_data_has_error = False

        # Validate inputs
        if Account.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            user_data_has_error = True

        if Account.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already exists')
            user_data_has_error = True

        if not password or len(password) < 8:
            messages.error(
                request,
                'Password must be at least 8 characters long'
            )
            user_data_has_error = True

        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            user_data_has_error = True

        if not firstname or not lastname:
            messages.error(request, 'First name and last name are required')
            user_data_has_error = True

        if not user_data_has_error:
            try:
                # Use Account model with custom manager
                # Custom manager requires: first_name, last_name, username, email, password
                user = Account.objects.create_user(
                    first_name=firstname,
                    last_name=lastname,
                    username=username,
                    email=email,
                    password=password
                )

                messages.success(request, 'Registration successful! Please log in.')

                return redirect('login')
            except Exception as e:
                messages.error(request, f'Registration error: {str(e)}')
                return redirect('register')

        return redirect('register')

    return render(request, 'register.html')

import logging

logger = logging.getLogger(__name__)
def loginPage(request):
    
    # If user is already logged in, redirect to home
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            # Check if there's a 'next' parameter to redirect to
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')

        messages.error(request, 'Credentials not found')
        return redirect('login')

    return render(request, 'login.html')
    
   


def indexview(request):
    return render(request, 'index.html')


def logoutview(request):
    """
    Logout view - handles POST requests with CSRF token for security.
    Clears session and redirects to login page.
    Works with both email/password and Google OAuth authenticated users.
    """
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('login')
    
    # For GET requests (backward compatibility), also logout
    # but prefer POST for security
    logout(request)
    return redirect('login')


def resetpage(request):

    if request.method == 'POST':

        email = request.POST.get('email')

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if user is None:
            messages.error(
                request,
                f"The given email '{email}' was not found"
            )
            return redirect('resetpage')

        reset_obj = PasswordReset.objects.create(user=user)

        reset_link = request.build_absolute_uri(
            reverse(
                'passwordReset',
                args=[reset_obj.reset_id]
            )
        )

        email_subject = 'Password Reset'

        email_body = (
            f'Click the link to reset your password: {reset_link}'
        )

        email_message = EmailMessage(
            email_subject,
            email_body,
            settings.EMAIL_HOST_USER,
            [email],
        )

        email_message.send(fail_silently=False)

        print(f"Password reset link: {reset_link}")

        messages.success(
            request,
            'Password reset link sent to your email.'
        )

        return redirect('passwordResetSent')

    return render(request, 'reset.html')


def passwordResetSent(request):
    return render(request, 'password-reset-sent.html')


def passwordReset(request, reset_id):

    try:

        reset_obj = PasswordReset.objects.get(
            reset_id=reset_id
        )

        expiration_time = (
            reset_obj.created_at +
            timezone.timedelta(minutes=10)
        )

        if timezone.now() > expiration_time:

            messages.error(
                request,
                'Reset link has expired.'
            )

            reset_obj.delete()

            return redirect('resetpage')

    except PasswordReset.DoesNotExist:

        messages.error(
            request,
            'Invalid reset link.'
        )

        return redirect('resetpage')

    return render(
        request,
        'reset-password.html',
        {'reset_id': reset_id}
    )


def passwordResetConfirm(request, reset_id):

    try:

        password_reset_obj = PasswordReset.objects.get(
            reset_id=reset_id
        )

    except PasswordReset.DoesNotExist:

        messages.error(
            request,
            'Invalid reset id'
        )

        return redirect('resetpage')

    if request.method == 'POST':

        new_password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        password_have_error = False

        if not new_password or len(new_password) < 8:

            password_have_error = True

            messages.error(
                request,
                'Password must be at least 8 characters long'
            )

        if new_password != confirm_password:

            password_have_error = True

            messages.error(
                request,
                'New password and confirm password do not match'
            )

        expiration_time = (
            password_reset_obj.created_at +
            timezone.timedelta(minutes=10)
        )

        if timezone.now() > expiration_time:

            password_have_error = True

            messages.error(
                request,
                'Reset link has expired'
            )

            password_reset_obj.delete()

        if not password_have_error:

            user = password_reset_obj.user

            user.set_password(new_password)
            user.save()

            password_reset_obj.delete()

            messages.success(
                request,
                'Password updated. Please log in.'
            )

            return redirect('login')

        return redirect(
            'passwordReset',
            reset_id=reset_id
        )

    return render(
        request,
        'reset-password.html',
        {'reset_id': reset_id}
    )



# ═══════════════════════════════════════════════════════════════════════════
# ═════════════════════════ CART FUNCTIONS ═════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════

from .models import Cart, CartItem
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json

# @require_POST
def view_cart(request):
    """Display user's shopping cart"""
    cart_items = []
    total_price = 0
    total_items = 0
    
    if request.user.is_authenticated:
        # Database cart for logged-in users
        try:
            cart = Cart.objects.get(user=request.user)
            cart_items = cart.items.all()
            total_price = cart.get_total_price()
            total_items = cart.get_total_items()
        except Cart.DoesNotExist:
            cart_items = []
            total_price = 0
            total_items = 0
            cart = None
    else:
        # Session-based cart for anonymous users
        cart = None
        if 'cart' in request.session:
            cart_data = request.session['cart']
            total_items = sum(cart_data.values())
            
            # Create temporary cart items list from session
            for product_id, quantity in cart_data.items():
                try:
                    product = Product.objects.get(id=product_id)
                    # Create a temporary object to hold cart item data
                    class TempCartItem:
                        pass
                    
                    item = TempCartItem()
                    item.product = product
                    item.quantity = quantity
                    item.get_subtotal = lambda p=product, q=quantity: float(p.get_price()) * q
                    
                    cart_items.append(item)
                    total_price += item.get_subtotal()
                except Product.DoesNotExist:
                    # Remove non-existent products from session
                    del request.session['cart'][product_id]
                    request.session.modified = True

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_items': total_items,
        'product_catalog': _product_catalog(),
        'cart': cart
    }
    
    return render(request, 'cart.html', context)


@require_POST
def add_to_cart(request):
    """Add product to cart - supports both form submission and AJAX"""
    try:
        # Check if it's an AJAX request (JSON content-type)
        is_ajax = request.headers.get('content-type') == 'application/json'
        
        # Parse request data
        if is_ajax:
            try:
                data = json.loads(request.body)
                product_id = data.get('product_id')
                quantity = int(data.get('quantity', 1))
            except (json.JSONDecodeError, ValueError):
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid request data'
                }, status=400)
        else:
            form = AddToCartForm(request.POST)
            if not form.is_valid():
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, error)
                return redirect(request.META.get('HTTP_REFERER', 'shop'))
            
            product_id = form.cleaned_data['product_id']
            quantity = form.cleaned_data['quantity']
        
        # Validate product exists and is available
        try:
            product = Product.objects.get(id=product_id, is_available=True)
        except Product.DoesNotExist:
            error_msg = 'Product not found or not available'
            if is_ajax:
                return JsonResponse({'success': False, 'message': error_msg}, status=404)
            messages.error(request, error_msg)
            return redirect(request.META.get('HTTP_REFERER', 'shop'))
        
        # Check stock availability
        if product.stock < quantity:
            error_msg = f'Only {product.stock} items available in stock'
            if is_ajax:
                return JsonResponse({'success': False, 'message': error_msg}, status=400)
            messages.error(request, error_msg)
            return redirect(request.META.get('HTTP_REFERER', 'shop'))
        
        # Handle authenticated users - Database cart
        if request.user.is_authenticated:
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
                    error_msg = f'Only {product.stock} items available'
                    if is_ajax:
                        return JsonResponse({'success': False, 'message': error_msg}, status=400)
                    messages.error(request, error_msg)
                    return redirect(request.META.get('HTTP_REFERER', 'shop'))
                cart_item.save()
            
            cart_count = cart.get_total_items()
            cart_total = float(cart.get_total_price())
            success_msg = f'{product.product_name} added to cart'
            
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': success_msg,
                    'cart_count': cart_count,
                    'cart_total': cart_total
                })
            else:
                messages.success(request, success_msg)
                return redirect('view_cart')
        
        # Handle anonymous users - Session cart
        else:
            if 'cart' not in request.session:
                request.session['cart'] = {}
            
            cart_key = str(product_id)
            if cart_key in request.session['cart']:
                request.session['cart'][cart_key] += quantity
            else:
                request.session['cart'][cart_key] = quantity
            
            request.session.modified = True
            
            # Calculate totals for anonymous cart
            cart_count = sum(request.session['cart'].values())
            cart_total = 0
            for pid, qty in request.session['cart'].items():
                try:
                    p = Product.objects.get(id=pid)
                    cart_total += float(p.get_price()) * qty
                except Product.DoesNotExist:
                    pass
            
            success_msg = f'{product.product_name} added to cart'
            
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': success_msg,
                    'cart_count': cart_count,
                    'cart_total': cart_total
                })
            else:
                messages.success(request, success_msg)
                return redirect('view_cart')
    
    except Exception as e:
        error_msg = str(e)
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': error_msg
            }, status=500)
        else:
            messages.error(request, f'Error adding to cart: {error_msg}')
            return redirect(request.META.get('HTTP_REFERER', 'shop'))


@require_POST
def update_cart_item(request):
    """Update quantity of item in cart - supports both authenticated and anonymous users"""
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        quantity = int(data.get('quantity', 1))
        
        # Validate product exists
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Product not found'
            }, status=404)
        
        if quantity <= 0:
            # Remove item if quantity is 0 or less
            if request.user.is_authenticated:
                try:
                    cart = Cart.objects.get(user=request.user)
                    CartItem.objects.filter(cart=cart, product_id=product_id).delete()
                    cart_count = cart.get_total_items()
                    cart_total = float(cart.get_total_price())
                except Cart.DoesNotExist:
                    cart_count = 0
                    cart_total = 0
            else:
                session_cart = request.session.get('cart', {})
                if str(product_id) in session_cart:
                    del session_cart[str(product_id)]
                    request.session['cart'] = session_cart
                    request.session.modified = True
                cart_count = sum(session_cart.values())
                cart_total = sum(float(Product.objects.get(id=pid).get_price()) * qty 
                               for pid, qty in session_cart.items())
            
            return JsonResponse({
                'success': True,
                'message': 'Item removed from cart',
                'cart_count': cart_count,
                'cart_total': cart_total
            })
        
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart_item = CartItem.objects.get(
                    cart=cart,
                    product_id=product_id
                )
            except (Cart.DoesNotExist, CartItem.DoesNotExist):
                return JsonResponse({
                    'success': False,
                    'message': 'Item not found in cart'
                }, status=404)
            
            # Check stock
            if product.stock < quantity:
                return JsonResponse({
                    'success': False,
                    'message': f'Only {product.stock} items available'
                }, status=400)
            
            cart_item.quantity = quantity
            cart_item.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Cart updated',
                'cart_count': cart.get_total_items(),
                'cart_total': float(cart.get_total_price()),
                'item_subtotal': float(cart_item.get_subtotal())
            })
        else:
            # Handle session-based cart for anonymous users
            session_cart = request.session.get('cart', {})
            
            # Check stock
            if product.stock < quantity:
                return JsonResponse({
                    'success': False,
                    'message': f'Only {product.stock} items available'
                }, status=400)
            
            session_cart[str(product_id)] = quantity
            request.session['cart'] = session_cart
            request.session.modified = True
            
            cart_count = sum(session_cart.values())
            cart_total = sum(float(Product.objects.get(id=pid).get_price()) * qty 
                           for pid, qty in session_cart.items())
            item_subtotal = float(product.get_price()) * quantity
            
            return JsonResponse({
                'success': True,
                'message': 'Cart updated',
                'cart_count': cart_count,
                'cart_total': cart_total,
                'item_subtotal': item_subtotal
            })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except ValueError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid quantity'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@require_POST
def remove_from_cart(request):
    """Remove item from cart - supports both authenticated and anonymous users"""
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart_item = CartItem.objects.get(
                    cart=cart,
                    product_id=product_id
                )
            except (Cart.DoesNotExist, CartItem.DoesNotExist):
                return JsonResponse({
                    'success': False,
                    'message': 'Item not found in cart'
                }, status=404)
            
            product_name = cart_item.product.product_name
            cart_item.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'{product_name} removed from cart',
                'cart_count': cart.get_total_items(),
                'cart_total': float(cart.get_total_price())
            })
        else:
            # Handle session-based cart for anonymous users
            session_cart = request.session.get('cart', {})
            product_key = str(product_id)
            
            if product_key not in session_cart:
                return JsonResponse({
                    'success': False,
                    'message': 'Item not found in cart'
                }, status=404)
            
            product_name = Product.objects.get(id=product_id).product_name
            del session_cart[product_key]
            request.session['cart'] = session_cart
            request.session.modified = True
            
            cart_count = sum(session_cart.values())
            cart_total = sum(float(Product.objects.get(id=pid).get_price()) * qty 
                           for pid, qty in session_cart.items())
            
            return JsonResponse({
                'success': True,
                'message': f'{product_name} removed from cart',
                'cart_count': cart_count,
                'cart_total': cart_total
            })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except Product.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Product not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


def get_cart_info(request):
    """Get cart information (AJAX endpoint) - supports both logged-in and anonymous users"""
    try:
        items_data = []
        total_price = 0
        total_items = 0
        
        # Check if user is authenticated
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart_items = cart.items.all()
                
                items_data = [{
                    'id': item.product.id,
                    'product_name': item.product.product_name,
                    'price': float(item.product.get_price()),
                    'quantity': item.quantity,
                    'subtotal': float(item.get_subtotal()),
                    'product_img': item.product.product_img.url if item.product.product_img else ''
                } for item in cart_items]
                
                total_price = float(cart.get_total_price())
                total_items = cart.get_total_items()
            except Cart.DoesNotExist:
                pass
        else:
            # Handle session-based cart for anonymous users
            session_cart = request.session.get('cart', {})
            if session_cart:
                from .models import Product
                for product_id, quantity in session_cart.items():
                    try:
                        product = Product.objects.get(id=product_id)
                        subtotal = float(product.get_price()) * quantity
                        total_price += subtotal
                        total_items += quantity
                        
                        items_data.append({
                            'id': product.id,
                            'product_name': product.product_name,
                            'price': float(product.get_price()),
                            'quantity': quantity,
                            'subtotal': subtotal,
                            'product_img': product.product_img.url if product.product_img else ''
                        })
                    except Product.DoesNotExist:
                        pass
        
        return JsonResponse({
            'success': True,
            'items': items_data,
            'total_items': total_items,
            'cart_count': total_items,
            'total_price': total_price,
            'cart_total': total_price
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


# @login_required  # TEMPORARILY DISABLED - uncomment to enable login requirement
@require_POST
@require_POST
def clear_cart(request):
    """Clear entire cart - supports both authenticated and anonymous users"""
    try:
        if request.user.is_authenticated:
            cart = Cart.objects.get(user=request.user)
            cart.items.all().delete()
            
            return JsonResponse({
                'success': True,
                'message': 'Cart cleared',
                'cart_count': 0,
                'cart_total': 0
            })
        else:
            # Clear session-based cart for anonymous users
            if 'cart' in request.session:
                del request.session['cart']
                request.session.modified = True
            
            return JsonResponse({
                'success': True,
                'message': 'Cart cleared',
                'cart_count': 0,
                'cart_total': 0
            })
    
    except Cart.DoesNotExist:
        return JsonResponse({
            'success': True,
            'message': 'Cart already empty',
            'cart_count': 0,
            'cart_total': 0
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


# ─────────────── Razorpay Payment Views ─────────────────────────────────

@require_POST
def create_razorpay_order(request):
    """Create Razorpay order from cart"""
    try:
        data = json.loads(request.body)
        amount = float(data.get('amount', 0))
        currency = data.get('currency', 'INR')
        
        # Generate receipt with user ID or session ID
        if request.user.is_authenticated:
            receipt = data.get('receipt', f'receipt_{request.user.id}_{timezone.now().timestamp()}')
        else:
            receipt = data.get('receipt', f'receipt_anon_{timezone.now().timestamp()}')
        
        if amount <= 0:
            return JsonResponse({
                'success': False,
                'message': 'Invalid amount'
            }, status=400)
        
        # Initialize Razorpay client
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        
        # Create order
        razorpay_order = client.order.create({
            'amount': int(amount * 100),  # Convert to paise
            'currency': currency,
            'receipt': receipt
        })
        
        return JsonResponse({
            'success': True,
            'order_id': razorpay_order['id'],
            'amount': amount,
            'currency': currency
        })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error creating order: {str(e)}'
        }, status=500)


@require_POST
def verify_razorpay_payment(request):
    """Verify Razorpay payment and create order - supports both authenticated and anonymous users"""
    try:
        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id')
        razorpay_signature = request.POST.get('razorpay_signature')
        
        # Get shipping details
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        full_name = f"{first_name} {last_name}".strip() or request.POST.get('full_name', '')
        email = request.POST.get('email', '')
        phone = request.POST.get('phone', '')
        street_address = request.POST.get('street_address', '')
        city = request.POST.get('city', '')
        state = request.POST.get('state', '')
        postal_code = request.POST.get('postal_code', '')
        country = request.POST.get('country', 'India')
        
        if not all([razorpay_payment_id, razorpay_order_id, razorpay_signature]):
            return JsonResponse({
                'success': False,
                'message': 'Missing payment details'
            }, status=400)
        
        # Verify signature
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        
        try:
            client.utility.verify_payment_signature({
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            })
        except razorpay.exceptions.SignatureVerificationError:
            return JsonResponse({
                'success': False,
                'message': 'Payment verification failed - Invalid signature'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Signature verification error: {str(e)}'
            }, status=400)
        
        # Get cart and items
        cart_items = []
        total_amount = Decimal('0')
        shipping_cost = Decimal(request.POST.get('shipping_cost', '0'))
        coupon_discount = Decimal(request.POST.get('coupon_discount', '0'))
        
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart_items = list(cart.items.select_related('product').all())
                total_amount = Decimal(str(cart.get_total_price()))
            except Cart.DoesNotExist:
                pass
        else:
            # Handle session-based cart for anonymous users
            session_cart = request.session.get('cart', {})
            if session_cart:
                for product_id, quantity in session_cart.items():
                    try:
                        product = Product.objects.get(id=product_id)
                        total_amount += Decimal(str(product.get_price())) * Decimal(str(quantity))
                    except Product.DoesNotExist:
                        pass
        
        # Calculate totals
        subtotal_after_discount = total_amount - coupon_discount
        tax = subtotal_after_discount * Decimal('0.18')
        final_amount = subtotal_after_discount + shipping_cost + tax
        
        # Create payment record
        payment = Payment.objects.create(
            user=request.user if request.user.is_authenticated else None,
            razorpay_order_id=razorpay_order_id,
            razorpay_payment_id=razorpay_payment_id,
            razorpay_signature=razorpay_signature,
            amount=final_amount,
            status='paid',
            payment_method='razorpay',
            shipping_name=full_name,
            shipping_email=email,
            shipping_phone=phone,
            shipping_address=street_address,
            shipping_city=city,
            shipping_state=state,
            shipping_postal_code=postal_code,
            shipping_country=country
        )
        
        # Create Order record (if Order model exists)
        try:
            from .models import Order, OrderItem, ShippingMethod
            
            # Get selected shipping method (or use default)
            shipping_method_id = request.POST.get('shipping_method_id')
            shipping_method = None
            if shipping_method_id:
                try:
                    shipping_method = ShippingMethod.objects.get(id=shipping_method_id)
                except ShippingMethod.DoesNotExist:
                    pass
            
            # Create order
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                payment=payment,
                subtotal=total_amount,
                coupon_discount=coupon_discount,
                shipping_cost=shipping_cost,
                tax=tax,
                total_amount=final_amount,
                shipping_name=full_name,
                shipping_email=email,
                shipping_phone=phone,
                shipping_address=street_address,
                shipping_city=city,
                shipping_state=state,
                shipping_postal_code=postal_code,
                shipping_country=country,
                shipping_method=shipping_method,
                status='confirmed'
            )
            
            # Create order items and decrease stock
            for cart_item in cart_items:
                product = cart_item.product
                quantity = cart_item.quantity
                
                # Create order item
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.get_price()
                )
                
                # Decrease stock
                if product.stock >= quantity:
                    product.stock -= quantity
                    product.save()
            
            order_id = order.id
        except ImportError:
            # Order model not available, use payment ID as fallback
            order_id = payment.id
        
        # Clear cart after successful payment
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart.items.all().delete()
            except Cart.DoesNotExist:
                pass
        else:
            # Clear session cart for anonymous users
            if 'cart' in request.session:
                del request.session['cart']
                request.session.modified = True
        
        return JsonResponse({
            'success': True,
            'message': 'Payment successful',
            'order_id': order_id,
            'payment_id': razorpay_payment_id
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error processing payment: {str(e)}'
        }, status=500)


def order_success(request):
    """Display order success page"""
    order_id = request.GET.get('order_id')
    
    try:
        payment = Payment.objects.get(id=order_id, user=request.user)
        context = {
            'payment': payment,
            'order_id': order_id
        }
        return render(request, 'order_success.html', context)
    except Payment.DoesNotExist:
        return redirect('home')


# ─────────────── UPI Deep Link Payment ──────────────────────────────────

@require_POST
def create_upi_deeplink(request):
    """Create UPI deep link for PhonePay or Google Pay payments"""
    try:
        data = json.loads(request.body)
        amount = float(data.get('amount', 0))
        payment_method = data.get('payment_method', 'upi')
        
        if amount <= 0:
            return JsonResponse({
                'success': False,
                'message': 'Invalid amount'
            }, status=400)
        
        # Generate unique transaction ID
        transaction_id = f"TXN_{timezone.now().timestamp()}_{random.randint(1000, 9999)}"
        
        # Merchant UPI ID (you should replace this with your actual UPI ID)
        merchant_upi = "merchant@upi"  # Replace with your actual UPI ID
        
        # Create UPI deep link
        # Format: upi://pay?pa=<upi_id>&pn=<name>&am=<amount>&tn=<description>&tr=<transaction_id>
        upi_link = f"upi://pay?pa={merchant_upi}&pn=GirlsAuraa&am={amount}&tn=Purchase%20Order&tr={transaction_id}"
        
        # For PhonePe: phonepe://pay with same parameters
        phonepe_link = f"phonepe://pay?pa={merchant_upi}&pn=GirlsAuraa&am={amount}&tn=Purchase%20Order&tr={transaction_id}"
        
        # For Google Pay: googlepay://upi/pay with same parameters
        googlepay_link = f"googlepay://upi/pay?pa={merchant_upi}&pn=GirlsAuraa&am={amount}&tn=Purchase%20Order&tr={transaction_id}"
        
        return JsonResponse({
            'success': True,
            'upi_link': upi_link,
            'phonepe_link': phonepe_link,
            'googlepay_link': googlepay_link,
            'transaction_id': transaction_id,
            'payment_method': payment_method
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error creating UPI link: {str(e)}'
        }, status=500)


@require_POST
def handle_upi_payment_webhook(request):
    """Handle UPI payment webhook from payment gateway"""
    try:
        # This would be called by payment gateway webhook
        data = request.POST
        transaction_id = data.get('transaction_id')
        status = data.get('status')  # 'success' or 'failed'
        
        if status == 'success':
            return JsonResponse({
                'success': True,
                'message': 'UPI payment successful'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'UPI payment failed'
            }, status=400)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error processing UPI webhook: {str(e)}'
        }, status=500)

  


def get_wishlist_count(request):
    """Get wishlist count (client-side stored in localStorage, but API returns 0 for now)"""
    # Wishlist is stored in localStorage on client side
    # This endpoint is for future integration with server-side wishlist storage
    try:
        # For now, return 0 since wishlist is client-side
        # In the future, you can implement server-side wishlist storage
        return JsonResponse({
            'count': 0,  # Client will manage this from localStorage
            'success': True
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


# ─────────────── NEW CHECKOUT ENDPOINTS ───────────────────────────────────

@require_GET
def get_shipping_methods(request):
    """Get available shipping methods"""
    try:
        from .models import ShippingMethod
        
        methods = ShippingMethod.objects.filter(is_active=True)
        
        shipping_methods = [
            {
                'id': method.id,
                'name': method.name,
                'code': method.code,
                'description': f"{method.min_delivery_days}-{method.max_delivery_days} business days",
                'cost': float(method.cost),
                'days': f"{method.min_delivery_days}-{method.max_delivery_days}"
            }
            for method in methods
        ]
        
        return JsonResponse({
            'success': True,
            'methods': shipping_methods
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@require_POST
def apply_coupon(request):
    """Apply coupon code and get discount"""
    try:
        from .models import Coupon
        from django.utils import timezone
        
        data = json.loads(request.body)
        code = data.get('code', '').strip().upper()
        
        if not code:
            return JsonResponse({
                'success': False,
                'message': 'Please enter a coupon code'
            }, status=400)
        
        # Find coupon
        try:
            coupon = Coupon.objects.get(code=code)
        except Coupon.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Invalid coupon code'
            }, status=404)
        
        # Check if coupon is valid
        if not coupon.is_valid():
            if coupon.expiry_date and timezone.now() > coupon.expiry_date:
                return JsonResponse({
                    'success': False,
                    'message': 'This coupon has expired'
                }, status=400)
            elif coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
                return JsonResponse({
                    'success': False,
                    'message': 'This coupon has reached its usage limit'
                }, status=400)
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'This coupon is not active'
                }, status=400)
        
        # Get cart total for discount calculation
        cart_total = 0
        if request.user.is_authenticated:
            try:
                cart = Cart.objects.get(user=request.user)
                cart_total = float(cart.get_total_price())
            except Cart.DoesNotExist:
                pass
        
        # Check minimum order amount
        if cart_total < float(coupon.min_order_amount):
            return JsonResponse({
                'success': False,
                'message': f'Minimum order amount of ₹{coupon.min_order_amount} required'
            }, status=400)
        
        # Calculate discount
        discount = coupon.apply_discount(Decimal(str(cart_total)))
        
        return JsonResponse({
            'success': True,
            'code': coupon.code,
            'discount': float(discount),
            'discount_type': coupon.discount_type,
            'message': f'Coupon {code} applied successfully!'
        })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error applying coupon: {str(e)}'
        }, status=500)
