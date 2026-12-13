"""
Custom authentication backend for Account model.
Allows authentication using either email or username.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

Account = get_user_model()


class EmailOrUsernameModelBackend(ModelBackend):
    """
    Custom authentication backend that authenticates using either email or username.
    
    This backend attempts to authenticate using:
    1. Username (if 'username' parameter is provided)
    2. Email (if the provided username looks like an email)
    
    Falls back to the standard ModelBackend if neither works.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Authenticate using either username or email.
        
        Args:
            request: The HTTP request object
            username: Can be either a username or email address
            password: The user's password
            **kwargs: Additional keyword arguments
            
        Returns:
            Account object if authentication is successful, None otherwise
        """
        try:
            # First, try to find user by username
            user = Account.objects.get(username=username)
        except Account.DoesNotExist:
            # If not found by username, try email
            try:
                user = Account.objects.get(email=username)
            except Account.DoesNotExist:
                # User doesn't exist
                return None
        
        # Check password
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        
        return None
    
    def get_user(self, user_id):
        """Get user by ID."""
        try:
            return Account.objects.get(pk=user_id)
        except Account.DoesNotExist:
            return None
