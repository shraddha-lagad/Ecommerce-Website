"""
Custom social account adapter for django-allauth.
Handles Google OAuth authentication with the custom Account model.
"""
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.models import SocialAccount
from accounts.models import Account
from allauth.exceptions import ImmediateHttpResponse
from django.shortcuts import redirect
from django.contrib import messages


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom adapter to handle social authentication with Account model.
    
    Features:
    - Auto-generates username from email if not provided
    - Handles duplicate account prevention
    - Works with existing email/password authentication
    - Enforces Google email verification
    """
    
    def pre_social_login(self, request, sociallogin):
        """
        Called before social login is processed.
        Used to link social accounts with existing local accounts.
        Also validates email verification status for Google OAuth.
        """
        # Check email verification for Google OAuth
        if sociallogin.account.provider == 'google':
            self._validate_google_email_verification(request, sociallogin)
        
        # If user is already authenticated, link this social account
        if request.user.is_authenticated:
            sociallogin.connect(request, request.user)
        
        # Check if email already exists in Account model
        if sociallogin.is_existing:
            return
        
        # Try to find existing account by email
        try:
            email = sociallogin.account.extra_data.get('email')
            if email:
                existing_account = Account.objects.get(email=email)
                sociallogin.connect(request, existing_account)
        except Account.DoesNotExist:
            pass
    
    def _validate_google_email_verification(self, request, sociallogin):
        """
        Validate that the Google account email is verified.
        
        Google returns email_verified in the response:
        - True: Email is verified with Google account
        - False: Email not verified (e.g., newly added email)
        - Missing: Treat as unverified for security
        
        Args:
            request: The request object
            sociallogin: The social login object containing Google response data
            
        Raises:
            ImmediateHttpResponse: If email is not verified, redirects to login
        """
        extra_data = sociallogin.account.extra_data
        
        # Check if email_verified field exists and is True
        email_verified = extra_data.get('email_verified', False)
        
        if not email_verified:
            # Email is not verified - reject authentication
            user_email = extra_data.get('email', 'Unknown')
            
            # Log the authentication attempt
            print(f"[AUTH DENIED] Google OAuth rejected - unverified email: {user_email}")
            print(f"  email_verified flag: {email_verified}")
            print(f"  Extra data keys: {list(extra_data.keys())}")
            
            # Set error message in session
            messages.error(
                request,
                'Your Google email address is not verified. '
                'Please verify your email address with Google and try again.'
            )
            
            # Redirect to login page
            raise ImmediateHttpResponse(redirect('/login/'))
    
    def save_user(self, request, sociallogin, form=None):
        """
        Save the user and their social account.
        Customized to work with Account model.
        """
        user = sociallogin.user
        
        # Extract email and name from social account data
        email = sociallogin.account.extra_data.get('email', '')
        first_name = sociallogin.account.extra_data.get('given_name', '')
        last_name = sociallogin.account.extra_data.get('family_name', '')
        
        # Generate username from email (remove domain)
        # e.g., "john.doe@gmail.com" → "john.doe"
        if not user.username:
            username = email.split('@')[0] if email else first_name.lower()
            # Ensure username is unique
            base_username = username
            counter = 1
            while Account.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1
            user.username = username
        
        if not user.first_name:
            user.first_name = first_name or 'User'
        
        if not user.last_name:
            user.last_name = last_name or ''
        
        if not user.email:
            user.email = email
        
        # Ensure user is active (can login immediately)
        user.is_active = True
        
        # Save using the custom manager
        if isinstance(user, Account):
            # User is already an Account instance
            user.save()
        else:
            # Fallback: shouldn't happen, but handle it
            user.save()
        
        return user
    
    def populate_user(self, request, sociallogin, data):
        """
        Hook to populate user instance with social data.
        """
        user = super().populate_user(request, sociallogin, data)
        
        # Extract additional data from Google profile
        if 'given_name' in data:
            user.first_name = data['given_name']
        
        if 'family_name' in data:
            user.last_name = data['family_name']
        
        return user
