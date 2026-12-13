"""
Authentication middleware to enforce login-first behavior.
Redirects unauthenticated users to login page, except for whitelisted URLs.
"""
from django.shortcuts import redirect
from django.urls import resolve
from django.urls.exceptions import Resolver404


class AuthenticationMiddleware:
    """
    Middleware that enforces authentication for most views.
    Unauthenticated users are redirected to login page.
    
    Whitelisted URLs (accessible without login):
    - login, register, password reset pages
    - static files, media files
    - API endpoints for registration
    """
    
    # URLs that don't require authentication
    WHITELIST = [
        # 'home',
        # 'shop',
        'product',
        'product_detail',
        'login',
        'register',
        'resetpage',
        'passwordReset',
        'passwordResetConfirm',
        'passwordResetSent',
        'api_register',
        'token_obtain_pair',
        'token_refresh',
        # AllAuth OAuth URLs
        'socialaccount_callback',
        'account_login',
        'account_signup',
        'account_logout',
        'socialaccount_login_error',
        'google_login',
        'google_callback',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Skip middleware for static files and media
        if request.path.startswith('/static/') or request.path.startswith('/media/'):
            return self.get_response(request)
        
        # Skip AllAuth URLs entirely - they handle their own authentication
        if request.path.startswith('/accounts/'):
            return self.get_response(request)
        
        # Skip all API endpoints - DRF handles authentication via permission classes
        if request.path.startswith('/api/'):
            return self.get_response(request)
        
        # Get the URL name for the current request
        try:
            url_name = resolve(request.path).url_name
        except Resolver404:
            # If URL doesn't resolve, let it pass through
            return self.get_response(request)
        
        # Check if user is authenticated
        if not request.user.is_authenticated:
            # Check if current URL is in whitelist
            if url_name not in self.WHITELIST:
                # Redirect to login with 'next' parameter to return after login
                return redirect(f'/login/?next={request.path}')
        
        response = self.get_response(request)
        return response
