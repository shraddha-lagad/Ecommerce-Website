"""
Forms for cart and product operations
"""
from django import forms
from .models import Product, CartItem


class AddToCartForm(forms.Form):
    """Form for adding items to cart without JavaScript"""
    product_id = forms.IntegerField(widget=forms.HiddenInput())
    quantity = forms.IntegerField(
        min_value=1,
        max_value=999,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'style': 'width: 80px;',
            'min': '1'
        })
    )
    
    def clean_product_id(self):
        """Validate that product exists"""
        product_id = self.cleaned_data.get('product_id')
        try:
            Product.objects.get(id=product_id, is_available=True)
        except Product.DoesNotExist:
            raise forms.ValidationError("Product not found or unavailable")
        return product_id
    
    def clean(self):
        """Validate quantity against stock"""
        cleaned_data = super().clean()
        product_id = cleaned_data.get('product_id')
        quantity = cleaned_data.get('quantity')
        
        if product_id and quantity:
            try:
                product = Product.objects.get(id=product_id)
                if product.stock < quantity:
                    raise forms.ValidationError(
                        f"Only {product.stock} items available in stock. You requested {quantity}."
                    )
            except Product.DoesNotExist:
                raise forms.ValidationError("Product not found")
        
        return cleaned_data
