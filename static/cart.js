// ─────────────── Cart Management Functions ───────────────────────────────
// Complete cart operations with badge updates

const csrftoken = () => {
    // First try meta tag
    const token = document.querySelector('meta[name="csrf-token"]');
    if (token) {
        return token.getAttribute('content');
    }
    
    // Then try form field
    const tokenElement = document.querySelector('[name=csrfmiddlewaretoken]');
    if (tokenElement) {
        return tokenElement.value;
    }
    
    // Finally try cookies
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
};

function showNotice(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999; min-width: 300px; border-radius: 8px; padding: 16px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 4000);
}

// ──────────────── Add to Cart ────────────────────────────────────────────
function addToCart(productId, qty = 1, size = '') {
    const payload = {
        product_id: productId,
        quantity: qty
    };

    fetch('/api/v1/cart/add_item/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken()
        },
        body: JSON.stringify(payload),
        credentials: 'include'  // Include cookies for session authentication
    })
    .then(response => {
        if (response.status === 401) {
            showNotice('Please login to add items to cart', 'warning');
            window.location.href = '/login/?next=/product/';
            return;
        }
        return response.json();
    })
    .then(data => {
        if (data && data.success) {
            showNotice(data.message, 'success');
            updateCartBadge(data.cart_count);
            updateWishlistBadge();
        } else if (data) {
            showNotice(data.message || 'Failed to add item to cart', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotice('Error adding item to cart', 'danger');
    });
}

// ──────────────── Update Cart Item ───────────────────────────────────────
function updateCartItem(productId, quantity) {
    fetch('/api/v1/cart/update_item/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken()
        },
        body: JSON.stringify({
            product_id: productId,
            quantity: quantity
        }),
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotice(data.message, 'success');
            updateCartBadge(data.cart_count);
            updateCartDisplay(data);
        } else {
            showNotice(data.message || 'Failed to update cart', 'danger');
            location.reload();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotice('Failed to update cart', 'danger');
    });
}

// ──────────────── Remove from Cart ───────────────────────────────────────
function removeItemFromCart(productId) {
    fetch('/api/v1/cart/remove_item/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken()
        },
        body: JSON.stringify({
            product_id: productId
        }),
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            document.querySelector(`[data-product-id="${productId}"]`)?.remove();
            updateCartBadge(data.cart_count);
            updateCartDisplay(data);
            showNotice(data.message, 'success');
            
            if (data.cart_count === 0) {
                setTimeout(() => location.reload(), 1500);
            }
        } else {
            showNotice(data.message || 'Failed to remove item', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotice('Failed to remove item', 'danger');
    });
}

// ──────────────── Clear Cart ─────────────────────────────────────────────
function clearCart() {
    if (!confirm('Are you sure you want to clear your entire cart?')) {
        return;
    }
    
    fetch('/api/v1/cart/clear/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrftoken()
        },
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotice(data.message, 'success');
            updateCartBadge(0);
            setTimeout(() => location.reload(), 1500);
        } else {
            showNotice(data.message || 'Failed to clear cart', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotice('Failed to clear cart', 'danger');
    });
}

// ──────────────── Badge & Display Updates ────────────────────────────────
function updateCartBadge(count) {
    const badge = document.getElementById('cartBadge');
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'inline-block' : 'none';
    }
}

function updateCartDisplay(data) {
    if (data.cart_total !== undefined) {
        document.getElementById('subtotal')?.textContent = '₹' + parseFloat(data.cart_total).toFixed(2);
        document.getElementById('total')?.textContent = '₹' + parseFloat(data.cart_total).toFixed(2);
    }
}

function updateWishlistBadge() {
    // Fetch wishlist count from localStorage
    const wishItems = JSON.parse(localStorage.getItem('girlsauraa_wishlist') || '[]');
    const badge = document.getElementById('wishBadge');
    if (badge) {
        badge.textContent = wishItems.length;
        badge.style.display = wishItems.length > 0 ? 'inline-block' : 'none';
    }
}

// ──────────────── Initialize Badges on Page Load ────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    // Update cart badge from server
    fetch('/api/v1/cart/count/', {
        method: 'GET',
        headers: {
            'X-CSRFToken': csrftoken()
        },
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.cart_count !== undefined) {
            updateCartBadge(data.cart_count);
        }
    })
    .catch(error => console.error('Error fetching cart count:', error));
    
    // Update wishlist badge from localStorage
    updateWishlistBadge();
});

// Also update cart badge when the page becomes visible (user returns to tab)
document.addEventListener('visibilitychange', function() {
    if (!document.hidden) {
        fetch('/api/v1/cart/count/', {
            method: 'GET',
            headers: {
                'X-CSRFToken': csrftoken()
            },
            credentials: 'include'
        })
        .then(response => response.json())
        .then(data => {
            if (data.cart_count !== undefined) {
                updateCartBadge(data.cart_count);
            }
        })
        .catch(error => console.error('Error fetching cart count:', error));
        
        // Also update wishlist badge
        updateWishlistBadge();
    }
});

// Listen for storage changes (e.g., wishlist updates from other tabs)
window.addEventListener('storage', function(e) {
    if (e.key === 'girlsauraa_wishlist') {
        updateWishlistBadge();
    }
});
